export function LivePublicDataBadge() {
  return (
    <div className="rounded-[28px] border border-white/18 bg-navy-950/76 p-5 shadow-xl backdrop-blur-md">
      <div className="flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-full bg-emerald-400 text-sm font-bold text-navy-950">
          ●
        </span>
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.24em] text-emerald-200">
            Live
          </p>
          <p className="mt-1 text-lg font-semibold text-white">
            K-SURE Risk Index API Connected
          </p>
        </div>
      </div>

      <div className="mt-5 flex flex-wrap gap-2">
        <Badge label="Public Data" active />
        <Badge label="KOTRA" />
        <Badge label="K-SURE" active />
        <Badge label="EXIM" />
      </div>
    </div>
  );
}

function Badge({ label, active = false }: { label: string; active?: boolean }) {
  return (
    <span
      className={[
        "rounded-full px-3 py-2 text-xs font-semibold uppercase tracking-[0.18em]",
        active
          ? "border border-emerald-200/45 bg-emerald-400/10 text-emerald-100"
          : "border border-white/18 bg-white/7 text-slate-100"
      ].join(" ")}
    >
      {label}
    </span>
  );
}
