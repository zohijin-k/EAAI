import { motion } from "framer-motion";
import { AnimatedCounter } from "./AnimatedCounter";

type Tone = "accent" | "blue" | "violet" | "amber" | "navy" | "slate";

const TONE: Record<Tone, { text: string; bg: string; ring: string; bar: string }> = {
  accent: { text: "text-accent-600", bg: "bg-accent-50", ring: "border-accent-200", bar: "from-accent-400 to-accent-600" },
  blue: { text: "text-blue-600", bg: "bg-blue-50", ring: "border-blue-200", bar: "from-blue-400 to-blue-600" },
  violet: { text: "text-violet-600", bg: "bg-violet-50", ring: "border-violet-200", bar: "from-violet-400 to-violet-600" },
  amber: { text: "text-amber-600", bg: "bg-amber-50", ring: "border-amber-200", bar: "from-amber-400 to-amber-600" },
  navy: { text: "text-navy-800", bg: "bg-navy-950/5", ring: "border-navy-800/15", bar: "from-navy-800 to-navy-950" },
  slate: { text: "text-slate-600", bg: "bg-slate-50", ring: "border-slate-200", bar: "from-slate-400 to-slate-600" },
};

export function MetricTile({
  label,
  value,
  suffix = "",
  tone = "accent",
  delay = 0,
  hint,
  progress,
}: {
  label: string;
  value: number | string;
  suffix?: string;
  tone?: Tone;
  delay?: number;
  hint?: string;
  progress?: number; // 0-100 optional bar
}) {
  const c = TONE[tone];
  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      transition={{ duration: 0.45, delay }}
      className={`rounded-2xl border ${c.ring} ${c.bg} px-4 py-3.5`}
    >
      <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">{label}</p>
      <p className={`mt-1 text-[32px] font-black leading-none ${c.text}`}>
        {typeof value === "number" ? (
          <AnimatedCounter value={value} suffix={suffix} />
        ) : (
          <span>{value}</span>
        )}
      </p>
      {hint && <p className="mt-1 text-[11px] text-slate-400">{hint}</p>}
      {typeof progress === "number" && (
        <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/70">
          <motion.div
            className={`h-full rounded-full bg-gradient-to-r ${c.bar}`}
            initial={{ width: 0 }}
            whileInView={{ width: `${Math.max(0, Math.min(100, progress))}%` }}
            viewport={{ once: true }}
            transition={{ duration: 1.1, ease: "easeOut", delay: delay + 0.1 }}
          />
        </div>
      )}
    </motion.div>
  );
}
