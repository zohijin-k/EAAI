import asyncio
import contextlib
import logging
import os
import time
import uuid
from collections import deque
from threading import Lock
from typing import Any, Deque, Dict

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from agents.company_agent import analyze_company
from agents.market_agent import recommend_markets
from agents.regulation_agent import analyze_regulations
from agents.risk_agent import analyze_risks
from agents.reviewer_agent import review_strategy
from agents.strategy_agent import generate_strategy
from schemas import AnalyzeExportRequest, AnalyzeExportResponse
from services import log_safety, trade
from services.adapters import ksure_adapter
from services.openai_service import get_ai_mode, get_ai_status
from services.provenance import build_provenance
from services.public_data_service import get_public_data_mode
from services.score_engine import calculate_country_scores, select_report_countries


load_dotenv()

SERVICE_NAME = "EAAI"
VERSION = "1.0.0"
_START_TIME = time.time()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
# LOG_LEVEL=DEBUG 에서도 serviceKey·API 키·프롬프트 원문이 로그에 남지 않게 한다.
log_safety.install()
logger = logging.getLogger("eaai.api")


# ── 설정 (환경변수, 안전한 기본값) ───────────────────────────────
def _env_int(name: str, default: int, lo: int = 1, hi: int = 100000) -> int:
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        v = int(float(raw))
    except (TypeError, ValueError):
        logger.warning("Invalid %s=%r, using default %s", name, raw, default)
        return default
    return v if lo <= v <= hi else default


def _analyze_timeout() -> int:
    return _env_int("ANALYZE_TIMEOUT_SECONDS", 60, 5, 120)


def _max_concurrency() -> int:
    return _env_int("ANALYZE_MAX_CONCURRENCY", 4, 1, 64)


def _rate_limit_per_min() -> int:
    return _env_int("RATE_LIMIT_PER_MINUTE", 100, 1, 100000)


def _allowed_origins() -> list:
    """ALLOWED_ORIGINS(콤마구분)를 파싱. 미설정 시 로컬 개발 오리진만 허용."""
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    if not raw:
        return ["http://localhost:5173", "http://127.0.0.1:5173"]
    origins = [o.strip() for o in raw.split(",") if o.strip() and o.strip() != "*"]
    return origins or ["http://localhost:5173", "http://127.0.0.1:5173"]


_analysis_semaphore = asyncio.Semaphore(_max_concurrency())

# 인메모리 per-IP 슬라이딩 윈도우 (다중 인스턴스 배포에서는 인스턴스별로 동작 — 문서화됨)
_rate_state: Dict[str, Deque[float]] = {}
_rate_lock = Lock()


def _rate_limited(client_ip: str) -> bool:
    limit = _rate_limit_per_min()
    now = time.time()
    with _rate_lock:
        dq = _rate_state.setdefault(client_ip, deque())
        while dq and (now - dq[0]) > 60.0:
            dq.popleft()
        if len(dq) >= limit:
            return True
        dq.append(now)
        return False


# ── Lifespan: 기동 웜업 + 안전한 종료 ───────────────────────────
@contextlib.asynccontextmanager
async def lifespan(_app: FastAPI):
    # 선택적 영속 캐시 로드 (stale 로 표시)
    try:
        ksure_adapter.load_persisted_cache()
    except Exception:  # noqa: BLE001
        logger.warning("persisted cache load skipped")

    warm = os.getenv("ENABLE_STARTUP_WARMUP", "true").strip().lower() != "false"
    if warm:
        # 비블로킹: 백그라운드 스레드에서 공공데이터 캐시를 예열한다.
        try:
            status = ksure_adapter.warm_up_cache()
            logger.info("startup warm-up: %s", status)
        except Exception:  # noqa: BLE001 - 웜업 실패가 기동을 막지 않도록
            logger.warning("startup warm-up failed (non-fatal)")
    else:
        logger.info("startup warm-up disabled (ENABLE_STARTUP_WARMUP=false)")

    yield

    # graceful shutdown: 백그라운드 갱신은 daemon 스레드라 프로세스와 함께 종료된다.
    logger.info("shutdown: releasing resources")


