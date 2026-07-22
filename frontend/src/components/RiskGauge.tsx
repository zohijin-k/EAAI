import { motion, useInView } from "framer-motion";
import { useRef } from "react";

const RISK_MAP: Record<string, {
  label: string; color: string; trackColor: string;
  textColor: string; bgColor: string; ri: string; pct: number;
}> = {
  low: {
    label: "Low", color: "#10B981", trackColor: "#D1FAE5",
    textColor: "text-emerald-600", bgColor: "bg-emerald-50",
    ri: "RI2", pct: 28,
  },
  medium: {
    label: "Medium", color: "#F59E0B", trackColor: "#FEF3C7",
    textColor: "text-amber-600", bgColor: "bg-amber-50",
    ri: "RI3", pct: 55,
  },
  high: {
    label: "High", color: "#EF4444", trackColor: "#FEE2E2",
    textColor: "text-red-600", bgColor: "bg-red-50",
    ri: "RI4", pct: 82,
  },
};

function getCfg(level: string) {
  const l = level.toLowerCase();
  if (l.includes("low")) return RISK_MAP.low;
  if (l.includes("high")) return RISK_MAP.high;
  return RISK_MAP.medium;
}

export function RiskGauge({ level }: { level: string }) {
  const cfg = getCfg(level);
  const ref = useRef<SVGPathElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const inView = useInView(containerRef as React.RefObject<HTMLDivElement>, { once: true });

  const R = 52;
  const CX = 72;
  const CY = 72;
  const fullLen = Math.PI * R;
  const filled = fullLen * (cfg.pct / 100);
  const offset = inView ? fullLen - filled : fullLen;

  return (
    <div ref={containerRef} className="flex flex-col items-center">
      <svg width="144" height="84" viewBox="0 0 144 84" aria-label={`Risk: ${cfg.label}`}>
        {/* Track arc */}
        <path
          d={`M ${CX - R} ${CY} A ${R} ${R} 0 0 1 ${CX + R} ${CY}`}
          fill="none" stroke={cfg.trackColor} strokeWidth="14" strokeLinecap="round"
        />
        {/* Progress arc */}
        <motion.path
          ref={ref}
          d={`M ${CX - R} ${CY} A ${R} ${R} 0 0 1 ${CX + R} ${CY}`}
          fill="none" stroke={cfg.color} strokeWidth="14" strokeLinecap="round"
          strokeDasharray={fullLen}
          initial={{ strokeDashoffset: fullLen }}
          animate={{ strokeDashoffset: offset }}
          transition={{ duration: 1.5, ease: "easeOut" }}
        />
        {/* RI label */}
        <text x={CX} y={CY - 6} textAnchor="middle" fontSize="20" fontWeight="900"
          fill={cfg.color} fontFamily="Inter, system-ui, sans-serif">
          {cfg.ri}
        </text>
        <text x={CX} y={CY + 11} textAnchor="middle" fontSize="8.5" fill="#94A3B8"
          fontFamily="Inter, system-ui, sans-serif" fontWeight="700" letterSpacing="0.1em">
          RISK INDEX
        </text>
      </svg>
      <span className={`mt-1 rounded-full px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] ${cfg.bgColor} ${cfg.textColor}`}>
        {cfg.label} Risk
      </span>
    </div>
  );
}
