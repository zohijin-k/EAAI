export type CompanySize = "small" | "medium" | "large";
export type ExportExperience = "none" | "beginner" | "intermediate" | "advanced";

export interface AnalyzeExportRequest {
  region: string;
  industry: string;
  product: string;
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
  } | null;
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
  };
  uptime_seconds: number;
}
