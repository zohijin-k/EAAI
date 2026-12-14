import { motion } from "framer-motion";
import type { RiskSummary } from "../types/export";
import { RiskGauge } from "./RiskGauge";

// riskDataStatus: provenance.country_risk_sources 의 국가별 상태(live/cached/mock).
// 예전에는 상태와 무관하게 모든 카드에 'K-SURE API' 배지를 붙였다.
export function RiskSummaryCard({
  item,
  index = 0,
  riskDataStatus = null,
}: {
  item: RiskSummary;
  index?: number;
  riskDataStatus?: string | null;
}) {
  return (
    <motion.article
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: index * 0.1 }}
      className="card-lift overflow-hidden rounded-[24px] border border-slate-200 bg-white shadow-card"
    >
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-100 bg-slate-50 px-5 py-3.5">
        <div>
          <p className="text-sm font-extrabold text-navy-950">
            {getFlag(item.country)} {item.country}
          </p>
          <span className={`text-[10px] font-bold ${getOverallTextColor(item.overall_risk)}`}>
            Overall: {item.overall_risk}
          </span>
        </div>
        <KSUREBadge status={riskDataStatus} />
      </div>

      {/* Gauge */}
      <div className="flex justify-center py-5">
        <RiskGauge level={item.overall_risk} />
      </div>

      {/* Risk breakdown */}
      <div className="px-5 pb-4 space-y-2">
        <RiskRow emoji="💱" label="환율 리스크" value={item.exchange_risk} />
        <RiskRow emoji="💳" label="결제 리스크" value={item.payment_risk} />
        <RiskRow emoji="🚢" label="물류 리스크" value={item.logistics_risk} />
        <RiskRow emoji="📜" label="규제 리스크" value={item.regulatory_risk} />
      </div>

      {/* Insight */}
      <div className="mx-4 mb-4 rounded-xl border border-amber-100 bg-amber-50 px-4 py-3">
        <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-amber-600 mb-1">
          Risk Insight
        </p>
        <p className="text-[11px] leading-5 text-slate-600">{item.summary}</p>
      </div>
    </motion.article>
  );
}

function KSUREBadge({ status }: { status: string | null }) {
  const real = status === "live" || status === "cached";
  if (!real) {
    return (
      <div className="flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1">
        <span className="h-1.5 w-1.5 rounded-full bg-slate-400" />
        <span className="text-[9px] font-bold text-slate-500 uppercase tracking-[0.14em]">Demo Data</span>
      </div>
    );
  }
  return (
    <div className="flex items-center gap-1.5 rounded-full border border-accent-200 bg-accent-50 px-2.5 py-1">
      <span className="h-1.5 w-1.5 rounded-full bg-accent-400 animate-ping-slow" />
      <span className="text-[9px] font-bold text-accent-600 uppercase tracking-[0.14em]">
        {status === "cached" ? "K-SURE Cached" : "K-SURE Live"}
      </span>
    </div>
  );
}

function RiskRow({
  emoji,
  label,
  value,
}: {
  emoji: string;
  label: string;
  value: string;
}) {
  return (
    <div className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3.5 py-2.5">
      <div className="flex items-center gap-2">
        <span className="text-sm">{emoji}</span>
        <span className="text-[11px] font-semibold text-slate-500">{label}</span>
      </div>
      <span className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${getChipClass(value)}`}>
        {value}
      </span>
    </div>
  );
}

function getFlag(country: string) {
  const map: Record<string, string> = {
    "United States": "🇺🇸",
    Vietnam: "🇻🇳",
    "United Arab Emirates": "🇦🇪",
    Japan: "🇯🇵",
    Germany: "🇩🇪",
  };
  return map[country] ?? "🌍";
}

function getOverallTextColor(level: string) {
  const l = level.toLowerCase();
  if (l.includes("low")) return "text-emerald-600";
  if (l.includes("high")) return "text-red-600";
  return "text-amber-600";
}

function getChipClass(level: string) {
  const l = level.toLowerCase();
  if (l.includes("low")) return "bg-emerald-100 text-emerald-700";
  if (l.includes("high")) return "bg-red-100 text-red-700";
  return "bg-amber-100 text-amber-700";
}
