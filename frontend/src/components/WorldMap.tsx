export function WorldMap() {
  return (
    <div className="relative h-[320px] overflow-hidden rounded-[28px] border border-white/12 bg-navy-950/48 p-4 shadow-xl backdrop-blur">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(82,217,189,0.22),transparent_55%)]" />
      <svg
        viewBox="0 0 520 260"
        className="absolute inset-0 h-full w-full opacity-25"
        aria-hidden="true"
      >
        <path
          d="M58 119c22-28 50-45 77-44 24 1 36 13 51 14 23 2 35-13 56-13 30 0 56 13 92 47 19 18 32 25 54 27 24 3 48 18 61 39-13 14-39 24-70 22-30-2-50-14-76-15-31-2-52 8-84 10-32 1-60-11-98-11-23 0-42 7-64 6-18-1-33-9-46-22 8-18 23-38 47-60z"
          fill="currentColor"
        />
        <path
          d="M120 72c10-14 29-27 49-30 18-3 38 2 45 14-11 12-29 20-48 22-21 3-38 1-46-6z"
          fill="currentColor"
        />
        <path
          d="M332 89c17-13 37-20 55-19 20 1 36 10 40 22-11 11-29 17-51 16-18-1-34-7-44-19z"
          fill="currentColor"
        />
      </svg>

      <div className="relative h-full">
        <MapTag className="left-[56%] top-[28%]" emoji="🇺🇸" label="United States" />
        <MapTag className="left-[71%] top-[52%]" emoji="🇦🇪" label="UAE" />
        <MapTag className="left-[78%] top-[39%]" emoji="🇻🇳" label="Vietnam" />
      </div>
    </div>
  );
}

function MapTag({
  className,
  emoji,
  label
}: {
  className: string;
  emoji: string;
  label: string;
}) {
  return (
    <div className={`absolute ${className}`}>
      <div className="rounded-full border border-white/20 bg-navy-950/80 px-3 py-2 text-xs font-semibold text-white shadow-lg backdrop-blur">
        <span className="mr-2">{emoji}</span>
        {label}
      </div>
    </div>
  );
}
