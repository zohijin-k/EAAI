from datetime import datetime
from typing import Dict, List, Optional

from prompts.strategy_prompt import build_strategy_prompt
from schemas import AnalyzeExportRequest
from services.openai_service import (
    generate_ai_roadmap_comment,
    generate_ai_strategy_summary,
    get_ai_mode,
)
from services.public_data_service import get_public_data_mode


def generate_strategy(
    company_profile: Dict[str, object],
    payload: AnalyzeExportRequest,
    candidate_countries: List[Dict[str, object]],
    risk_analysis: List[Dict[str, str]],
    regulation_analysis: Dict[str, Dict[str, object]],
) -> Dict[str, object]:
    # 최종 수출 적합도 점수가 가장 높은 국가를 추천 국가로 확정한다.
    # (score_engine에서 이미 정렬되지만 명시적으로 재선정해 정합성을 보장한다.)
    recommended = max(
        candidate_countries,
        key=lambda c: (
            c.get("export_suitability_score", 0),
            c.get("export_fit", 0),
            c.get("growth_potential", 0),
        ),
    )
    recommended_country = recommended["country"]
    recommended_score = int(recommended.get("export_suitability_score", 0))
    recommended_regulation = regulation_analysis[recommended_country]
    recommended_risk = next(
        risk for risk in risk_analysis if risk["country"] == recommended_country
    )

    strategy = {
        "market_entry": (
            "%s 시장에 현지 수입유통 파트너와 온라인 B2B 소싱 채널을 동시에 활용해 "
            "%s 초기 반응을 검증합니다."
            % (recommended_country, payload.product)
        ),
        "positioning": (
            "%s 제품을 한국산 품질 신뢰, 위생 관리, 안정적 공급 역량 중심으로 포지셔닝하고 "
            "초기에는 바이어가 이해하기 쉬운 단일 핵심 메시지로 제안합니다."
            % payload.product
        ),
        "channel_strategy": (
            "1차로 수입사, 한인 유통망, 전문 바이어를 대상으로 샘플 제안을 진행하고, "
            "2차로 현지 오프라인 유통 및 온라인 마켓플레이스 확장을 추진합니다."
        ),
        "pricing_strategy": (
            "초기에는 테스트 물량 중심의 진입 가격을 제시하되, 인증 완료와 재주문 가능성이 확인되면 "
            "물류비와 프로모션 비용을 반영한 정상 마진 체계로 전환합니다."
        ),
    }

    roadmap = [
        {
            "phase": "Phase 1",
            "action": "수출 준비도 점검",
            "expected_output": "기업 준비도 점수, 핵심 강점/약점, 우선 보완 항목 정리",
        },
        {
            "phase": "Phase 2",
            "action": "인증/라벨링 준비",
            "expected_output": ", ".join(recommended_regulation["required_certifications"]),
        },
        {
            "phase": "Phase 3",
            "action": "후보 바이어 발굴",
            "expected_output": "%s 핵심 바이어 세그먼트와 우선 접촉 대상 리스트"
            % recommended_country,
        },
        {
            "phase": "Phase 4",
            "action": "샘플 발송 및 테스트 마케팅",
            "expected_output": "샘플 피드백, 초기 수요 반응, 개선 포인트 확보",
        },
        {
            "phase": "Phase 5",
            "action": "초도 계약 및 리스크 관리",
            "expected_output": "첫 계약 체결, 결제조건 확정, 물류 및 인증 리스크 대응 체계 수립",
        },
    ]
    ai_context = {
        "company_profile": company_profile,
        "recommended_country": recommended_country,
        "country_scores": candidate_countries,
        "risk_summary": risk_analysis,
        "required_certifications": recommended_regulation["required_certifications"],
        "roadmap": roadmap,
        "top_risk": recommended_risk["summary"],
    }
    _strategy_prompt = build_strategy_prompt(ai_context)
    roadmap_comment = generate_ai_roadmap_comment(ai_context)
    roadmap[-1]["expected_output"] = "%s / %s" % (
        roadmap[-1]["expected_output"],
        roadmap_comment,
    )
    executive_summary = generate_ai_strategy_summary(ai_context)
    ai_mode = get_ai_mode()
    public_data_mode = get_public_data_mode()

    ksure_connected = bool(recommended_risk.get("ksure_api_connected"))
    data_status = recommended_risk.get("data_status", "mock")
    _, risk_grade, _ = _resolve_recommended_risk_grade(recommended_risk)
    matched_industry = recommended_risk.get("biztypNm")

    agent_trace = [
        "Company Agent: 기업 규모, 수출 경험, 산업 특성을 바탕으로 준비도와 수출 단계를 산정했습니다.",
        "Market Agent: 제품-시장 적합도가 높은 후보 국가를 선별하고 시장 키워드를 도출했습니다.",
        "Score Engine: 시장성, 성장성, 수출 적합도, 경쟁도, K-SURE 위험지수, 기업 준비도를 가중 합산해 최종 점수를 계산했습니다.",
        "Risk Agent: 환율, 결제, 물류, 규제 리스크를 국가별로 요약했습니다.",
        "Regulation Agent: 제품군별 필수 인증과 라벨링 요건을 정리했습니다.",
        "Strategy Agent: 추천 국가 기준 시장진입 전략과 5단계 실행 로드맵을 생성했습니다.",
        "Prompt Builder: 전략 요약 생성을 위한 프롬프트 템플릿을 구성했습니다.",
        _build_ai_trace_message(ai_mode),
        _build_public_data_trace_message(public_data_mode),
        "KOTRA adapter prepared",
        "EXIM adapter prepared",
    ]
    agent_trace.extend(
        _build_ksure_trace_messages(data_status, matched_industry, risk_grade)
    )
    agent_trace.append(
        "Recommended country selected by final score: %s (%s)"
        % (recommended_country, recommended_score)
    )

    data_sources = _build_data_sources(
        data_status=data_status,
        matched_industry=matched_industry,
        risk_grade=risk_grade,
        fetched_at=recommended_risk.get("fetched_at"),
        cache_age_seconds=recommended_risk.get("cache_age_seconds"),
        dataset_name=recommended_risk.get("dataset_name"),
        source_state=recommended_risk.get("source_state", data_status),
        is_stale=bool(recommended_risk.get("is_stale", False)),
        cache_ttl_seconds=recommended_risk.get("cache_ttl_seconds"),
        last_refresh_success_at=recommended_risk.get("last_refresh_success_at"),
        fallback_reason=recommended_risk.get("fallback_reason"),
    )

    return {
        "recommended_country": recommended_country,
        "required_certifications": recommended_regulation["required_certifications"],
        "risk_summary": risk_analysis,
        "strategy": strategy,
        "roadmap": roadmap,
        "executive_summary": executive_summary,
        "agent_trace": agent_trace,
        "data_sources": data_sources,
        "notes": {
            "company_readiness": company_profile["company_readiness_score"],
            "regulation_notes": recommended_regulation["regulation_notes"],
            "top_risk": recommended_risk["summary"],
            "ai_mode": ai_mode,
            "public_data_mode": public_data_mode,
            "strategy_prompt_preview": _strategy_prompt[:200],
        },
    }


