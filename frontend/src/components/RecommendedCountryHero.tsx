import { motion } from "framer-motion";
import type { CountryScore, RiskSummary } from "../types/export";
import { AnimatedCounter } from "./AnimatedCounter";
import { CircleProgress } from "./CircleProgress";

export function RecommendedCountryHero({
  country,
  risk,
  dataStatus,
}: {
  country: CountryScore;
  risk?: RiskSummary;
  dataStatus?: string | null;
}) {
  const stars = getStarCount(country.export_suitability_score);
  const status = (dataStatus ?? (country.data_source === "K-SURE" ? "live" : "mock")) as
    | "live"
    | "cached"
    | "mock";

  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.65, ease: "easeOut" }}
      className="relative overflow-hidden rounded-[32px] border-2 border-amber-400/30 bg-gradient-to-br from-[#081B33] via-[#0d2a50] to-[#123C73] p-8 text-white shadow-hero"
    >
      {/* Ambient effects */}
      <div className="pointer-events-none absolute inset-0 bg-grid bg-[size:42px_42px] opacity-20" />
      <div className="pointer-events-none absolute right-0 top-0 h-80 w-96 rounded-full bg-amber-400/12 blur-[100px]" />
      <div className="pointer-events-none absolute -left-20 bottom-0 h-56 w-80 rounded-full bg-accent-400/12 blur-[80px]" />

      <div className="relative z-10">
        {/* Badge row */}
        <div className="mb-5 flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-2 rounded-full border border-amber-400/30 bg-amber-400/15 px-4 py-1.5 text-xs font-bold uppercase tracking-[0.24em] text-amber-300">
            🏆 #1 Recommended Market
          </span>
          <PriorityBadge priority={country.priority} />
          {risk && <RiskBadge risk={risk.overall_risk} />}
          <DataStatusBadge status={status} />
        </div>

        {/* Main content */}
        <div className="grid grid-cols-[1fr_auto] gap-8 items-start">
          {/* Left */}
          <div className="min-w-0">
            <div className="mb-4 flex items-center gap-5">
              <span className="text-6xl leading-none">{getFlag(country.country)}</span>
              <div>
                <h2 className="text-4xl font-extrabold leading-tight tracking-tight">
                  {country.country}
                </h2>
                <div className="mt-2 flex items-center gap-3">
                  <StarRating count={stars} />
                  <span className="text-sm text-slate-300">
                    <AnimatedCounter
                      value={country.export_suitability_score}
                      className="font-black text-white"
                    />
                    <span className="text-slate-400">/100</span>
                  </span>
                </div>
              </div>
            </div>

            <p className="mb-4 max-w-xl text-sm leading-7 text-slate-300">
              {country.summary}
            </p>

            {/* AI Insight box */}
            <div className="rounded-2xl border border-white/10 bg-white/5 px-5 py-4">
              <p className="mb-2 text-[10px] font-bold uppercase tracking-[0.22em] text-accent-400">
                🤖 AI Insight
              </p>
              <p className="text-sm leading-6 text-slate-200">{country.score_reason}</p>
            </div>

            {/* K-SURE Evidence strip */}
            <div className="mt-4 rounded-2xl border border-accent-400/25 bg-accent-400/5 px-5 py-4">
              <div className="mb-3 flex items-center justify-between">
                <p className="text-[10px] font-bold uppercase tracking-[0.22em] text-accent-400">
                  🛡 K-SURE 위험지수 반영 근거
                </p>
                <DataStatusBadge status={status} />
              </div>
              <div className="grid grid-cols-3 gap-3">
                <KsureStat label="K-SURE Risk Index" value={country.risk_index ?? "—"} />
                <KsureStat
                  label="Risk Score"
                  value={
                    country.risk_score != null ? `${country.risk_score}/100` : "—"
                  }
                />
                <KsureStat
                  label="Matched Industry"
                  value={country.matched_industry ?? "기본"}
                />
              </div>
            </div>

            {/* Keyword tags */}
            {country.market_keywords.length > 0 && (
              <div className="mt-4 flex flex-wrap gap-2">
                {country.market_keywords.map((kw) => (
                  <span
                    key={kw}
                    className="rounded-full border border-white/12 bg-white/8 px-3 py-1 text-[11px] font-medium text-slate-300"
                  >
                    {kw}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Right: Score circle + Risk indicator */}
          <div className="flex flex-col items-center gap-4 flex-shrink-0">
            <CircleProgress
              value={country.export_suitability_score}
              size={160}
              strokeWidth={11}
              color="#3DDC97"
              trackColor="rgba(255,255,255,0.08)"
              label="Suitability"
              valueClassName="text-white"
              labelClassName="text-white/50"
            />
            {risk && (
              <div className="text-center">
                <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-400">
                  Overall Risk
                </p>
                <p className={`mt-0.5 text-lg font-extrabold ${getRiskTextColor(risk.overall_risk)}`}>
                  {getRILabel(risk.overall_risk)} · {risk.overall_risk}
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Bottom mini metrics */}
        <div className="mt-6 grid grid-cols-4 gap-4 border-t border-white/10 pt-5">
          <MiniMetric label="시장 규모" value={country.market_size} delay={0} />
          <MiniMetric label="성장성" value={country.growth_potential} delay={0.1} />
          <MiniMetric label="수출 적합도" value={country.export_fit} delay={0.2} />
          <MiniMetric label="경쟁 강도" value={country.competition_intensity} delay={0.3} invert />
        </div>
      </div>
    </motion.div>
  );
}

/* ── Sub-components ── */

function StarRating({ count }: { count: number }) {
  return (
    <div className="flex items-center gap-0.5">
      {Array.from({ length: 5 }).map((_, i) => (
        <motion.span
          key={i}
          initial={{ opacity: 0, scale: 0 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.3 + i * 0.08, type: "spring", stiffness: 200 }}
          className={i < count ? "text-amber-400 text-xl" : "text-white/15 text-xl"}
        >
          ★
        </motion.span>
      ))}
    </div>
  );
}

function MiniMetric({
  label,
  value,
  invert = false,
  delay = 0,
}: {
  label: string;
  value: number;
  invert?: boolean;
  delay?: number;
}) {
  const pct = invert ? 100 - value : value;
  return (
    <div>
      <div className="mb-1.5 flex items-center justify-between">
        <span className="text-[10px] font-semibold uppercase tracking-[0.14em] text-slate-400">
          {label}
        </span>
        <span className="text-xs font-bold text-white">{value}</span>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-white/10">
        <motion.div
          className="h-full rounded-full bg-accent-gradient"
          initial={{ width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ duration: 1.3, ease: "easeOut", delay: 0.5 + delay }}
        />
      </div>
    </div>
  );
}

const DATA_STATUS_CFG: Record<
  string,
  { label: string; cls: string; dot: string }
> = {
  live: {
    label: "LIVE DATA",
    cls: "bg-accent-400/15 border-accent-400/30 text-accent-300",
    dot: "bg-accent-400",
  },
  cached: {
    label: "RECENT CACHE",
    cls: "bg-amber-400/15 border-amber-400/30 text-amber-300",
    dot: "bg-amber-400",
  },
  mock: {
    label: "DEMO DATA",
    cls: "bg-slate-400/15 border-slate-400/25 text-slate-300",
    dot: "bg-slate-400",
  },
};

function DataStatusBadge({ status }: { status: string }) {
  const cfg = DATA_STATUS_CFG[status] ?? DATA_STATUS_CFG.mock;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-[10px] font-bold uppercase tracking-[0.16em] ${cfg.cls}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${cfg.dot} animate-ping-slow`} />
      {cfg.label}
    </span>
  );
}

function KsureStat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-xl border border-white/10 bg-white/5 px-3 py-2">
      <p className="text-[9px] font-semibold uppercase tracking-[0.14em] text-slate-400">
        {label}
      </p>
      <p className="mt-0.5 text-sm font-extrabold text-white truncate">{value}</p>
    </div>
  );
}

function PriorityBadge({ priority }: { priority: string }) {
  const p = priority.toLowerCase();
  let cls = "bg-slate-400/15 border-slate-400/25 text-slate-300";
  if (p.includes("high")) cls = "bg-amber-400/15 border-amber-400/25 text-amber-300";
  else if (p.includes("medium")) cls = "bg-blue-400/15 border-blue-400/25 text-blue-300";
  return (
    <span
      className={`rounded-full border px-3 py-1.5 text-[10px] font-bold uppercase tracking-[0.16em] ${cls}`}
    >
      {priority}
    </span>
  );
}

function RiskBadge({ risk }: { risk: string }) {
  const r = risk.toLowerCase();
  let cls = "bg-amber-400/15 border-amber-400/25 text-amber-300";
  if (r.includes("low")) cls = "bg-accent-400/15 border-accent-400/25 text-accent-300";
  else if (r.includes("high")) cls = "bg-red-400/15 border-red-400/25 text-red-300";
  return (
    <span
      className={`rounded-full border px-3 py-1.5 text-[10px] font-bold uppercase tracking-[0.16em] ${cls}`}
    >
      K-SURE {getRILabel(risk)} · {risk} Risk
    </span>
  );
}

/* ── Utilities ── */

function getFlag(country: string) {
  const map: Record<string, string> = {
    "United States": "🇺🇸",
    Vietnam: "🇻🇳",
    "United Arab Emirates": "🇦🇪",
    Japan: "🇯🇵",
    Germany: "🇩🇪",
    China: "🇨🇳",
    Singapore: "🇸🇬",
    Australia: "🇦🇺",
    Canada: "🇨🇦",
    France: "🇫🇷",
  };
  return map[country] ?? "🌍";
}

function getStarCount(score: number) {
  if (score >= 90) return 5;
  if (score >= 75) return 4;
  if (score >= 60) return 3;
  if (score >= 45) return 2;
  return 1;
}

function getRILabel(risk: string) {
  const r = risk.toLowerCase();
  if (r.includes("low")) return "RI2";
  if (r.includes("high")) return "RI4";
  return "RI3";
}

function getRiskTextColor(risk: string) {
  const r = risk.toLowerCase();
  if (r.includes("low")) return "text-accent-400";
  if (r.includes("high")) return "text-red-400";
  return "text-amber-400";
}
