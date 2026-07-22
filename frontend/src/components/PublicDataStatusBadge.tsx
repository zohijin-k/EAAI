export function PublicDataStatusBadge({
  connected,
  label
}: {
  connected: boolean;
  label: string;
}) {
  return (
    <span
      className={[
        "inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-semibold uppercase tracking-[0.18em]",
        connected
          ? "border border-emerald-200 bg-emerald-50 text-emerald-700"
          : "border border-amber-200 bg-amber-50 text-amber-700"
      ].join(" ")}
    >
      <span
        className={[
          "h-2 w-2 rounded-full",
          connected ? "bg-emerald-500" : "bg-amber-500"
        ].join(" ")}
      />
      {label}
    </span>
  );
}