app = FastAPI(
    title="Export Agent AI Backend",
    description="EAAI production backend for export strategy analysis.",
    version=VERSION,
    lifespan=lifespan,
)


# ── 미들웨어: request-id + 안전한 구조적 로깅 (short-circuit 없음) ──
@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    request.state.request_id = request_id
    started = time.time()
    try:
        response = await call_next(request)
    except Exception:  # noqa: BLE001 - 예기치 못한 오류도 안전한 형태로 응답
        duration = int((time.time() - started) * 1000)
        logger.exception("unhandled error rid=%s path=%s dur=%sms",
                         request_id, request.url.path, duration)
        return JSONResponse(
            status_code=500,
            content={"error": "internal_error",
                     "message": "일시적인 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.",
                     "request_id": request_id},
        )
    duration = int((time.time() - started) * 1000)
    response.headers["X-Request-ID"] = request_id
    # 헬스체크는 로그 소음을 줄이기 위해 debug 레벨
    level = logging.DEBUG if request.url.path in ("/health", "/api/health") else logging.INFO
    logger.log(level, "rid=%s %s %s -> %s %sms",
               request_id, request.method, request.url.path,
               getattr(response, "status_code", "?"), duration)
    return response


# CORS는 가장 바깥에 위치해야 모든 응답(429/500 포함)에 헤더가 적용된다 -> 마지막에 추가
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


# ── 헬스 / 레디니스 ─────────────────────────────────────────────
def _uptime() -> int:
    return int(time.time() - _START_TIME)


@app.get("/api/health")
@app.get("/health")
def health_check() -> Dict[str, Any]:
    """프로세스 생존 확인 — 외부 호출 없이 즉시 응답."""
    return {
        "status": "ok",
        "service": SERVICE_NAME,
        "version": VERSION,
        "uptime_seconds": _uptime(),
    }


@app.get("/api/ready")
def readiness() -> Dict[str, Any]:
    """서비스 준비 상태 — K-SURE 30~60초 스캔을 절대 트리거하지 않는다."""
    ks = ksure_adapter.get_cache_status()
    ready = ks["state"] in ("live", "cached", "mock")  # mock 도 서빙 가능(폴백)
    return {
        "status": "ready" if ready else "warming",
        "backend": "ok",
        "public_data_mode": get_public_data_mode(),
        "ai_mode": get_ai_mode(),
        "ai": get_ai_status(),
        "ksure": {
            "state": ks["state"],
            "cache_ready": ks["cache_ready"],
            "is_stale": ks["is_stale"],
            "cache_age_seconds": ks["cache_age_seconds"],
            "cache_ttl_seconds": ks["cache_ttl_seconds"],
            "refreshing": ks["refreshing"],
            "last_success_at": ks["last_success_at"],
            "last_error": ks["last_error"],
            "last_failure_kind": ks["last_failure_kind"],
            "cooldown_remaining_seconds": ks["cooldown_remaining_seconds"],
            # 지금 쓰는 캐시의 행 수·totalCount, 마지막 갱신 시도의 건수 검증(받은 건수·완료 여부·요청 수·미완료 사유)
            "rows_cached": ks["rows_cached"],
            "cache_total_count": ks["cache_total_count"],
            "last_scan": ks["last_scan"],
        },
        "uptime_seconds": _uptime(),
    }


