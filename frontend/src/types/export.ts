export type CompanySize = "small" | "medium" | "large";
export type ExportExperience = "none" | "beginner" | "intermediate" | "advanced";

export interface AnalyzeExportRequest {
  region: string;
  industry: string;
  product: string;
  hs_code?: string;
  company_size: CompanySize;
  export_experience: ExportExperience;
  target_country: string;
}

export interface CountryScore {
  country: string;
  score: number;
  market_size: number;
  growth_potential: number;
  competition_intensity: number;
  export_fit: number;
  export_suitability_score: number;
  priority: string;
  score_reason: string;
  market_keywords: string[];
  summary: string;
  // STEP 11: K-SURE 점수 근거 (선택 필드)
  risk_index?: string | null;
  risk_score?: number | null;
  matched_industry?: string | null;
  data_source?: string | null;
  preferred?: boolean;
}

export interface RiskSummary {
  country: string;
  overall_risk: string;
  exchange_risk: string;
  payment_risk: string;
  logistics_risk: string;
  regulatory_risk: string;
  summary: string;
}

export interface Strategy {
  market_entry: string;
  positioning: string;
  channel_strategy: string;
  pricing_strategy: string;
}

export interface RoadmapStep {
  phase: string;
  action: string;
  expected_output: string;
}

export interface DataSourceStatus {
  name: string;
  status: string; // "connected" | "fallback"
  mode: string; // "real" | "mock"
  description: string;
  last_updated?: string | null;
  industry_matched?: string | null;
  risk_grade?: string | null;
  // STEP 11: 데이터 최신성/출처 강화 (선택 필드)
  data_status?: string | null; // "live" | "cached" | "mock"
  fetched_at?: string | null;
  cache_age_seconds?: number | null;
  dataset_name?: string | null;
  // 운영 신뢰성 메타데이터 (선택 필드)
  source_state?: string | null;
  is_stale?: boolean | null;
  cache_ttl_seconds?: number | null;
  last_refresh_success_at?: string | null;
  // 예시 데이터로 대체된 이유: public_data_mode_mock | country_not_mapped | country_not_in_dataset |
  // no_api_key | cold_fetch_failed | upstream_cooldown | refresh_in_progress | adapter_not_implemented ...
  fallback_reason?: string | null;
}

export interface Provenance {
  trade?: TradeEvidence;
  generated_at: string;
  input_sha256: string;
  score_engine_version: string;
  example_data_version?: string;
  risk_mapping_version?: string;
  company_readiness?: number;
  score_weights: Record<string, number>;
  public_data_mode: string;
  ai_mode: string;
  ksure_dataset_sha256: string | null;
  candidate_ranking?: (Pick<CountryScore,
    "country" | "market_size" | "growth_potential" | "competition_intensity" |
    "export_fit" | "export_suitability_score"
  > & {
    preferred: boolean;
    risk_score: number;
    fit_components: Record<"base" | "company_size" | "market" | "entry_barrier" |
      "food" | "target" | "cap_adjustment", number>;
  })[];
  country_risk_sources: {
    country: string;
    risk_data_status: string;
    industry_match_type?: string | null;
    risk_index: string | null;
    fetched_at: string | null;
    fallback_reason: string | null;
  }[];
  example_data_fields: string[];
  deterministic_fields: string[];
  ai_generated_fields: string[];
  ai_fields_replaced_by_grounding: string[];
}

export interface AnalyzeExportResponse {
  recommended_country: string;
  country_scores: CountryScore[];
  required_certifications: string[];
  risk_summary: RiskSummary[];
  strategy: Strategy;
  roadmap: RoadmapStep[];
  executive_summary: string;
  agent_trace: string[];
  data_sources?: DataSourceStatus[];
  ai_metadata?: {
    source: "openrouter" | "openai" | "mock" | "fallback";
    model: string;
    fallback_reason?: string | null;
    grounding?: { checked: boolean; passed: boolean; violations: { field: string; type: string; detail: string }[]; replaced_fields: string[] } | null;
  } | null;
  provenance?: Provenance | null;
  review?: {
    enabled: boolean;
    verdict: "approved" | "revised" | "skipped";
    issues: string[];
    review_summary: string;
    source: string;
    model?: string | null;
    fallback_reason?: string | null;
  } | null;
}

export interface BackendHealthResponse {
  status: string;
  service: string;
  version: string;
}

export interface ReadinessResponse {
  status: string; // "ready" | "warming"
  backend: string;
  public_data_mode: string;
  ai_mode: string;
  ai: {
    state: "mock" | "configured" | "unavailable";
    provider: "openrouter";
    model: string;
    reviewer_enabled: boolean;
  };
  ksure: {
    state: string; // "live" | "cached" | "mock" | "warming" | "unavailable"
    cache_ready: boolean;
    is_stale: boolean;
    cache_age_seconds: number | null;
    cache_ttl_seconds: number | null;
    refreshing: boolean;
    last_success_at: string | null;
    last_error: string | null;
    last_failure_kind?: string | null;
    cooldown_remaining_seconds?: number;
  };
  uptime_seconds: number;
}

export type TradeEvidence = {
  reason?: "mock" | "unknown_product";
  code?: string | null;
  explicit?: boolean;
  unmapped?: string[];
  import_year?: number | null;
  export_year?: number;
  growth_applied?: boolean;
  fingerprint?: string;
  rows?: {
    country: string;
    imports: number | null;
    exports: number | null;
    previous: number | null;
    change: number | null;
    market_size: number;
    growth_potential: number;
    baseline: {market_size: number; growth_potential: number};
    outlook: Record<string, number>;
  }[];
  sources?: Record<string, {state: string; cached: boolean; fetched_at: string | null}>;
  reports?: {title: string; url: string}[];
};
