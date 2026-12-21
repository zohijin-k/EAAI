import { motion } from "framer-motion";
import type { DataSourceStatus } from "../types/export";

const META: Record<string, { icon: string; full: string }> = {
  "K-SURE Risk Index": { icon: "🛡", full: "한국무역보험공사" },
  "K-SURE": { icon: "🛡", full: "한국무역보험공사" },
  KOTRA: { icon: "📊", full: "대한무역투자진흥공사" },
  EXIM: { icon: "🏦", full: "한국수출입은행" },
};

const STATUS: Record<string, { badge: string; dot: string; border: string; text: string }> = {
  live: { badge: "bg-accent-100 text-accent-700 border-accent-200", dot: "bg-accent-400", border: "border-accent-300", text: "Connected · LIVE" },
  cached: { badge: "bg-amber-100 text-amber-700 border-amber-200", dot: "bg-amber-400", border: "border-amber-300", text: "Connected · CACHED" },
  mock: { badge: "bg-slate-100 text-slate-500 border-slate-200", dot: "bg-slate-300", border: "border-slate-200", text: "Demo data" },
};

export function PublicDataIntelligence({
  dataSources,
  ksureStatus = "mock",
  recommendedCountry,
  riskIndex,
}: {
  dataSources?: DataSourceStatus[];
  ksureStatus?: string;
  recommendedCountry: string;
  riskIndex?: string | null;
}) {
  const sources =
    dataSources && dataSources.length > 0
      ? dataSources
      : [
          { name: "K-SURE Risk Index", status: "fallback", mode: "mock", description: "국가별 업종별 위험지수", data_status: "mock" } as DataSourceStatus,
          { name: "KOTRA", status: "fallback", mode: "mock", description: "수입규제·해외인증 정보", data_status: "mock" } as DataSourceStatus,
          { name: "EXIM", status: "fallback", mode: "mock", description: "해외경제 국가위험도", data_status: "mock" } as DataSourceStatus,
        ];

  return (
    <div className="overflow-hidden rounded-[28px] border border-slate-200 bg-white shadow-card">
      {/* source status row */}
      <div className="grid grid-cols-1 gap-4 border-b border-slate-100 p-4 sm:p-7 md:grid-cols-3">
        {sources.map((src, i) => {
          const isKsure = src.name.startsWith("K-SURE");
          const ds = isKsure ? ksureStatus : "mock";
          const cfg = STATUS[ds] ?? STATUS.mock;
          const meta = META[src.name] ?? { icon: "🔗", full: "" };
          return (
            <motion.div
              key={src.name}
              initial={{ opacity: 0, y: 14 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.4, delay: i * 0.1 }}
              className={`rounded-2xl border-2 bg-white p-4 ${cfg.border}`}
            >
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <span className="text-2xl">{meta.icon}</span>
                <span className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.14em] ${cfg.badge}`}>
                  <span className={`h-1.5 w-1.5 rounded-full ${cfg.dot} ${ds !== "mock" ? "animate-ping-slow" : ""}`} />
                  {/* KOTRA·EXIM 은 어댑터가 자리표시자다: 연결된 적이 없고 예시 값만 쓴다. */}
                  {isKsure ? cfg.text : "미연동 · Demo data"}
                </span>
              </div>
              <p className="text-base font-extrabold text-navy-950">{src.name==="KOTRA"?"KOTRA 인증·규제":src.name}</p>
              <p className="text-[11px] text-slate-400">{meta.full}</p>
              <p className="mt-1 text-xs text-slate-500">{src.description}</p>
            </motion.div>
          );
        })}
      </div>

      {/* flow diagram */}
      <div className="bg-slate-50/60 px-4 py-7 sm:px-7">
        <p className="mb-5 text-[10px] font-bold uppercase tracking-[0.24em] text-slate-400">
          How public data drives the AI decision
        </p>
        <div className="flex flex-col items-stretch gap-3 md:flex-row md:items-center">
          <FlowNode icon="🛡" title="K-SURE" sub={riskIndex ?? "Risk Index"} tone="accent" />
          <Arrow />
          <FlowNode icon="🔢" title="Risk Score" sub="RI → 점수 변환" tone="blue" />
          <Arrow />
          <FlowNode icon="⭐" title="Score Engine" sub="가중 합산 20%" tone="violet" />
          <Arrow />
          <FlowNode icon="🏆" title="Recommendation" sub={recommendedCountry} tone="amber" />
        </div>
      </div>
    </div>
  );
}

const TONE: Record<string, string> = {
  accent: "border-accent-200 bg-accent-50 text-accent-700",
  blue: "border-blue-200 bg-blue-50 text-blue-700",
  violet: "border-violet-200 bg-violet-50 text-violet-700",
  amber: "border-amber-200 bg-amber-50 text-amber-700",
};

function FlowNode({ icon, title, sub, tone }: { icon: string; title: string; sub: string; tone: string }) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      whileInView={{ opacity: 1, scale: 1 }}
      viewport={{ once: true }}
      transition={{ duration: 0.4 }}
      className={`flex flex-1 items-center gap-3 rounded-2xl border-2 px-4 py-3 ${TONE[tone] ?? TONE.accent}`}
    >
      <span className="text-2xl">{icon}</span>
      <div className="min-w-0">
        <p className="text-sm font-extrabold text-navy-950">{title}</p>
        <p className="truncate text-[11px] text-slate-500">{sub}</p>
      </div>
    </motion.div>
  );
}

function Arrow() {
  return (
    <div className="flex items-center justify-center text-slate-300">
      <span className="hidden md:block">→</span>
      <span className="block md:hidden">↓</span>
    </div>
  );
}
