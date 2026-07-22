import { useEffect, useState } from "react";

const steps = [
  "Company Agent",
  "Market Agent",
  "K-SURE API",
  "Risk Analysis",
  "Strategy Generation",
  "Export Report"
];

export function WorkflowProgress() {
  const [activeIndex, setActiveIndex] = useState(0);

  useEffect(() => {
    const interval = window.setInterval(() => {
      setActiveIndex((current) => {
        if (current >= steps.length - 1) {
          return 0;
        }
        return current + 1;
      });
    }, 650);

    return () => window.clearInterval(interval);
  }, []);

  return (
    <div className="space-y-3">
      {steps.map((step, index) => {
        const completed = index < activeIndex;
        const active = index === activeIndex;

        return (
          <div
            key={step}
            className={[
              "flex items-center gap-4 rounded-2xl border px-4 py-4 transition",
              completed
                ? "border-emerald-200 bg-emerald-50"
                : active
                  ? "border-mint-200 bg-mint-50"
                  : "border-slate-200 bg-slate-50"
            ].join(" ")}
          >
            <div
              className={[
                "flex h-9 w-9 items-center justify-center rounded-full text-sm font-semibold",
                completed
                  ? "bg-emerald-500 text-white"
                  : active
                    ? "animate-pulse bg-navy-950 text-white"
                    : "bg-white text-slate-500"
              ].join(" ")}
            >
              {completed ? "✓" : index + 1}
            </div>
            <p className="text-sm font-medium text-slate-700">{step}</p>
          </div>
        );
      })}
    </div>
  );
}
