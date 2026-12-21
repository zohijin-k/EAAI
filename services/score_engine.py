from typing import Dict, List, Optional, Tuple

# 산식(가중치·변환표·반올림 규칙)을 바꾸면 올린다. 응답 provenance 에 실려
# '어느 버전의 산식으로 계산한 점수인지'를 남긴다.
SCORE_ENGINE_VERSION = "3"

# K-SURE 위험등급(riskIdx) -> risk_score 변환표.
# RI1(안전) -> 100 ... RI5(위험) -> 20.
RISK_INDEX_SCORES = {
    1: 100,
    2: 85,
    3: 65,
    4: 40,
    5: 20,
}

# K-SURE 실데이터가 없을 때 mock overall_risk 레벨을 위험등급 인덱스로 근사한다.
MOCK_RISK_LEVEL_TO_INDEX = {
    "Low": 2,
    "Low-Medium": 2,
    "Medium": 3,
    "Medium-High": 4,
    "High": 5,
}

# 최종 수출 적합도 점수 가중치 — 정수 퍼센트(합계 100)로 보관한다.
WEIGHT_PERCENT = {
    "market_size": 20,
    "growth_potential": 20,
    "export_fit": 25,
    "competition_score": 10,
    "risk_score": 20,
    "company_readiness": 5,
}
assert sum(WEIGHT_PERCENT.values()) == 100
# 기존 응답/문서와의 호환용 소수 표기 (계산에는 쓰지 않는다)
WEIGHTS = {key: value / 100 for key, value in WEIGHT_PERCENT.items()}


def weighted_score(components: Dict[str, int]) -> int:
    """가중 합산 점수(0~100 정수). 정수 연산 + 명시적 반올림 규칙(ROUND_HALF_EVEN).

    v1 은 `int(round(Σ 값 x 0.2 ...))` 였다. 같은 기계에서는 늘 같은 값을 내지만
    0.2·0.1·0.05 가 이진 부동소수점으로 정확히 표현되지 않아, 참값이 정확히 x.5 인
    경계에서는 '오차가 어느 쪽으로 났는가'가 결과를 정했다. 그래서 반올림 규칙을 문서로
    적을 수 없었고, JS·엑셀 등으로 다시 구현하면 1점씩 어긋날 수 있었다.
    (무작위 입력 50만 건 측정: 약 5% 가 참값 x.5, 그중 2,571건(0.51%)은 v1 결과가
    정확한 half-even 과도 달랐다 — 보고서 참고.)

    v2 는 가중치를 정수 퍼센트로 곱해 합한 뒤 100 으로 나눈 나머지로 반올림한다.
    규칙은 Python round() 와 같은 half-even(.5 이면 짝수 쪽)이다. half-up 대신 이 규칙을
    고른 이유: 저장소의 420개 입력 조합에서 v1 과 결과가 하나도 달라지지 않는다
    (half-up 은 15개 입력의 점수, 1개 입력의 추천 국가가 바뀐다).
    """
    total = sum(int(components[key]) * weight for key, weight in WEIGHT_PERCENT.items())
    quotient, remainder = divmod(total, 100)
    if remainder > 50 or (remainder == 50 and quotient % 2 == 1):
        quotient += 1
    return quotient


def parse_risk_index(raw_value: object) -> Optional[int]:
    """'RI2', '2', 2 등 다양한 형태의 riskIdx를 1~5 정수로 변환한다."""
    text = str(raw_value).strip().upper()
    if text.startswith("RI"):
        text = text[2:]
    return int(text) if text in {"1", "2", "3", "4", "5"} else None


def resolve_risk_score(risk: Dict[str, object]) -> Tuple[int, str, bool]:
    """리스크 dict로부터 (risk_score, 위험등급 라벨, K-SURE 실데이터 여부)를 반환한다.

    K-SURE 실데이터(riskIdx + connected)가 있으면 이를 우선 사용하고,
    없으면 mock overall_risk 레벨을 근사 위험등급으로 사용한다.
    """
    index = parse_risk_index(risk.get("riskIdx"))
    if index is not None and risk.get("ksure_api_connected"):
        return RISK_INDEX_SCORES[index], "RI%d" % index, True

    level = str(risk.get("overall_risk", "Medium"))
    index = MOCK_RISK_LEVEL_TO_INDEX.get(level, 3)
    return RISK_INDEX_SCORES[index], "RI%d" % index, False


