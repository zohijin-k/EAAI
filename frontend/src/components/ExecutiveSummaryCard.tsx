import { motion } from "framer-motion";
import type { AnalyzeExportRequest, CountryScore } from "../types/export";
import { MetricTile } from "./MetricTile";

// 백엔드 company_agent 로직을 미러링해 프론트에서 기업 준비도를 근사 계산한다.
export function estimateReadiness(form: AnalyzeExportRequest): number {
  let score = 50;
  const size: Record<string, number> = { small: 10, medium: 20, large: 25 };
  const exp: Record<string, number> = { none: 0, beginner: 10, intermediate: 20, advanced: 25 };
  score += size[form.company_size] ?? 0;
  score += exp[form.export_experience] ?? 0;
  if (form.export_experience === "none") score -= 12;
  else if (form.export_experience === "beginner") score -= 4;
  const text = `${form.industry} ${form.product}`.toLowerCase();
  if (["food", "kimchi", "beverage", "snack", "agri", "frozen", "sauce"].some((k) => text.includes(k))) {
    score -= 5;
  }
  return Math.max(35, Math.min(100, score));
}

export function ExecutiveSummaryCard({
  summary,
  country,
  form,
  certCount,
  aiLabel = "AI 문장: 결정적 템플릿(AI_MODE=mock, LLM 미호출)",
}: {
  summary: string;
  country: CountryScore;
  form: AnalyzeExportRequest;
  certCount: number;
  aiLabel?: string;
}) {
  const readiness = estimateReadiness(form);
  const riskLabel = country.risk_index ?? "—";

  return (
    <div className="overflow-hidden rounded-[28px] border border-slate-200 bg-white shadow-card">
      <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1.55fr)_minmax(0,1fr)]">
        {/* Left — AI summary */}
        <div className="border-b border-slate-100 p-8 lg:border-b-0 lg:border-r">
          <div className="mb-4 flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-navy-gradient text-lg shadow-sm">🤖</span>
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.24em] text-accent-500">Executive Brief</p>
              <p className="text-xs text-slate-400">{aiLabel}</p>
            </div>
          </div>
          <p className="text-[18px] font-extrabold leading-8 tracking-tight text-navy-950">
            {country.country} 진출 종합 판단
          </p>
          <p className="mt-3 whitespace-pre-line text-[16px] leading-8 text-slate-600">{summary}</p>

          <div className="mt-5 flex flex-wrap gap-2">
            <Tag label={`추천 국가 · ${country.country}`} />
            <Tag label={`Suitability · ${country.export_suitability_score}`} />
            <Tag label={`인증 · ${certCount}건`} />
            <Tag label={`Data · ${country.data_source ?? "mock"}`} />
          </div>
        </div>

        {/* Right — Key metrics */}
        <motion.div
          initial={{ opacity: 0, x: 16 }}
          whileInView={{ opacity: 1, x: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5 }}
          className="bg-slate-50/60 p-8"
        >
          <p className="mb-4 text-[10px] font-bold uppercase tracking-[0.24em] text-slate-400">Key Metrics</p>
          <div className="grid grid-cols-2 gap-3">
            <MetricTile label="Market" value={country.market_size} tone="blue" delay={0} progress={country.market_size} />
            <MetricTile label="Growth" value={country.growth_potential} tone="accent" delay={0.08} progress={country.growth_potential} />
            <MetricTile label="Risk Index" value={riskLabel} tone="amber" delay={0.16} hint={country.risk_score != null ? `위험점수 ${country.risk_score}` : undefined} />
            <MetricTile label="Readiness" value={readiness} tone="violet" delay={0.24} progress={readiness} />
          </div>
          <div className="mt-3">
            <MetricTile label="Export Suitability Score" value={country.export_suitability_score} suffix=" /100" tone="navy" delay={0.32} progress={country.export_suitability_score} />
          </div>
        </motion.div>
      </div>
    </div>
  );
}

function Tag({ label }: { label: string }) {
  return (
    <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-[11px] font-semibold text-slate-500">
      {label}
    </span>
  );
}