def _build_ai_trace_message(ai_mode: str) -> str:
    if ai_mode == "real":
        return "AI Service ready for real OpenAI mode"
    return "AI Service executed in mock mode"


def _build_public_data_trace_message(public_data_mode: str) -> str:
    if public_data_mode == "real":
        return "Public Data Service ready for real mode"
    return "Public Data Service executed in mock mode"


def _resolve_recommended_risk_grade(risk: Dict[str, object]):
    # score_engine의 위험등급 변환 로직을 재사용해 trace/데이터 출처 표시를 일관화한다.
    from services.score_engine import resolve_risk_score

    return resolve_risk_score(risk)


def _build_ksure_trace_messages(
    data_status: str,
    matched_industry: Optional[str],
    risk_grade: str,
) -> List[str]:
    if data_status in ("live", "cached"):
        if data_status == "live":
            messages = ["K-SURE Risk Index API connected"]
        else:
            messages = ["K-SURE Risk Index served from recent cache"]
        if matched_industry:
            messages.append("K-SURE industry matched: %s" % matched_industry)
        messages.append("Score Engine applied K-SURE risk index: %s" % risk_grade)
        return messages
    return [
        "K-SURE Risk Index fallback to mock data",
        "Score Engine applied fallback risk score (%s)" % risk_grade,
    ]


def _build_data_sources(
    data_status: str,
    matched_industry: Optional[str],
    risk_grade: str,
    fetched_at: Optional[str],
    cache_age_seconds: Optional[int],
    dataset_name: Optional[str],
    source_state: Optional[str] = None,
    is_stale: bool = False,
    cache_ttl_seconds: Optional[int] = None,
    last_refresh_success_at: Optional[str] = None,
    fallback_reason: Optional[str] = None,
) -> List[Dict[str, object]]:
    now_iso = datetime.now().isoformat(timespec="seconds")
    is_real = data_status in ("live", "cached")
    ksure_dataset = dataset_name or "한국무역보험공사_국가별 업종별 위험지수"
    return [
        {
            "name": "K-SURE Risk Index",
            "status": "connected" if is_real else "fallback",
            "mode": "real" if is_real else "mock",
            "description": "한국무역보험공사 국가별 업종별 위험지수 (RI1~RI5)",
            "last_updated": now_iso,
            "industry_matched": matched_industry,
            "risk_grade": risk_grade,
            "data_status": data_status,
            "fetched_at": fetched_at,
            "cache_age_seconds": cache_age_seconds,
            "dataset_name": ksure_dataset,
            "source_state": source_state or data_status,
            "is_stale": is_stale,
            "cache_ttl_seconds": cache_ttl_seconds,
            "last_refresh_success_at": last_refresh_success_at,
            "fallback_reason": fallback_reason,
        },
        {
            "name": "KOTRA",
            "status": "fallback",
            "mode": "mock",
            "description": "대한무역투자진흥공사 수입규제·해외인증 정보 API",
            "last_updated": now_iso,
            "industry_matched": None,
            "risk_grade": None,
            "data_status": "mock",
            "fetched_at": None,
            "cache_age_seconds": None,
            "dataset_name": "대한무역투자진흥공사_수입규제·해외인증",
        },
        {
            "name": "EXIM",
            "status": "fallback",
            "mode": "mock",
            "description": "한국수출입은행 해외경제 국가위험도 API",
            "last_updated": now_iso,
            "industry_matched": None,
            "risk_grade": None,
            "data_status": "mock",
            "fetched_at": None,
            "cache_age_seconds": None,
            "dataset_name": "한국수출입은행_국가위험도",
        },
    ]