def calculate_country_scores(
    candidate_countries: List[Dict[str, object]],
    company_profile: Dict[str, object],
    risk_analysis: List[Dict[str, str]],
    regulation_analysis: Dict[str, Dict[str, object]],
) -> List[Dict[str, object]]:
    risk_lookup = {item["country"]: item for item in risk_analysis}
    scored_results = []

    for country in candidate_countries:
        country_name = country["country"]
        risk = risk_lookup[country_name]
        regulation = regulation_analysis[country_name]

        market_size = int(country["market_size"])
        growth_potential = int(country["growth_potential"])
        export_fit = int(country["export_fit"])
        competition_intensity = int(country["competition_intensity"])
        competition_score = 100 - competition_intensity
        company_readiness = int(company_profile["company_readiness_score"])
        risk_score, risk_grade, risk_is_real = resolve_risk_score(risk)

        export_suitability_score = weighted_score({
            "market_size": market_size,
            "growth_potential": growth_potential,
            "export_fit": export_fit,
            "competition_score": competition_score,
            "risk_score": risk_score,
            "company_readiness": company_readiness,
        })

        # 국가 대표값을 쓴 경우 업종명 대신 '업종 미일치' 표시가 들어간다(ksure_adapter.industry_match_label).
        matched_industry = risk.get("industry_match_label") or risk.get("biztypNm")
        data_source = "K-SURE" if risk_is_real else "mock"

        priority = _priority_from_score(export_suitability_score)
        score_reason = _build_score_reason(
            market_size=market_size,
            growth_potential=growth_potential,
            export_fit=export_fit,
            risk_grade=risk_grade,
            risk_score=risk_score,
            risk_is_real=risk_is_real,
            matched_industry=matched_industry,
            export_suitability_score=export_suitability_score,
        )

        scored_country = dict(country)
        # score와 export_suitability_score를 동일 값으로 유지해 정합성을 보장한다.
        scored_country["score"] = export_suitability_score
        scored_country["export_suitability_score"] = export_suitability_score
        scored_country["competition_score"] = competition_score
        scored_country["risk_score"] = risk_score
        scored_country["risk_grade"] = risk_grade
        scored_country["risk_is_real"] = risk_is_real
        scored_country["priority"] = priority
        scored_country["score_reason"] = score_reason
        # STEP 11: K-SURE 점수 근거 선택 필드
        scored_country["risk_index"] = risk_grade
        scored_country["matched_industry"] = matched_industry
        scored_country["data_source"] = data_source
        scored_country["summary"] = (
            "%s | 주요 인증: %s"
            % (country["summary"], ", ".join(regulation["required_certifications"][:2]))
        )
        scored_results.append(scored_country)

    # 최종 수출 적합도 점수 기준 정렬:
    # 1) export_suitability_score 내림차순
    # 2) 동점 시 export_fit 내림차순
    # 3) 그래도 동점 시 growth_potential 내림차순
    scored_results.sort(
        key=lambda item: (
            item["export_suitability_score"],
            item["export_fit"],
            item["growth_potential"],
        ),
        reverse=True,
    )

    return scored_results


def select_report_countries(scored_results: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """전체 순위를 확정한 뒤 상위 세 나라와 별도 목표국만 보고서에 포함한다."""
    return scored_results[:3] + [item for item in scored_results[3:] if item.get("preferred")]


def _priority_from_score(score: int) -> str:
    if score >= 85:
        return "High"
    if score >= 75:
        return "Medium"
    if score >= 65:
        return "Review"
    return "Low"


def _build_score_reason(
    market_size: int,
    growth_potential: int,
    export_fit: int,
    risk_grade: str,
    risk_score: int,
    risk_is_real: bool,
    matched_industry: Optional[str],
    export_suitability_score: int,
) -> str:
    if risk_is_real and matched_industry and matched_industry.startswith("업종 미일치"):
        # 국가 대표값: 업종명 자리에 넣지 않고 괄호로 따로 밝힌다.
        risk_source = "K-SURE 위험등급 %s(%s, 위험점수 %s)" % (risk_grade, matched_industry, risk_score)
    elif risk_is_real:
        industry_label = (matched_industry + " ") if matched_industry else ""
        risk_source = "K-SURE %s위험등급 %s(위험점수 %s)" % (
            industry_label,
            risk_grade,
            risk_score,
        )
    else:
        risk_source = "데모 위험등급 %s(위험점수 %s)" % (risk_grade, risk_score)
    return (
        "시장규모 %s, 성장성 %s, 기업 적합도 %s, %s를 반영해 최종 %s점을 산출했습니다."
        % (
            market_size,
            growth_potential,
            export_fit,
            risk_source,
            export_suitability_score,
        )
    )
