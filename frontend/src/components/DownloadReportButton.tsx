import { motion } from "framer-motion";

export function DownloadReportButton({
  variant = "light",
  onClick,
  loading = false,
}: {
  variant?: "light" | "dark";
  onClick?: () => void;
  loading?: boolean;
}) {
  const handle = () => {
    if (loading) return;
    if (onClick) return onClick();
    if (typeof window !== "undefined") window.print();
  };
  const dark = variant === "dark";
  return (
    <motion.button
      type="button"
      onClick={handle}
      disabled={loading}
      whileHover={loading ? {} : { y: -2, boxShadow: "0 14px 40px rgba(11,31,58,0.25)" }}
      whileTap={loading ? {} : { scale: 0.98 }}
      className={[
        "group inline-flex max-w-full flex-wrap items-center justify-center gap-2.5 rounded-full px-4 py-2.5 text-xs font-bold uppercase tracking-[0.12em] transition-colors disabled:cursor-wait disabled:opacity-80 sm:px-5 sm:tracking-[0.16em]",
        dark
          ? "border border-white/15 bg-white/10 text-white hover:bg-white/15"
          : "border border-slate-200 bg-white text-navy-950 shadow-card hover:border-accent-300",
      ].join(" ")}
    >
      {loading ? (
        <>
          <motion.span
            animate={{ rotate: 360 }}
            transition={{ repeat: Infinity, duration: 0.9, ease: "linear" }}
            className={`h-5 w-5 rounded-full border-2 ${dark ? "border-white/30 border-t-white" : "border-accent-300 border-t-accent-500"}`}
          />
          Generating...
        </>
      ) : (
        <>
          <span className="flex h-6 w-6 items-center justify-center rounded-md bg-accent-400 text-navy-950">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <path d="M12 3v12m0 0l-4-4m4 4l4-4M5 21h14" />
            </svg>
          </span>
          Download PDF
        </>
      )}
    </motion.button>
  );
}
