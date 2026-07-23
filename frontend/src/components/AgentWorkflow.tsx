import { motion } from "framer-motion";
import type { AnalyzeExportResponse } from "../types/export";

const STEPS = [
  { id: "company", label: "Company Agent", icon: "🏢", desc: "기업 프로파일 분석 · 수출 준비도 평가" },
  { id: "market", label: "Market Agent", icon: "📊", desc: "후보 국가 시장 탐색 · 경쟁 환경 분석" },
  { id: "score", label: "Score Engine", icon: "⭐", desc: "Export Suitability Score 산출" },
  { id: "risk", label: "Risk Agent", icon: "🛡", desc: "국가별 리스크 지수 분석 · K-SURE API 연동" },
  { id: "regulation", label: "Regulation Agent", icon: "📋", desc: "인증/규제 요구사항 정리" },
  { id: "strategy", label: "Strategy Agent", icon: "🎯", desc: "시장진입 전략 · 로드맵 수립" },
  { id: "summary", label: "AI Summary", icon: "🤖", desc: "Executive Summary 생성" },
  { id: "ksure", label: "K-SURE API", icon: "🔗", desc: "공공데이터 연동 완료" },
  { id: "reviewer", label: "Reviewer Agent", icon: "🔎", desc: "전략 정합성 · 근거 · 실행 가능성 최종 검토" },
];

// Simulated agent durations (ms)
const SIM_DURATIONS = [820, 1240, 560, 1180, 740, 1340, 980, 420, 760];

const TRACE_PREFIX: Record<string, string[]> = {
  company: ["Company Agent:"],
  market: ["Market Agent:"],
  score: ["Score Engine:"],
  risk: ["Risk Agent:"],
  regulation: ["Regulation Agent:"],
  strategy: ["Strategy Agent:"],
  summary: ["AI Service:"],
  ksure: ["K-SURE Risk Index"],
  reviewer: ["Reviewer Agent:"],
};

export function AgentWorkflow({
  items,
  ksureConnected,
  review,
}: {
  items: string[];
  ksureConnected: boolean;
  review?: AnalyzeExportResponse["review"];
}) {
  const traceValue = (stepId: string) =>
    items.find((item) =>
      (TRACE_PREFIX[stepId] ?? []).some((prefix) => item.startsWith(prefix))
    );
  const traceVerdict = items
    .find((item) => item.startsWith("Reviewer verdict:"))
    ?.split(":")
    .slice(1)
    .join(":")
    .trim()
    .toLowerCase();
  const verdict = review?.verdict ?? (
    traceVerdict === "approved" || traceVerdict === "revised" || traceVerdict === "skipped"
      ? traceVerdict
      : undefined
  );
  const reviewSummary =
    review?.review_summary ??
    items
      .find((item) => item.startsWith("Review Summary:"))
      ?.replace("Review Summary:", "")
      .trim();
  const issues = review?.issues ?? [];
  const verdictLabel =
    verdict === "approved" ? "Approved" : verdict === "revised" ? "Revised" : "Skipped";
  const verdictClass =
    verdict === "approved"
      ? "border-accent-200 bg-accent-100 text-accent-700"
      : verdict === "revised"
      ? "border-amber-200 bg-amber-100 text-amber-700"
      : "border-slate-200 bg-slate-100 text-slate-500";

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="overflow-hidden rounded-[28px] border border-slate-200 bg-white shadow-card"
    >
      {/* Header */}
      <div className="bg-navy-gradient flex flex-wrap items-start justify-between gap-4 px-4 py-5 sm:px-8">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.28em] text-accent-400 mb-1">
            Multi-Agent Pipeline
          </p>
          <h2 className="text-xl font-extrabold text-white">AI Agent Workflow</h2>
          <p className="mt-0.5 text-xs text-slate-400">
            단계별 Agent가 역할을 분담해 수출 전략 보고서를 생성했습니다
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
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
      <div className="px-4 py-6 sm:px-8">
        <div className="relative">
          {/* Vertical guide line */}
          <div className="absolute left-5 top-5 bottom-5 w-px bg-gradient-to-b from-accent-400 via-accent-400/50 to-slate-200" />

          <div className="space-y-3">
            {STEPS.map((step, index) => {
              const traceMsg = traceValue(step.id);
              const simMs = SIM_DURATIONS[index] ?? 800;

              return (
                <motion.div
                  key={step.id}
                  initial={{ opacity: 0, x: -16 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.4, delay: index * 0.07 }}
                  className="relative flex items-start gap-3 pl-12 sm:gap-5 sm:pl-14"
                >
                  {/* Step dot */}
                  <div className="absolute left-0 top-0 flex h-10 w-10 items-center justify-center rounded-full bg-accent-400 text-navy-950 shadow-glow-accent z-10">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3.5">
                      <path d="M20 6L9 17l-5-5" />
                    </svg>
                  </div>

                  {/* Content card */}
                  <div className="flex-1 rounded-2xl border border-slate-100 bg-slate-50 px-4 py-3">
                    <div className="flex flex-col items-start justify-between gap-3 sm:flex-row">
                      <div className="flex min-w-0 items-center gap-2">
                        <span className="text-base">{step.icon}</span>
                        <div>
                          <p className="text-sm font-bold text-navy-950">{step.label}</p>
                          <p className="text-[11px] text-slate-500 mt-0.5">{step.desc}</p>
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center gap-2 sm:flex-shrink-0">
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

        {/* Reviewer result */}
        {(verdict || reviewSummary) && (
          <div className="mt-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex min-w-0 items-center gap-3">
                <span className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl bg-navy-950 text-lg">
                  🔎
                </span>
                <div className="min-w-0">
                  <p className="text-sm font-extrabold text-navy-950">Reviewer Agent</p>
                  <p className="text-[11px] text-slate-500">Strategy Quality Gate</p>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <span className={`rounded-full border px-3 py-1 text-[10px] font-bold uppercase tracking-[0.12em] ${verdictClass}`}>
                  {verdictLabel}
                </span>
                <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-[10px] font-bold text-slate-600">
                  Issues · {issues.length}
                </span>
              </div>
            </div>

            <div className="mt-4 rounded-xl border border-slate-100 bg-slate-50 p-4">
              <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">
                Review Summary
              </p>
              <p className="mt-1.5 break-words text-sm leading-6 text-slate-700">
                {reviewSummary || "검토가 완료되었으며 기존 Strategy 결과를 유지했습니다."}
              </p>
            </div>

            {issues.length > 0 && (
              <div className="mt-3 space-y-2">
                {issues.map((issue, index) => (
                  <div
                    key={`${index}-${issue}`}
                    className="flex items-start gap-2 rounded-xl border border-amber-100 bg-amber-50 px-3 py-2 text-xs leading-5 text-amber-800"
                  >
                    <span className="font-bold">{index + 1}</span>
                    <span className="min-w-0 break-words">{issue}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Summary bar */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-accent-200 bg-accent-50 px-4 py-3 sm:px-5">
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
