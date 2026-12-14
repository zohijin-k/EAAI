from typing import Dict, List, Optional

from prompts.strategy_prompt import STRATEGY_SYSTEM_PROMPT
from schemas import AnalyzeExportRequest
from services.ai_grounding import enforce_grounding
from services.openai_service import get_ai_mode, run_ai_json_task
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

    fallback_strategy = {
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

    fallback_roadmap = [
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
        "regulation_analysis": regulation_analysis,
        "required_certifications": recommended_regulation["required_certifications"],
        "roadmap": fallback_roadmap,
        "top_risk": recommended_risk["summary"],
        "data_status": recommended_risk.get("data_status", "mock"),
    }
    fallback_ai = _build_mock_ai_strategy(
        company_profile,
        recommended_country,
        recommended_score,
        fallback_strategy,
        fallback_roadmap,
        recommended_regulation["required_certifications"],
        recommended_risk,
    )
    ai_result = run_ai_json_task(
        STRATEGY_SYSTEM_PROMPT,
        ai_context,
        "strategy",
        lambda: fallback_ai,
    )
    normalized_ai = normalize_ai_strategy(ai_result["data"], fallback_ai)
    # 형식 검증(normalize) 다음에 내용 검증: 입력에 없는 수치·국가가 들어간 필드는 결정적 문장으로 되돌린다.
    normalized_ai, grounding = enforce_grounding(normalized_ai, fallback_ai, ai_context)
    strategy = normalized_ai["market_entry_strategy"]
    roadmap = normalized_ai["phased_roadmap"]
    executive_summary = normalized_ai["executive_summary"]
    ai_mode = get_ai_mode()
    public_data_mode = get_public_data_mode()

    ksure_connected = bool(recommended_risk.get("ksure_api_connected"))
    data_status = recommended_risk.get("data_status", "mock")
    _, risk_grade, _ = _resolve_recommended_risk_grade(recommended_risk)
    matched_industry = recommended_risk.get("industry_match_label") or recommended_risk.get("biztypNm")

    agent_trace = [
        "Company Agent: 기업 규모, 수출 경험, 산업 특성을 바탕으로 준비도와 수출 단계를 산정했습니다.",
        "Market Agent: 제품-시장 적합도가 높은 후보 국가를 선별하고 시장 키워드를 도출했습니다.",
        "Score Engine: 시장성, 성장성, 수출 적합도, 경쟁도, K-SURE 위험지수, 기업 준비도를 가중 합산해 최종 점수를 계산했습니다.",
        "Risk Agent: 환율, 결제, 물류, 규제 리스크를 국가별로 요약했습니다.",
        "Regulation Agent: 제품군별 필수 인증과 라벨링 요건을 정리했습니다.",
        "Strategy Agent: 추천 국가 기준 시장진입 전략과 5단계 실행 로드맵을 생성했습니다.",
        "Prompt Builder: 전략 요약 생성을 위한 프롬프트 템플릿을 구성했습니다.",
        _build_ai_trace_message(ai_result),
        _build_public_data_trace_message(public_data_mode),
        # 예전 문구 'adapter prepared' 는 연결 준비가 끝난 것처럼 읽혔다. 두 어댑터는 빈 값을 돌려주는 자리표시자다.
        "KOTRA adapter not connected (placeholder): market and certification data are examples",
        "EXIM adapter not connected (placeholder): exchange-rate data are examples",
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
            "ai": {
                "source": ai_result["source"],
                "model": ai_result["model"],
                "fallback_reason": ai_result["fallback_reason"],
                "grounding": grounding,
            },
            "ai_strategy": normalized_ai,
            "public_data_mode": public_data_mode,
        },
    }


def _build_mock_ai_strategy(
    company_profile: Dict[str, object],
    recommended_country: str,
    recommended_score: int,
    strategy: Dict[str, str],
    roadmap: List[Dict[str, str]],
    certifications: List[str],
    risk: Dict[str, object],
) -> Dict[str, object]:
    data_status = str(risk.get("data_status", "mock"))
    summary = (
        "%s 기업은 준비도 %s점이며, %s이(가) 최종 수출 적합도 %s점으로 가장 유망합니다. "
        "초기에는 %s 준비와 %s 대응을 우선하고, 현재 위험 근거의 데이터 상태는 %s입니다."
        % (
            company_profile.get("company_size", ""),
            company_profile.get("company_readiness_score", ""),
            recommended_country,
            recommended_score,
            ", ".join(certifications[:2]) if certifications else "핵심 인증",
            risk.get("summary", "핵심 리스크"),
            data_status,
        )
    )
    return {
        "executive_summary": summary,
        "market_entry_strategy": strategy,
        "key_risks": [str(risk.get("summary", "핵심 리스크 확인 필요"))],
        "mitigations": ["계약 전 결제·물류·규제 대응 계획을 문서화합니다."],
        "certification_actions": certifications,
        "phased_roadmap": roadmap,
        "evidence_notes": ["K-SURE/공공데이터 상태: %s" % data_status],
        "assumptions": ["KOTRA·EXIM 은 미연동이라 시장·인증·환율 정보는 예시(mock) 데이터입니다."],
    }


