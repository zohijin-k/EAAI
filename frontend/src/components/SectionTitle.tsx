import type { ReactNode } from "react";

export function SectionTitle({
  eyebrow,
  title,
  description,
  aside,
}: {
  eyebrow: string;
  title: string;
  description?: string;
  aside?: ReactNode;
}) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-4 sm:gap-6">
      <div className="min-w-0">
        <p className="text-[10px] font-bold uppercase tracking-[0.28em] text-accent-500 mb-1.5">
          {eyebrow}
        </p>
        <h2 className="text-2xl font-extrabold text-navy-950 leading-tight">{title}</h2>
        {description && (
          <p className="mt-1.5 text-sm leading-6 text-slate-500">{description}</p>
        )}
      </div>
      {aside && <div className="max-w-full flex-shrink-0">{aside}</div>}
    </div>
  );
}
