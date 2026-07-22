import { motion, useInView } from "framer-motion";
import { useRef } from "react";

const COLOR_MAP = {
  accent: { from: "#3DDC97", to: "#1da668" },
  gold: { from: "#F59E0B", to: "#D97706" },
  silver: { from: "#94A3B8", to: "#64748B" },
  bronze: { from: "#B45309", to: "#92400E" },
  red: { from: "#F87171", to: "#EF4444" },
  blue: { from: "#60A5FA", to: "#3B82F6" },
};

export function ScoreProgressBar({
  label,
  value,
  invert = false,
  color = "accent",
}: {
  label: string;
  value: number;
  invert?: boolean;
  color?: keyof typeof COLOR_MAP;
}) {
  const normalized = Math.max(0, Math.min(100, invert ? 100 - value : value));
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref as React.RefObject<HTMLDivElement>, { once: true, margin: "0px 0px -20px 0px" });
  const c = COLOR_MAP[color] ?? COLOR_MAP.accent;

  return (
    <div ref={ref} className="space-y-1.5">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">
          {label}
        </span>
        <span className="text-xs font-bold text-navy-950">{value}</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-slate-100">
        <motion.div
          className="h-full rounded-full"
          style={{ background: `linear-gradient(90deg, ${c.from}, ${c.to})` }}
          initial={{ width: 0 }}
          animate={inView ? { width: `${normalized}%` } : { width: 0 }}
          transition={{ duration: 1.2, ease: [0.25, 0.46, 0.45, 0.94] }}
        />
      </div>
    </div>
  );
}