def normalize_ai_strategy(data: object, fallback: Dict[str, object]) -> Dict[str, object]:
    """Validate the model shape and fall back field-by-field to the deterministic result."""
    if not isinstance(data, dict):
        return fallback
    result = dict(fallback)
    if isinstance(data.get("executive_summary"), str) and data["executive_summary"].strip():
        result["executive_summary"] = data["executive_summary"].strip()

    raw_strategy = data.get("market_entry_strategy")
    fallback_section = fallback["market_entry_strategy"]
    if isinstance(raw_strategy, dict) and isinstance(fallback_section, dict):
        result["market_entry_strategy"] = {
            key: raw_strategy.get(key).strip()
            if isinstance(raw_strategy.get(key), str) and raw_strategy.get(key).strip()
            else fallback_section[key]
            for key in ("market_entry", "positioning", "channel_strategy", "pricing_strategy")
        }

    for key in ("key_risks", "mitigations", "certification_actions", "evidence_notes", "assumptions"):
        value = data.get(key)
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            result[key] = [item.strip() for item in value if item.strip()][:20]

    raw_roadmap = data.get("phased_roadmap")
    if isinstance(raw_roadmap, list) and raw_roadmap:
        clean = []
        for item in raw_roadmap[:10]:
            if not isinstance(item, dict):
                continue
            if all(isinstance(item.get(k), str) and item[k].strip() for k in ("phase", "action", "expected_output")):
                clean.append({k: item[k].strip() for k in ("phase", "action", "expected_output")})
        fallback_roadmap = fallback.get("phased_roadmap", [])
        if clean and isinstance(fallback_roadmap, list) and len(clean) == len(fallback_roadmap):
            result["phased_roadmap"] = clean
    return result


def _build_ai_trace_message(ai_result: Dict[str, object]) -> str:
    source = ai_result.get("source", "fallback")
    reason = ai_result.get("fallback_reason")
    if source == "openrouter":
        return "AI Service: OpenRouter 호출 완료 (%s)" % ai_result.get("model", "")
    if source == "mock":
        return "AI Service: Mock 실행"
    return "AI Service: Fallback 실행 (%s)" % (reason or "unknown")


def _build_public_data_trace_message(public_data_mode: str) -> str:
    if public_data_mode == "real":
        return "Public Data Service in real mode (K-SURE only; KOTRA/EXIM not connected)"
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
    # last_updated 는 예전에는 '응답을 만든 시각'(now)이 들어가 예시 데이터도 방금 갱신된 것처럼
    # 보였다. 이제 실데이터면 원천 조회 시각, 예시 데이터면 None 이다. 응답 생성 시각은
    # provenance.generated_at 에 따로 둔다.
    is_real = data_status in ("live", "cached")
    ksure_dataset = dataset_name or "한국무역보험공사_국가별 업종별 위험지수"
    return [
        {
            "name": "K-SURE Risk Index",
            "status": "connected" if is_real else "fallback",
            "mode": "real" if is_real else "mock",
            "description": "한국무역보험공사 국가별 업종별 위험지수 (RI1~RI5)",
            "last_updated": fetched_at if is_real else None,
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
            "description": "대한무역투자진흥공사 수입규제·해외인증 정보 API (미연동 · 예시 데이터 사용)",
            "last_updated": None,
            "industry_matched": None,
            "risk_grade": None,
            "data_status": "mock",
            "fetched_at": None,
            "cache_age_seconds": None,
            "dataset_name": "대한무역투자진흥공사_수입규제·해외인증",
            "source_state": "mock",
            # kotra_adapter.py 의 함수는 모두 빈 값을 돌려주는 자리표시자다.
            "fallback_reason": "adapter_not_implemented",
        },
        {
            "name": "EXIM",
            "status": "fallback",
            "mode": "mock",
            "description": "한국수출입은행 해외경제 국가위험도 API (미연동 · 예시 데이터 사용)",
            "last_updated": None,
            "industry_matched": None,
            "risk_grade": None,
            "data_status": "mock",
            "fetched_at": None,
            "cache_age_seconds": None,
            "dataset_name": "한국수출입은행_국가위험도",
            "source_state": "mock",
            # exim_adapter.py 의 fetch_exchange_rate 는 빈 값을 돌려주는 자리표시자다.
            "fallback_reason": "adapter_not_implemented",
        },
    ]
