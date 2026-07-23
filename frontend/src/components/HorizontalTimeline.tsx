import { motion } from "framer-motion";
import type { RoadmapStep } from "../types/export";

const PHASE = [
  { icon: "🔍", time: "1–2개월", ring: "border-blue-200", dot: "bg-blue-500" },
  { icon: "📋", time: "2–4개월", ring: "border-violet-200", dot: "bg-violet-500" },
  { icon: "🤝", time: "4–6개월", ring: "border-accent-200", dot: "bg-accent-500" },
  { icon: "🚀", time: "6–8개월", ring: "border-amber-200", dot: "bg-amber-500" },
  { icon: "📈", time: "8–12개월", ring: "border-navy-800/20", dot: "bg-navy-800" },
];

export function HorizontalTimeline({ roadmap }: { roadmap: RoadmapStep[] }) {
  return (
    <div className="pb-2">
      <div className="relative grid min-w-0 grid-cols-1 gap-4 sm:grid-cols-2 xl:flex">
        {/* connector line */}
        <div className="absolute left-8 right-8 top-7 hidden h-0.5 bg-gradient-to-r from-blue-400 via-accent-400 to-navy-800 xl:block" />

        {roadmap.map((step, i) => {
          const cfg = PHASE[i % PHASE.length]!;
          return (
            <motion.div
              key={step.phase}
              initial={{ opacity: 0, y: 24 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.45, delay: i * 0.12 }}
              className="relative flex flex-1 flex-col items-center"
            >
              {/* node */}
              <div className={`relative z-10 flex h-14 w-14 items-center justify-center rounded-2xl border-2 bg-white text-xl shadow-sm ${cfg.ring}`}>
                {cfg.icon}
                <span className="absolute -right-1 -top-1 flex h-5 w-5 items-center justify-center rounded-full bg-accent-400 text-navy-950">
                  <svg width="9" height="9" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="4">
                    <path d="M20 6L9 17l-5-5" />
                  </svg>
                </span>
              </div>

              {/* card */}
              <div className={`card-lift mt-4 w-full rounded-[20px] border-2 bg-white p-4 shadow-card ${cfg.ring}`}>
                <div className="flex items-center justify-between">
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-600">
                    {step.phase}
                  </span>
                  <span className="flex items-center gap-1 rounded-full border border-slate-200 px-2 py-0.5 text-[10px] font-semibold text-slate-500">
                    🗓 {cfg.time}
                  </span>
                </div>
                <p className="mt-2.5 text-[10px] font-bold uppercase tracking-[0.16em] text-accent-500">Milestone</p>
                <h4 className="text-sm font-extrabold leading-5 text-navy-950">{step.action}</h4>
                <p className="mt-2 text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">📦 Output</p>
                <p className="mt-0.5 text-[12px] leading-5 text-slate-500">{step.expected_output}</p>
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}
