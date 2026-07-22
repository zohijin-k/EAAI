import type { CountryScore } from "../types/export";
import { ScoreProgressBar } from "./ScoreProgressBar";

interface CountryScoreCardProps {
  item: CountryScore;
  featured?: boolean;
  bestFit?: boolean;
}

export function CountryScoreCard({
  item,
  featured = false,
  bestFit = false
}: CountryScoreCardProps) {
  return (
    <article
      className={[
        "rounded-3xl border bg-white p-6 shadow-sm transition",
        featured ? "border-mint-300 shadow-panel" : "border-slate-200",
        bestFit ? "ring-2 ring-mint-200" : ""
      ].join(" ")}
    >
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.22em] text-slate-400">
            {featured ? "Recommended Market" : "Country"}
          </p>
          <h3 className="mt-2 text-2xl font-semibold text-navy-950">{item.country}</h3>
        </div>
        <div className="rounded-2xl bg-navy-950 px-4 py-3 text-right text-white">
          <p className="text-xs uppercase tracking-[0.2em] text-slate-300">Suitability</p>
          <p className="mt-1 text-3xl font-semibold">{item.export_suitability_score}</p>
        </div>
      </div>

      <div className="mt-5 flex flex-wrap gap-2">
        {bestFit ? (
          <span className="rounded-full bg-navy-950 px-3 py-1 text-xs font-semibold text-white">
            Best Fit
          </span>
        ) : null}
        <span className="rounded-full bg-mint-100 px-3 py-1 text-xs font-medium text-navy-900">
          Priority: {item.priority}
        </span>
        {item.market_keywords.map((keyword) => (
          <span
            key={keyword}
            className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs text-slate-600"
          >
            {keyword}
          </span>
        ))}
      </div>

      {featured ? (
        <div className="mt-6 rounded-[28px] border border-slate-200 bg-slate-50 p-6">
          <div className="flex items-end justify-between gap-4">
            <div>
              <p className="text-sm font-medium text-slate-500">Export Suitability Score</p>
              <p className="mt-2 text-6xl font-semibold tracking-tight text-navy-950">
                {item.export_suitability_score}
              </p>
            </div>
            <div className="flex h-28 w-28 items-center justify-center rounded-full border-8 border-mint-200 bg-white text-center">
              <div>
                <p className="text-xs uppercase tracking-[0.18em] text-slate-400">Score</p>
                <p className="mt-1 text-2xl font-semibold text-navy-950">{item.score}</p>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      <div className="mt-6 space-y-4 text-sm">
        <ScoreProgressBar label="Market Size" value={item.market_size} />
        <ScoreProgressBar label="Growth Potential" value={item.growth_potential} />
        <ScoreProgressBar label="Export Fit" value={item.export_fit} />
        <ScoreProgressBar label="Competition Intensity" value={item.competition_intensity} invert />
      </div>

      <p className="mt-5 text-sm leading-6 text-slate-600">{item.summary}</p>
      <p className="mt-4 rounded-2xl border border-mint-100 bg-mint-50 px-4 py-3 text-sm leading-6 text-slate-700">
        {item.score_reason}
      </p>
    </article>
  );
}
