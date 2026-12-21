from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from services.input_terms import canonical_country


class AnalyzeExportRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    region: str = Field(..., min_length=1, max_length=100, description="Company headquarters or operating region")
    industry: str = Field(..., min_length=1, max_length=100, description="Industry category")
    product: str = Field(..., min_length=1, max_length=200, description="Product name or description")
    hs_code: Optional[str] = Field(None, pattern=r"^[0-9]{6}([0-9]{4})?$")
    company_size: Literal["small", "medium", "large"] = Field(
        ..., description="Company size"
    )
    export_experience: Literal["none", "beginner", "intermediate", "advanced"] = Field(
        ..., description="Export experience level"
    )
    target_country: Optional[str] = Field(
        default=None,
        max_length=60,
        description="Optional preferred target country",
    )

    @field_validator("target_country")
    @classmethod
    def _canonical_target(cls, value: Optional[str]) -> Optional[str]:
        return canonical_country(value)


class NormalizedMarketData(BaseModel):
    country: str
    market_size: int
    growth_potential: int
    competition_intensity: int
    ease_of_entry: int
    distribution_maturity: int
    small_business_fit: int
    entry_barrier: int
    certification_difficulty: int
    food_fit_bonus: int = 0
    market_keywords: List[str]
    summary: str
    source: str = "mock"


class NormalizedRiskData(BaseModel):
    country: str
    overall_risk: str
    exchange_risk: str
    payment_risk: str
    logistics_risk: str
    regulatory_risk: str
    summary: str
    source: str = "mock"


class NormalizedRegulationData(BaseModel):
    country: str
    required_certifications: List[str]
    regulation_notes: str
    source: str = "mock"


class NormalizedExchangeData(BaseModel):
    country: str
    currency: str
    exchange_rate: float
    trend: str
    volatility: str
    source: str = "mock"


class CountryScore(BaseModel):
    country: str
    score: int
    market_size: int
    growth_potential: int
    competition_intensity: int
    export_fit: int
    export_suitability_score: int
    priority: str
    score_reason: str
    market_keywords: List[str]
    summary: str
    # STEP 11: K-SURE 점수 근거 (선택 필드, 기존 프론트 호환 유지)
    risk_index: Optional[str] = None
    risk_score: Optional[int] = None
    matched_industry: Optional[str] = None
    data_source: Optional[str] = None
    # 사용자가 고른 국가. 상위 3개에 들지 못해도 목록 끝에 함께 내려간다.
    preferred: bool = False


class RiskSummary(BaseModel):
    country: str
    overall_risk: str
    exchange_risk: str
    payment_risk: str
    logistics_risk: str
    regulatory_risk: str
    summary: str


class StrategySection(BaseModel):
    market_entry: str
    positioning: str
    channel_strategy: str
    pricing_strategy: str


class DataSourceStatus(BaseModel):
    name: str
    status: str  # "connected" | "fallback"
    mode: str  # "real" | "mock"
    description: str
    last_updated: Optional[str] = None
    industry_matched: Optional[str] = None
    risk_grade: Optional[str] = None
    # STEP 11: 데이터 최신성/출처 강화 (선택 필드)
    data_status: Optional[str] = None  # "live" | "cached" | "mock"
    fetched_at: Optional[str] = None
    cache_age_seconds: Optional[int] = None
    dataset_name: Optional[str] = None
    # STEP 14: 운영 신뢰성 메타데이터 (선택 필드)
    source_state: Optional[str] = None
    is_stale: Optional[bool] = None
    cache_ttl_seconds: Optional[int] = None
    last_refresh_success_at: Optional[str] = None
    fallback_reason: Optional[str] = None


class RoadmapStep(BaseModel):
    phase: str
    action: str
    expected_output: str


class AnalyzeExportResponse(BaseModel):
    recommended_country: str
    country_scores: List[CountryScore]
    required_certifications: List[str]
    risk_summary: List[RiskSummary]
    strategy: StrategySection
    roadmap: List[RoadmapStep]
    executive_summary: str
    agent_trace: List[str]
    data_sources: List[DataSourceStatus] = Field(default_factory=list)
    # Optional additions preserve the established frontend/PDF contract.
    ai_metadata: Optional[Dict[str, object]] = None
    review: Optional[Dict[str, object]] = None
    # 출처·갱신 시점·재현 정보 (services/provenance.py). 선택 필드라 기존 프론트와 호환된다.
    provenance: Optional[Dict[str, object]] = None
