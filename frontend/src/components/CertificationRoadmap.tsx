import { motion } from "framer-motion";

const DIFFICULTY = [
  { label: "High", weeks: "4–6 weeks", cls: "bg-red-50 text-red-600 border-red-200" },
  { label: "Medium", weeks: "2–3 weeks", cls: "bg-amber-50 text-amber-600 border-amber-200" },
  { label: "Low", weeks: "1–2 weeks", cls: "bg-accent-50 text-accent-600 border-accent-200" },
];

function iconFor(cert: string): string {
  const c = cert.toLowerCase();
  if (c.includes("haccp") || c.includes("food") || c.includes("safety")) return "🧪";
  if (c.includes("label") || c.includes("nutrition")) return "🏷";
  if (c.includes("origin")) return "🌍";
  if (c.includes("fda") || c.includes("registration")) return "🏛";
  if (c.includes("invoice") || c.includes("packing")) return "📄";
  return "✅";
}

function difficultyFor(index: number, cert: string) {
  const c = cert.toLowerCase();
  if (c.includes("haccp") || c.includes("fda") || c.includes("registration")) return DIFFICULTY[0];
  if (c.includes("label") || c.includes("safety") || c.includes("inspection")) return DIFFICULTY[1];
  return DIFFICULTY[index % 2 === 0 ? 1 : 2];
}

export function CertificationRoadmap({ items }: { items: string[] }) {
  return (
    <div className="overflow-hidden rounded-[28px] border border-slate-200 bg-white shadow-card">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 bg-slate-50 px-4 py-4 sm:px-7">
        <div className="flex items-center gap-2">
          <span className="text-lg">📋</span>
          <p className="text-sm font-extrabold text-navy-950">Certification Roadmap</p>
        </div>
        <span className="rounded-full border border-accent-200 bg-accent-100 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] text-accent-700">
          {items.length} Action Items
        </span>
      </div>

      <div className="divide-y divide-slate-100">
        {items.map((cert, i) => {
          const diff = difficultyFor(i, cert)!;
          return (
            <motion.div
              key={cert}
              initial={{ opacity: 0, x: -12 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.4, delay: i * 0.06 }}
              className="flex flex-wrap items-center gap-3 px-4 py-4 transition-colors hover:bg-slate-50 sm:flex-nowrap sm:gap-4 sm:px-7"
            >
              <span className="flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-xl border border-slate-200 bg-white text-xl">
                {iconFor(cert)}
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-bold text-navy-950">{cert}</p>
                <div className="mt-1 flex flex-wrap items-center gap-2">
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[10px] font-semibold text-slate-500">
                    Status · Required
                  </span>
                  <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${diff.cls}`}>
                    Difficulty · {diff.label}
                  </span>
                </div>
              </div>
              <div className="ml-14 flex-shrink-0 text-left sm:ml-0 sm:text-right">
                <p className="text-[9px] font-bold uppercase tracking-[0.14em] text-slate-400">Expected Time</p>
                <p className="text-sm font-extrabold text-navy-950">{diff.weeks}</p>
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}
