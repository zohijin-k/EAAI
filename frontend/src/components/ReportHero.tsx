import { motion } from "framer-motion";
import type { CountryScore, RiskSummary } from "../types/export";
import { CircleProgress } from "./CircleProgress";
import { DownloadReportButton } from "./DownloadReportButton";

const DATA_STATUS = {
  live: { label: "K-SURE LIVE", cls: "border-accent-400/35 bg-accent-400/15 text-accent-300", dot: "bg-accent-400" },
  cached: { label: "K-SURE CACHED", cls: "border-amber-400/35 bg-amber-400/15 text-amber-300", dot: "bg-amber-400" },
  mock: { label: "K-SURE DEMO", cls: "border-slate-400/30 bg-slate-400/10 text-slate-300", dot: "bg-slate-400" },
};

export function ReportHero({
  country,
  risk,
  dataStatus = "mock",
  aiLabel = "AI 문장: 결정적 템플릿(AI_MODE=mock, LLM 미호출)",
  aiIsLlm = false,
  onDownload,
  downloadLoading = false,
}: {
  country: CountryScore;
  risk?: RiskSummary;
  dataStatus?: string;
  // 문장 출처(LLM/템플릿). K-SURE 상태와 따로 보여 준다.
  aiLabel?: string;
  aiIsLlm?: boolean;
  onDownload?: () => void;
  downloadLoading?: boolean;
}) {
  const stars = starCount(country.export_suitability_score);
  const status = (DATA_STATUS as Record<string, typeof DATA_STATUS.live>)[dataStatus] ?? DATA_STATUS.mock;

  return (
    <motion.section
      initial={{ opacity: 0, y: 26 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.7, ease: "easeOut" }}
      className="relative overflow-hidden rounded-[36px] border border-white/10 bg-gradient-to-br from-[#06152b] via-[#0d2a50] to-[#123C73] px-6 py-8 text-white shadow-hero md:px-10 md:py-9"
    >
      {/* ambient */}
      <div className="pointer-events-none absolute inset-0 bg-grid bg-[size:46px_46px] opacity-[0.12]" />
      <div className="pointer-events-none absolute -right-10 -top-20 h-96 w-96 rounded-full bg-accent-400/12 blur-[120px]" />
      <div className="pointer-events-none absolute -left-24 bottom-0 h-72 w-96 rounded-full bg-amber-400/10 blur-[110px]" />

      <div className="relative z-10">
        {/* top bar */}
        <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <div className="flex min-w-0 items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent-400/20 text-lg">🤖</span>
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.34em] text-accent-400">AI Export Report</p>
              <p className="text-[11px] text-slate-400">{aiLabel}</p>
            </div>
          </div>
          <DownloadReportButton variant="dark" onClick={onDownload} loading={downloadLoading} />
        </div>

        {/* main */}
        <div className="grid grid-cols-1 items-center gap-8 lg:grid-cols-[1fr_auto]">
          <div className="min-w-0">
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-2 rounded-full border border-amber-400/30 bg-amber-400/15 px-4 py-1.5 text-[11px] font-bold uppercase tracking-[0.2em] text-amber-300">
                🏆 #1 Recommended Market
              </span>
              <PriorityBadge priority={country.priority} />
              <span className={`inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-[10px] font-bold uppercase tracking-[0.16em] ${status.cls}`}>
                <span className={`h-1.5 w-1.5 rounded-full ${status.dot} animate-ping-slow`} />
                {status.label}
              </span>
              <span className="inline-flex items-center rounded-full border border-slate-400/30 bg-slate-400/10 px-3.5 py-1.5 text-[10px] font-bold uppercase tracking-[0.16em] text-slate-300">
                {aiIsLlm ? "AI LLM" : "AI MOCK · 템플릿"}
              </span>
            </div>

            <div className="flex min-w-0 flex-wrap items-center gap-3 sm:gap-5">
              <span className="text-5xl leading-none drop-shadow-lg sm:text-7xl">{flag(country.country)}</span>
              <div className="min-w-0">
                <h1 className="break-words text-[34px] font-black leading-[1.02] tracking-tight sm:text-[44px] md:text-[52px]">{country.country}</h1>
                <div className="mt-2 flex flex-wrap items-center gap-3">
                  <StarRating count={stars} />
                  {risk && (
                    <span className="text-sm text-slate-300">
                      Overall Risk · <span className="font-bold text-white">{risk.overall_risk}</span>
                    </span>
                  )}
                </div>
              </div>
            </div>

            <p className="mt-5 max-w-2xl text-[17px] leading-8 text-slate-200 md:text-[18px]">{country.score_reason}</p>

            <div className="mt-5 flex flex-wrap gap-2">
              {country.market_keywords.map((kw) => (
                <span key={kw} className="rounded-full border border-white/12 bg-white/8 px-3 py-1 text-[11px] font-medium text-slate-300">
                  {kw}
                </span>
              ))}
            </div>
          </div>

          {/* score */}
          <div className="flex min-w-0 flex-col items-center gap-3 rounded-[28px] border border-white/10 bg-white/5 px-4 py-7 sm:px-8">
            <p className="text-[10px] font-bold uppercase tracking-[0.24em] text-slate-400">Export Suitability Score</p>
            <CircleProgress
              value={country.export_suitability_score}
              size={168}
              strokeWidth={12}
              color="#3DDC97"
              trackColor="rgba(255,255,255,0.08)"
              label="/ 100"
              valueClassName="text-white"
              labelClassName="text-white/40"
            />
            <PriorityBadge priority={country.priority} large />
          </div>
        </div>
      </div>
    </motion.section>
  );
}

function StarRating({ count }: { count: number }) {
  return (
    <div className="flex items-center gap-0.5">
      {Array.from({ length: 5 }).map((_, i) => (
        <motion.span
          key={i}
          initial={{ opacity: 0, scale: 0 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.35 + i * 0.08, type: "spring", stiffness: 200 }}
          className={i < count ? "text-2xl text-amber-400" : "text-2xl text-white/15"}
        >
          ★
        </motion.span>
      ))}
    </div>
  );
}

function PriorityBadge({ priority, large = false }: { priority: string; large?: boolean }) {
  const p = priority.toLowerCase();
  let cls = "bg-slate-400/15 border-slate-400/25 text-slate-300";
  if (p.includes("high")) cls = "bg-amber-400/15 border-amber-400/30 text-amber-300";
  else if (p.includes("medium")) cls = "bg-blue-400/15 border-blue-400/30 text-blue-300";
  else if (p.includes("review")) cls = "bg-violet-400/15 border-violet-400/30 text-violet-300";
  return (
    <span className={`rounded-full border font-bold uppercase tracking-[0.16em] ${cls} ${large ? "px-4 py-1.5 text-xs" : "px-3 py-1.5 text-[10px]"}`}>
      {priority} Priority
    </span>
  );
}

function starCount(score: number) {
  if (score >= 90) return 5;
  if (score >= 78) return 4;
  if (score >= 66) return 3;
  if (score >= 50) return 2;
  return 1;
}

function flag(country: string) {
  const map: Record<string, string> = {
    "United States": "🇺🇸", Vietnam: "🇻🇳", "United Arab Emirates": "🇦🇪",
    Japan: "🇯🇵", Germany: "🇩🇪", China: "🇨🇳", Singapore: "🇸🇬",
    Australia: "🇦🇺", Canada: "🇨🇦", France: "🇫🇷",
  };
  return map[country] ?? "🌍";
}