# ── 분석 파이프라인 (동기) ───────────────────────────────────────
def _run_pipeline(payload: AnalyzeExportRequest) -> AnalyzeExportResponse:
    company_profile = analyze_company(payload)
    candidate_countries = recommend_markets(company_profile, payload)
    evidence = trade.apply_trade(payload, candidate_countries, get_public_data_mode())
    all_risks = analyze_risks(candidate_countries, payload)
    regulation_analysis = analyze_regulations(candidate_countries, payload)
    ranked = calculate_country_scores(
        candidate_countries=candidate_countries,
        company_profile=company_profile,
        risk_analysis=all_risks,
        regulation_analysis=regulation_analysis,
    )
    # 생성·검토에는 보고서에 실릴 국가의 자료만 같은 순서로 전달한다.
    scored_countries = [
        {key: value for key, value in row.items() if key != "fit_components"}
        for row in select_report_countries(ranked)
    ]
    names = [row["country"] for row in scored_countries]
    risks_by_name = {row["country"]: row for row in all_risks}
    risk_analysis = [risks_by_name[name] for name in names]
    regulation_analysis = {name: regulation_analysis[name] for name in names}
    strategy = generate_strategy(
        company_profile=company_profile,
        payload=payload,
        candidate_countries=scored_countries,
        risk_analysis=risk_analysis,
        regulation_analysis=regulation_analysis,
    )
    strategy = review_strategy(
        company_profile=company_profile,
        candidate_countries=scored_countries,
        risk_analysis=risk_analysis,
        regulation_analysis=regulation_analysis,
        strategy_result=strategy,
    )
    ai_metadata = strategy.get("notes", {}).get("ai")
    provenance = build_provenance(
        request_payload=payload.model_dump(exclude={"hs_code"} if payload.hs_code is None else set()),
        company_readiness=company_profile["company_readiness_score"],
        risk_analysis=all_risks,
        ranked=ranked,
        public_data_mode=get_public_data_mode(),
        ai_mode=get_ai_mode(),
        ai_metadata=ai_metadata,
        review=strategy.get("review"),
    )
    provenance["trade"] = evidence
    for field, applied in (("market_size", evidence.get("import_year")),
                           ("growth_potential", evidence.get("growth_applied"))):
        if applied:
            provenance["example_data_fields"].remove(f"country_scores[].{field}")
    return AnalyzeExportResponse(
        recommended_country=strategy["recommended_country"],
        country_scores=scored_countries,
        required_certifications=strategy["required_certifications"],
        risk_summary=strategy["risk_summary"],
        strategy=strategy["strategy"],
        roadmap=strategy["roadmap"],
        executive_summary=strategy["executive_summary"],
        agent_trace=strategy["agent_trace"],
        data_sources=strategy.get("data_sources", []),
        ai_metadata=ai_metadata,
        review=strategy.get("review"),
        provenance=provenance,
    )


@app.post("/api/analyze-export", response_model=AnalyzeExportResponse)
async def analyze_export(payload: AnalyzeExportRequest, request: Request):
    request_id = getattr(request.state, "request_id", "-")
    client_ip = request.client.host if request.client else "unknown"

    # 1) rate limit
    if _rate_limited(client_ip):
        return JSONResponse(
            status_code=429,
            content={"error": "rate_limited",
                     "message": "요청이 많습니다. 잠시 후 다시 시도해 주세요.",
                     "request_id": request_id},
        )

    # 2) 동시성 제한 (비싼 분석 작업 보호)
    try:
        await asyncio.wait_for(_analysis_semaphore.acquire(), timeout=5.0)
    except asyncio.TimeoutError:
        return JSONResponse(
            status_code=429,
            content={"error": "busy",
                     "message": "서버가 혼잡합니다. 잠시 후 다시 시도해 주세요.",
                     "request_id": request_id},
        )

    try:
        # 3) 요청 레벨 타임아웃 (stale-while-revalidate 덕에 보통 빠르게 반환)
        result = await asyncio.wait_for(
            run_in_threadpool(_run_pipeline, payload),
            timeout=_analyze_timeout(),
        )
        return result
    except asyncio.TimeoutError:
        logger.warning("analyze timeout rid=%s", request_id)
        return JSONResponse(
            status_code=503,
            content={"error": "timeout",
                     "message": "분석이 지연되고 있습니다. 잠시 후 다시 시도해 주세요.",
                     "request_id": request_id},
        )
    except Exception as exc:  # noqa: BLE001 - 원문 트레이스는 서버 로그에만
        logger.exception("analyze failed rid=%s: %s", request_id, type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"error": "analysis_failed",
                     "message": "분석 처리 중 오류가 발생했습니다.",
                     "request_id": request_id},
        )
    finally:
        with contextlib.suppress(Exception):
            _analysis_semaphore.release()
