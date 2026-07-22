import { motion } from "framer-motion";
import { useEffect, useState } from "react";

const STEPS = [
  { icon: "🏢", label: "Company Agent", desc: "기업 프로파일 분석 중..." },
  { icon: "📊", label: "Market Agent", desc: "후보 국가 시장 탐색 중..." },
  { icon: "🔗", label: "K-SURE API", desc: "공공 리스크 지수 조회 중..." },
  { icon: "📋", label: "Regulation Agent", desc: "인증/규제 정보 수집 중..." },
  { icon: "🎯", label: "Strategy Agent", desc: "수출 전략 보고서 생성 중..." },
];

export function LoadingAgentSteps() {
  const [activeIndex, setActiveIndex] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setActiveIndex((c) => (c >= STEPS.length - 1 ? 0 : c + 1));
    }, 900);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="mt-5 space-y-2.5">
      {STEPS.map((step, index) => {
        const completed = index < activeIndex;
        const active = index === activeIndex;
        return (
          <motion.div
            key={step.label}
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.3, delay: index * 0.06 }}
            className={[
              "flex items-center gap-4 rounded-2xl border px-5 py-3.5 transition-all duration-300",
              completed ? "border-accent-200 bg-accent-50"
                : active ? "border-navy-800/15 bg-navy-950/4 shadow-sm"
                : "border-slate-100 bg-slate-50",
            ].join(" ")}
          >
            {/* Icon */}
            <div className={[
              "flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-xl text-base transition-all",
              completed ? "bg-accent-400 text-navy-950"
                : active ? "bg-navy-950"
                : "bg-white border border-slate-200",
            ].join(" ")}>
              {completed ? (
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3.5">
                  <path d="M20 6L9 17l-5-5" />
                </svg>
              ) : active ? (
                <motion.span
                  animate={{ opacity: [1, 0.5, 1] }}
                  transition={{ repeat: Infinity, duration: 0.9 }}
                >
                  {step.icon}
                </motion.span>
              ) : (
                <span>{step.icon}</span>
              )}
            </div>

            {/* Text */}
            <div className="flex-1 min-w-0">
              <p className={[
                "text-sm font-bold leading-tight",
                completed ? "text-accent-700"
                  : active ? "text-navy-950"
                  : "text-slate-400",
              ].join(" ")}>
                {step.label}
              </p>
              <p className="text-[11px] text-slate-400 mt-0.5">
                {completed ? "완료" : step.desc}
              </p>
            </div>

            {/* Active indicator */}
            {active && (
              <div className="flex gap-1 flex-shrink-0">
                {[0, 1, 2].map((i) => (
                  <motion.div
                    key={i}
                    className="h-1.5 w-1.5 rounded-full bg-accent-400"
                    animate={{ opacity: [0.3, 1, 0.3] }}
                    transition={{ repeat: Infinity, duration: 0.9, delay: i * 0.2 }}
                  />
                ))}
              </div>
            )}
          </motion.div>
        );
      })}

      {/* Progress bar */}
      <div className="mt-4 space-y-1.5">
        <div className="flex justify-between text-[10px] font-semibold text-slate-400 uppercase tracking-[0.14em]">
          <span>분석 진행률</span>
          <span>{Math.round((activeIndex / (STEPS.length - 1)) * 100)}%</span>
        </div>
        <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
          <motion.div
            className="h-full rounded-full bg-accent-gradient"
            animate={{ width: `${(activeIndex / (STEPS.length - 1)) * 100}%` }}
            transition={{ duration: 0.5 }}
          />
        </div>
      </div>
    </div>
  );
}
