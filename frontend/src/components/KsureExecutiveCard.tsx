import { motion } from "framer-motion";
import type { CountryScore, DataSourceStatus, RiskSummary } from "../types/export";
import { RiskGauge } from "./RiskGauge";

const STATUS_CFG: Record<string, { label: string; chip: string; dot: string }> = {
  live: { label: "LIVE", chip: "bg-accent-100 text-accent-700 border-accent-200", dot: "bg-accent-400" },
  cached: { label: "RECENT CACHE", chip: "bg-amber-100 text-amber-700 border-amber-200", dot: "bg-amber-400" },
  mock: { label: "DEMO DATA", chip: "bg-slate-100 text-slate-500 border-slate-200", dot: "bg-slate-400" },
};

export function KsureExecutiveCard({
  country,
  risk,
  source,
  dataStatus = "mock",
}: {
  country: CountryScore;
  risk?: RiskSummary;
  source?: DataSourceStatus;
  dataStatus?: string;
}) {
  const cfg = STATUS_CFG[dataStatus] ?? STATUS_CFG.mock;
  const level = risk?.overall_risk ?? "Medium";

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      transition={{ duration: 0.5 }}
      className="overflow-hidden rounded-[28px] border border-slate-200 bg-white shadow-card"
    >
      <div className="flex items-center justify-between border-b border-slate-100 bg-gradient-to-r from-navy-950/5 to-transparent px-7 py-5">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-navy-gradient text-lg shadow-sm">🛡</span>
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.24em] text-accent-500">K-SURE Risk Dashboard</p>
            <p className="text-sm font-extrabold text-navy-950">한국무역보험공사 국가별 업종별 위험지수</p>
          </div>
        </div>
        <span className={`flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-[10px] font-bold uppercase tracking-[0.14em] ${cfg.chip}`}>
          <span className={`h-1.5 w-1.5 rounded-full ${cfg.dot} ${dataStatus !== "mock" ? "animate-ping-slow" : ""}`} />
          {cfg.label}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-6 p-7 lg:grid-cols-[auto_minmax(0,1fr)]">
        {/* Gauge */}
        <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-100 bg-slate-50 px-8 py-5">
          <RiskGauge level={level} />
          <p className="mt-2 text-2xl font-black text-navy-950">{country.risk_index ?? "—"}</p>
          <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-400">Risk Index</p>
        </div>

        {/* Meta grid */}
        <div className="grid grid-cols-2 gap-3">
          <MetaCell label="Risk Score" value={country.risk_score != null ? `${country.risk_score}/100` : "—"} accent />
          <MetaCell label="Matched Industry" value={country.matched_industry ?? source?.industry_matched ?? "기본"} />
          <MetaCell label="Source" value={country.data_source === "K-SURE" ? "K-SURE (공공데이터)" : "Demo"} />
          <MetaCell label="Data Status" value={cfg.label} />
          <MetaCell label="Cache" value={formatCache(source?.cache_age_seconds, dataStatus)} />
          <MetaCell label="Last Updated" value={formatFetched(source?.fetched_at)} />
        </div>
      </div>

      {risk && (
        <div className="mx-7 mb-6 rounded-2xl border border-amber-100 bg-amber-50 px-5 py-3.5">
          <p className="mb-1 text-[10px] font-bold uppercase tracking-[0.18em] text-amber-600">Risk Insight</p>
          <p className="text-[13px] leading-6 text-slate-600">{risk.summary}</p>
        </div>
      )}
    </motion.div>
  );
}

function MetaCell({ label, value, accent = false }: { label: string; value: string; accent?: boolean }) {
  return (
    <div className={`rounded-xl border px-4 py-3 ${accent ? "border-accent-200 bg-accent-50" : "border-slate-100 bg-slate-50"}`}>
      <p className="text-[9px] font-bold uppercase tracking-[0.16em] text-slate-400">{label}</p>
      <p className={`mt-1 text-sm font-extrabold ${accent ? "text-accent-700" : "text-navy-950"}`}>{value}</p>
    </div>
  );
}

function formatFetched(value?: string | null): string {
  if (!value) return "—";
  return value.replace("T", " ");
}

function formatCache(seconds?: number | null, status?: string): string {
  if (status === "mock") return "—";
  if (seconds == null) return "실시간";
  if (seconds < 60) return `${seconds}s ago`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  return `${Math.floor(seconds / 3600)}h ago`;
}
