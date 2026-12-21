import { motion } from "framer-motion";
import { countrySource } from "../utils/sourceLabels";
import type { CountryScore, Provenance } from "../types/export";
import { CircleProgress } from "./CircleProgress";
import { ScoreProgressBar } from "./ScoreProgressBar";

const RANK_CFG = [
  {
    label: "#1 Gold",
    crown: "🥇",
    border: "border-amber-300",
    headerBg: "from-amber-50 to-white",
    shadow: "shadow-gold",
    badge: "bg-amber-50 text-amber-700 border-amber-200",
    scoreColor: "#F59E0B",
    bar: "gold" as const,
  },
  {
    label: "#2 Silver",
    crown: "🥈",
    border: "border-slate-300",
    headerBg: "from-slate-50 to-white",
    shadow: "shadow-silver",
    badge: "bg-slate-50 text-slate-600 border-slate-200",
    scoreColor: "#94A3B8",
    bar: "silver" as const,
  },
  {
    label: "#3 Bronze",
    crown: "🥉",
    border: "border-amber-700/30",
    headerBg: "from-orange-50 to-white",
    shadow: "shadow-bronze",
    badge: "bg-orange-50 text-orange-700 border-orange-200",
    scoreColor: "#B45309",
    bar: "bronze" as const,
  },
  {
    label: "내가 고른 국가 · 상위 3개 밖",
    crown: "📍",
    border: "border-slate-200",
    headerBg: "from-white to-white",
    shadow: "",
    badge: "bg-slate-50 text-slate-600 border-slate-200",
    scoreColor: "#64748B",
    bar: "silver" as const,
  },
];

export function TopCountryRanking({ countries, provenance }: { countries: CountryScore[]; provenance?: Provenance | null }) {
  // 서버가 점수순으로 정렬해 보낸다. 4번째는 상위 3개에 들지 못한 '내가 고른 국가'뿐이다.
  const top = countries.slice(0, RANK_CFG.length);

  return (
    <div className="space-y-4">
      {top.map((country, idx) => {
        const cfg = RANK_CFG[idx]!;
        return (
          <motion.article
            key={country.country}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.5, delay: idx * 0.12 }}
            className={`card-lift overflow-hidden rounded-[24px] border-2 bg-white ${cfg.border} ${cfg.shadow}`}
          >
            {/* Card header strip */}
            <div
              className={`flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 bg-gradient-to-r ${cfg.headerBg} px-4 py-3 sm:px-6`}
            >
              <div className="flex items-center gap-3">
                <span className="text-2xl">{cfg.crown}</span>
                <div>
                  <p
                    className="text-[10px] font-bold uppercase tracking-[0.22em]"
                    style={{ color: cfg.scoreColor }}
                  >
                    {cfg.label}
                  </p>
                  <p className="text-base font-extrabold text-navy-950">
                    {getFlag(country.country)} {country.country}
                  </p>
                  <p className="text-xs text-slate-600">{countrySource(provenance, country.country)}</p>
                </div>
              </div>
              <span className={`rounded-full border px-3 py-1 text-[10px] font-bold uppercase tracking-[0.14em] ${cfg.badge}`}>
                {country.priority}
              </span>
            </div>

            {/* Card body */}
            <div className="grid grid-cols-1 gap-5 p-4 sm:grid-cols-[auto_1fr] sm:gap-6 sm:p-6">
              {/* Circle gauge */}
              <div className="flex flex-col items-center gap-2">
                <CircleProgress
                  value={country.export_suitability_score}
                  size={110}
                  strokeWidth={9}
                  color={cfg.scoreColor}
                  trackColor="rgba(15,42,74,0.06)"
                  label="Score"
                  valueClassName="text-navy-950"
                  labelClassName="text-slate-400"
                  delay={idx * 0.15}
                />
                <div className="text-center">
                  <p className="text-[10px] font-semibold text-slate-400 uppercase tracking-[0.14em]">
                    Score Reason
                  </p>
                  <p className="text-[11px] text-slate-500 leading-4 max-w-[100px] mt-0.5">
                    {country.score_reason?.slice(0, 40) ?? "—"}
                    {(country.score_reason?.length ?? 0) > 40 ? "…" : ""}
                  </p>
                </div>
              </div>

              {/* Metrics */}
              <div className="space-y-2">
                <p className="text-xs text-slate-500 leading-6 mb-3">{country.summary}</p>
                <ScoreProgressBar label="시장 규모" value={country.market_size} color={cfg.bar} />
                <ScoreProgressBar label="성장성" value={country.growth_potential} color={cfg.bar} />
                <ScoreProgressBar label="수출 적합도" value={country.export_fit} color={cfg.bar} />
                <ScoreProgressBar
                  label="경쟁 강도"
                  value={country.competition_intensity}
                  invert
                  color="red"
                />

                {/* Keywords */}
                {country.market_keywords.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {country.market_keywords.map((kw) => (
                      <span
                        key={kw}
                        className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-[10px] font-medium text-slate-500"
                      >
                        {kw}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </motion.article>
        );
      })}
    </div>
  );
}

function getFlag(country: string) {
  const map: Record<string, string> = {
    "United States": "🇺🇸",
    Vietnam: "🇻🇳",
    "United Arab Emirates": "🇦🇪",
    Japan: "🇯🇵",
    Germany: "🇩🇪",
    China: "🇨🇳",
    Singapore: "🇸🇬",
    Australia: "🇦🇺",
    Canada: "🇨🇦",
    France: "🇫🇷",
  };
  return map[country] ?? "🌍";
}
