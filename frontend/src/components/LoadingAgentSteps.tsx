import { motion } from "framer-motion";
import { useEffect, useState } from "react";

const STEPS = [
  { icon: "01", label: "기업 정보", desc: "기업 규모와 수출 경험에 따른 준비도" },
  { icon: "02", label: "시장 비교", desc: "후보국별 시장 규모와 성장성" },
  { icon: "03", label: "위험등급", desc: "국가별 등급과 자료 출처" },
  { icon: "04", label: "인증과 규제", desc: "수출 전 확인할 사항의 예시" },
  { icon: "05", label: "진출 전략", desc: "유통 채널과 단계별 실행 계획" },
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
        const active = index === activeIndex;
        return (
          <motion.div
            key={step.label}
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.3, delay: index * 0.06 }}
            className={[
              "flex items-center gap-4 rounded-2xl border px-5 py-3.5 transition-all duration-300",
              active ? "border-navy-800/15 bg-navy-950/4 shadow-sm"
                : "border-slate-100 bg-slate-50",
            ].join(" ")}
          >
            {/* Icon */}
            <div className={[
              "flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-xl text-base transition-all",
              active ? "bg-navy-950 text-white"
                : "bg-white border border-slate-200",
            ].join(" ")}>
              {active ? (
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
                active ? "text-navy-950"
                  : "text-slate-400",
              ].join(" ")}>
                {step.label}
              </p>
              <p className="text-[11px] text-slate-400 mt-0.5">
                {step.desc}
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

      {/* 서버가 진행률을 보내지 않으므로 대기 상태만 표시한다. */}
      <div className="mt-4 h-1.5 rounded-full bg-slate-100 overflow-hidden" role="progressbar" aria-label="보고서 작성 중">
        <motion.div
          className="h-full w-1/3 rounded-full bg-accent-gradient"
          animate={{ x: ["-100%", "300%"] }}
          transition={{ repeat: Infinity, duration: 1.6, ease: "linear" }}
        />
      </div>
    </div>
  );
}
