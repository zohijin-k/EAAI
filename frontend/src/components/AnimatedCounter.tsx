import { animate, useInView } from "framer-motion";
import { useEffect, useRef } from "react";

export function AnimatedCounter({
  value,
  className = "",
  suffix = "",
  duration = 1.3,
}: {
  value: number;
  className?: string;
  suffix?: string;
  duration?: number;
}) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref as React.RefObject<HTMLSpanElement>, {
    once: true,
    margin: "0px 0px -30px 0px",
  });

  useEffect(() => {
    if (!inView) return;
    const element = ref.current;
    if (!element) return;
    const controls = animate(0, value, {
      duration,
      ease: [0.25, 0.46, 0.45, 0.94],
      onUpdate(v) {
        element.textContent = Math.round(v).toString() + suffix;
      },
    });
    return () => controls.stop();
  }, [value, inView, suffix, duration]);

  return (
    <span ref={ref} className={className}>
      0{suffix}
    </span>
  );
}
