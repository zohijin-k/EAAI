import { motion } from "framer-motion";
import type { RoadmapStep } from "../types/export";

const PHASE_CONFIG = [
  { icon: "🔍", color: "bg-blue-500", border: "border-blue-200", badge: "bg-blue-100 text-blue-700", duration: "1–2개월" },
  { icon: "📋", color: "bg-violet-500", border: "border-violet-200", badge: "bg-violet-100 text-violet-700", duration: "2–4개월" },
  { icon: "🤝", color: "bg-accent-500", border: "border-accent-200", badge: "bg-accent-100 text-accent-600", duration: "4–6개월" },
  { icon: "🚀", color: "bg-amber-500", border: "border-amber-200", badge: "bg-amber-100 text-amber-700", duration: "6–8개월" },
  { icon: "📈", color: "bg-navy-800", border: "border-navy-800/20", badge: "bg-navy-950/10 text-navy-800", duration: "8–12개월" },
];

export function RoadmapTimeline({ roadmap }: { roadmap: RoadmapStep[] }) {
  return (
    <div className="relative">
      {/* Vertical guide line */}
      <div className="absolute left-[27px] top-8 bottom-8 w-0.5 bg-gradient-to-b from-blue-400 via-accent-400 to-navy-800 rounded-full" />

      <div className="space-y-5">
        {roadmap.map((step, index) => {
          const cfg = PHASE_CONFIG[index % PHASE_CONFIG.length]!;
          return (
            <motion.div
              key={step.phase}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.45, delay: index * 0.1 }}
              className="flex gap-5"
            >
              {/* Phase icon dot */}
              <div className="relative z-10 flex-shrink-0">
                <div className={`flex h-14 w-14 items-center justify-center rounded-2xl border-2 bg-white text-xl shadow-sm ${cfg.border}`}>
                  {cfg.icon}
                </div>
              </div>

              {/* Content card */}
              <div className={`card-lift flex-1 overflow-hidden rounded-[20px] border-2 bg-white shadow-card ${cfg.border}`}>
                {/* Card header */}
                <div className="flex items-center justify-between border-b border-slate-100 bg-slate-50 px-5 py-3">
                  <div className="flex items-center gap-2">
                    <span className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] ${cfg.badge}`}>
                      {step.phase}
                    </span>
                    <span className="text-[10px] text-slate-400 font-semibold">
                      Step {index + 1} / {roadmap.length}
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1">
                    <span className="text-[10px]">🗓</span>
                    <span className="text-[10px] font-semibold text-slate-500">{cfg.duration}</span>
                  </div>
                </div>

                {/* Card body */}
                <div className="p-5">
                  <h3 className="text-base font-extrabold text-navy-950 mb-3">{step.action}</h3>
                  <div className={`rounded-xl px-4 py-3 ${cfg.badge.split(" ")[0]?.replace("text", "bg") ?? "bg-slate-50"} bg-opacity-20`}
                    style={{ background: "rgba(248,250,252,1)" }}>
                    <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-slate-400 mb-1">
                      📦 Expected Output
                    </p>
                    <p className="text-xs leading-5 text-slate-600">{step.expected_output}</p>
                  </div>
                </div>
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}
