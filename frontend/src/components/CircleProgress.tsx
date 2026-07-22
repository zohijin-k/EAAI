import { motion, useInView } from "framer-motion";
import { useRef } from "react";
import { AnimatedCounter } from "./AnimatedCounter";

export function CircleProgress({
  value,
  size = 120,
  strokeWidth = 10,
  color = "#3DDC97",
  trackColor = "rgba(255,255,255,0.10)",
  label = "Score",
  valueClassName = "text-white",
  labelClassName = "text-white/50",
  delay = 0,
}: {
  value: number;
  size?: number;
  strokeWidth?: number;
  color?: string;
  trackColor?: string;
  label?: string;
  valueClassName?: string;
  labelClassName?: string;
  delay?: number;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const inView = useInView(containerRef as React.RefObject<HTMLDivElement>, { once: true });

  const R = (size - strokeWidth * 2) / 2;
  const circumference = 2 * Math.PI * R;
  const dashoffset = circumference * (1 - value / 100);
  const fontSize = size >= 140 ? "text-3xl" : size >= 100 ? "text-2xl" : "text-lg";

  return (
    <div
      ref={containerRef}
      className="relative flex-shrink-0"
      style={{ width: size, height: size }}
    >
      <svg
        width={size}
        height={size}
        style={{ transform: "rotate(-90deg)", display: "block" }}
      >
        {/* Track */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={R}
          fill="none"
          stroke={trackColor}
          strokeWidth={strokeWidth}
        />
        {/* Progress arc */}
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={R}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={
            inView
              ? { strokeDashoffset: dashoffset }
              : { strokeDashoffset: circumference }
          }
          transition={{ duration: 1.4, ease: "easeOut", delay }}
        />
      </svg>

      {/* Center text */}
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <AnimatedCounter
          value={value}
          className={`${fontSize} font-black leading-none ${valueClassName}`}
          duration={1.3}
        />
        <span
          className={`text-[9px] font-bold uppercase tracking-[0.14em] mt-0.5 ${labelClassName}`}
        >
          {label}
        </span>
      </div>
    </div>
  );
}
