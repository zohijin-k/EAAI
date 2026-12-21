const paths = {
  download: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  arrow: "M4 12h16m-7-7 7 7-7 7",
  back: "M20 12H4m7 7-7-7 7-7",
  monitor: "M3 4h18v13H3zM12 17v4m-4 0h8",
  circle: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 11v5m0-9v.5",
  globe: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M2 12h20M12 2c-6 4-6 16 0 20 6-4 6-16 0-20",
  play: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M10 8l6 4-6 4z",
  reset: "M3 5v6h6M3 11a9 9 0 1 1 2 7",
  close: "M5 5l14 14M19 5 5 19",
  expand: "m6 9 6 6 6-6",
  data: "M4 6c0-5 16-5 16 0s-16 5-16 0v12c0 5 16 5 16 0V6m-16 6c0 5 16 5 16 0",
  chart: "M4 20v-7m6 7V8m6 12V4m5 16H2",
  check: "m4 12 5 5L20 6",
};
export function Icon({ name, size = 17 }: { name: keyof typeof paths; size?: number }) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      <path d={paths[name]} />
    </svg>
  );
}
