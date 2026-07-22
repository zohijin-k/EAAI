import { motion } from "framer-motion";

const STEPS = [
  { id: "company", label: "Company Agent", icon: "🏢", desc: "기업 프로파일 분석 · 수출 준비도 평가" },
  { id: "market", label: "Market Agent", icon: "📊", desc: "후보 국가 시장 탐색 · 경쟁 환경 분석" },
  { id: "score", label: "Score Engine", icon: "⭐", desc: "Export Suitability Score 산출" },
  { id: "risk", label: "Risk Agent", icon: "🛡", desc: "국가별 리스크 지수 분석 · K-SURE API 연동" },
  { id: "regulation", label: "Regulation Agent", icon: "📋", desc: "인증/규제 요구사항 정리" },
  { id: "strategy", label: "Strategy Agent", icon: "🎯", desc: "시장진입 전략 · 로드맵 수립" },
  { id: "summary", label: "AI Summary", icon: "🤖", desc: "Executive Summary 생성" },
  { id: "ksure", label: "K-SURE API", icon: "🔗", desc: "공공데이터 연동 완료" },
];

// Simulated agent durations (ms)
const SIM_DURATIONS = [820, 1240, 560, 1180, 740, 1340, 980, 420];

export function AgentWorkflow({
  items,
  ksureConnected,
}: {
  items: string[];
  ksureConnected: boolean;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="overflow-hidden rounded-[28px] border border-slate-200 bg-white shadow-card"
    >
      {/* Header */}
      <div className="bg-navy-gradient flex items-center justify-between px-8 py-5">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.28em] text-accent-400 mb-1">
            Multi-Agent Pipeline
          </p>
          <h2 className="text-xl font-extrabold text-white">AI Agent Workflow</h2>
          <p className="mt-0.5 text-xs text-slate-400">
            단계별 Agent가 역할을 분담해 수출 전략 보고서를 생성했습니다
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span
            className={[
              "rounded-full px-4 py-2 text-[10px] font-bold uppercase tracking-[0.16em] flex items-center gap-1.5",
              ksureConnected
                ? "border border-accent-400/35 bg-accent-400/15 text-accent-300"
                : "border border-amber-400/35 bg-amber-400/15 text-amber-300",
            ].join(" ")}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${ksureConnected ? "bg-accent-400 animate-ping-slow" : "bg-amber-400"}`} />
            {ksureConnected ? "K-SURE Connected" : "K-SURE Fallback"}
          </span>
        </div>
      </div>

      {/* Timeline body */}
      <div className="px-8 py-6">
        <div className="relative">
          {/* Vertical guide line */}
          <div className="absolute left-5 top-5 bottom-5 w-px bg-gradient-to-b from-accent-400 via-accent-400/50 to-slate-200" />

          <div className="space-y-3">
            {STEPS.map((step, index) => {
              const traceMsg = items[index];
              const simMs = SIM_DURATIONS[index] ?? 800;

              return (
                <motion.div
                  key={step.id}
                  initial={{ opacity: 0, x: -16 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.4, delay: index * 0.07 }}
                  className="relative flex items-start gap-5 pl-14"
                >
                  {/* Step dot */}
                  <div className="absolute left-0 top-0 flex h-10 w-10 items-center justify-center rounded-full bg-accent-400 text-navy-950 shadow-glow-accent z-10">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3.5">
                      <path d="M20 6L9 17l-5-5" />
                    </svg>
                  </div>

                  {/* Content card */}
                  <div className="flex-1 rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-center gap-2">
                        <span className="text-base">{step.icon}</span>
                        <div>
                          <p className="text-sm font-bold text-navy-950">{step.label}</p>
                          <p className="text-[11px] text-slate-500 mt-0.5">{step.desc}</p>
                        </div>
                      </div>
                      <div className="flex-shrink-0 flex items-center gap-2">
                        <span className="text-[10px] font-semibold text-slate-400">
                          {simMs}ms
                        </span>
                        <span className="rounded-full bg-accent-100 border border-accent-200 px-2.5 py-0.5 text-[10px] font-bold text-accent-600 uppercase">
                          ✓ Done
                        </span>
                      </div>
                    </div>
                    {traceMsg && (
                      <p className="mt-2 text-[11px] leading-5 text-slate-500 border-t border-slate-100 pt-2">
                        {traceMsg}
                      </p>
                    )}
                  </div>
                </motion.div>
              );
            })}
          </div>
        </div>

        {/* Summary bar */}
        <div className="mt-5 flex items-center justify-between rounded-2xl border border-accent-200 bg-accent-50 px-5 py-3">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-accent-400" />
            <span className="text-xs font-bold text-accent-700">
              {STEPS.length} Agents 실행 완료 · 총 {SIM_DURATIONS.reduce((a, b) => a + b, 0).toLocaleString()}ms
            </span>
          </div>
          <span className="text-[10px] font-semibold text-accent-600 uppercase tracking-[0.14em]">
            Multi-Agent Workflow
          </span>
        </div>
      </div>
    </motion.div>
  );
}
