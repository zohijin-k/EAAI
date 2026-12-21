from typing import Dict, List

from schemas import AnalyzeExportRequest
from services.input_terms import FOOD_KO


def analyze_company(payload: AnalyzeExportRequest) -> Dict[str, object]:
    readiness_score = 50
    strengths = [
        "%s 산업군에 대한 기본 제품 전문성 보유" % payload.industry,
        "%s 지역 기반 생산 및 운영 거점 보유" % payload.region,
    ]
    weaknesses = []
    suggested_preparation = []

    size_scores = {"small": 10, "medium": 20, "large": 25}
    experience_scores = {
        "none": 0,
        "beginner": 10,
        "intermediate": 20,
        "advanced": 25,
    }

    readiness_score += size_scores.get(payload.company_size, 0)
    readiness_score += experience_scores.get(payload.export_experience, 0)

    if payload.company_size == "small":
        strengths.append("의사결정이 빠르고 초기 시장 테스트에 유리함")
        weaknesses.append("전담 수출 인력과 인증 대응 리소스가 제한적일 수 있음")
        suggested_preparation.append("초기 진입 전략은 1개 핵심 국가 중심으로 집중")
    elif payload.company_size == "medium":
        strengths.append("생산 안정성과 바이어 대응 역량의 균형이 기대됨")
        suggested_preparation.append("유통 파트너 발굴과 샘플 운영을 병행")
    else:
        strengths.append("대량 공급과 다국가 확장에 유리한 운영 체계를 보유")
        suggested_preparation.append("복수 국가 동시 진출을 고려한 인증 포트폴리오 설계")

    if payload.export_experience == "none":
        readiness_score -= 12
        weaknesses.append("실제 수출 프로세스 경험이 없어 통관 및 계약 리스크 대응이 약함")
        suggested_preparation.append("인코텀즈, 결제조건, 통관 흐름에 대한 기본 교육 필요")
    elif payload.export_experience == "beginner":
        readiness_score -= 4
        weaknesses.append("반복 수출 실적이 부족해 초기 바이어 신뢰 확보가 필요함")
        suggested_preparation.append("샘플 수출과 레퍼런스 확보를 우선 과제로 설정")
    elif payload.export_experience == "advanced":
        strengths.append("기존 수출 운영 경험을 활용한 확장 전략 수립 가능")

    if _is_food_related(payload.industry, payload.product):
        readiness_score -= 5
        strengths.append("K-푸드 선호 확산에 따라 스토리텔링 요소가 강점으로 작동 가능")
        weaknesses.append("식품 수출은 국가별 인증, 라벨링, 위생 규정 대응 부담이 큼")
        suggested_preparation.append("식품 안전서류, 성분표, 라벨링 문안을 사전 정리")

    readiness_score = min(readiness_score, 100)
    readiness_score = max(readiness_score, 35)

    export_stage_map = {
        "none": "pre-export",
        "beginner": "export-entry",
        "intermediate": "growth",
        "advanced": "expansion",
    }

    return {
        "industry": payload.industry,
        "product": payload.product,
        "region": payload.region,
        "company_size": payload.company_size,
        "export_experience": payload.export_experience,
        "company_readiness_score": readiness_score,
        "export_stage": export_stage_map[payload.export_experience],
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggested_preparation": suggested_preparation,
    }


def _is_food_related(industry: str, product: str) -> bool:
    text = "%s %s" % (industry.lower(), product.lower())
    keywords = ["food", "kimchi", "beverage", "snack", "agri", "frozen", "sauce", *FOOD_KO]
    return any(keyword in text for keyword in keywords)
