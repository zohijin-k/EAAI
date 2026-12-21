const icons = {
  layers: "M3 7l9-4 9 4-9 4z M3 12l9 4 9-4M3 17l9 4 9-4",
  database: "M4 6a8 3 0 1 0 16 0 8 3 0 1 0-16 0v12c0 4 16 4 16 0V6M4 12c0 4 16 4 16 0",
  chevron: "M6 9l6 6 6-6",
  right: "M4 12h16m-7-7 7 7-7 7",
  reset: "M4 4v6h6 M4 10a8 8 0 1 1 1 7",
  close: "M6 6l12 12M6 18 18 6",
  guide: "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  arrow: "M5 19 19 5M6 5h13v13",
};
export function Icon({ name, size = 18 }: { name: keyof typeof icons; size?: number }) {
  return (
    <svg
      aria-hidden
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={icons[name]} />
    </svg>
  );
}
