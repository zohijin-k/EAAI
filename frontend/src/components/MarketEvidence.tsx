import type { AnalyzeExportResponse, CountryScore } from "../types/export";
import imports from "../data/merchandise.json";

const usd: Record<string, number[]> = imports.usd;
const amount = new Intl.NumberFormat("ko-KR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const signed = (x: number, decimals = 2) => (x > 0 ? "+" : "") + x.toFixed(decimals);

export function MerchandiseImports({ countries, print = false }: {
  countries: CountryScore[]; print?: boolean;
}) {
  const [from, to] = imports.years;
  return (
    <div data-merchandise className={print ? "" : "mt-5 rounded-2xl border border-slate-200 bg-white p-4 sm:p-6"}
         style={print ? { marginTop: 18, fontSize: 12, color: "#334155" } : undefined}>
      <h3 className="font-bold text-navy-950">국가별 상품 수입액 <span className="font-normal text-slate-500">· 억 달러</span></h3>
      <table className="my-3 w-full table-fixed text-right text-xs tabular-nums sm:text-sm">
        <thead className="bg-slate-50 text-slate-600">
          <tr><th className="w-[31%] py-2 text-left">후보국</th><th>{from}년</th><th>{to}년</th><th>전년 대비</th></tr>
        </thead>
        <tbody>
          {countries.map(({ country }) => {
            const pair = Object.prototype.hasOwnProperty.call(usd, country) ? usd[country] : null;
            const growth = pair ? (pair[1] / pair[0] - 1) * 100 : null;
            return (
              <tr key={country} className="border-b border-slate-100">
                <th scope="row" className="break-words py-2 pr-1 text-left font-semibold">{country}</th>
                {pair && growth != null ? <>
                  <td>{amount.format(pair[0] / 1e8)}</td>
                  <td>{amount.format(pair[1] / 1e8)}</td>
                  <td className="font-bold" data-change={changeTone(growth, 1)}>{signed(growth, 1)}%</td>
                </> : <td colSpan={3}>자료 없음</td>}
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="text-xs leading-relaxed text-slate-600">
        상품 전체의 명목 수입액입니다. 환율과 가격 변동이 포함되므로 개별 제품의 수요 증가율로 해석할 수 없습니다. 추천 점수에는 반영하지 않습니다.
      </p>
      <p className="mt-1 break-words text-xs text-slate-500">
        <a href={imports.source} className="underline" target="_blank" rel="noopener noreferrer">
          World Bank WDI · {imports.indicator}
        </a> · WTO · CC BY 4.0 · 자료 갱신 {imports.updated} · 증감률은 원자료로 계산
      </p>
    </div>
  );
}

export function changeTone(value: number | null, decimals: number) {
  if (value == null) return undefined;
  const rounded = Number(value.toFixed(decimals));
  return rounded > 0 ? "up" : rounded < 0 ? "down" : undefined;
}

const terms = [
  ["market_size", "시장 규모"], ["growth_potential", "성장성"], ["export_fit", "수출 적합성"],
  ["competition_score", "경쟁 여건"], ["risk_score", "위험 점수"],
] as const;

// Subtract before rounding. Readiness is identical for every country in one request.
export function scoreGap(report: AnalyzeExportResponse) {
  const [first, second] = report.country_scores;
  const provenance = report.provenance;
  if (!second || first.country !== report.recommended_country || !provenance || !["2", "3"].includes(provenance.score_engine_version)) return null;
  const weights = provenance.score_weights;
  if (first.risk_score == null || second.risk_score == null || !weights) return null;
  const delta = first.export_suitability_score - second.export_suitability_score;
  const differences = terms.map(([key, label]) => {
    const value = (row: CountryScore) => key === "competition_score" ? 100 - row.competition_intensity : row[key]!;
    const points = (value(first) - value(second)) * Math.round(weights[key] * 100);
    return { label, points };
  });
  if (differences.some(d => !Number.isFinite(d.points))) return null;
  const raw = differences.reduce((sum, d) => sum + d.points, 0);
  const reason = first.export_fit !== second.export_fit ? "수출 적합성"
    : first.growth_potential !== second.growth_potential ? "성장성" : null;
  const title = first.country + " vs " + second.country;
  const result = delta ? delta + "점 차이" : "동점";
  const note = delta ? "국가별로 가중합을 반올림한 뒤 순위를 정합니다."
    : reason ? "최종 점수가 같아 " + reason + " 점수가 높은 국가를 먼저 표시했습니다."
    : "수출 적합성과 성장성도 같아 기존 후보 순서를 유지했습니다.";
  return { differences, raw, title, result, note };
}

export function ScoreComparison({ report, print = false }: { report: AnalyzeExportResponse; print?: boolean }) {
  const gap = scoreGap(report);
  if (!gap) return null;
  return (
    <div data-score-gap className={print ? "" : "mt-5 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6"}
         style={print ? { marginTop: 16, fontSize: 12, color: "#334155" } : undefined}>
      <h3 className="flex flex-wrap items-center justify-between gap-2 font-bold text-navy-950">
        <span className="break-words text-sm">{gap.title}</span>
        <span className="rounded-md bg-emerald-50 px-2 py-1 text-xs text-emerald-800">{gap.result}</span>
      </h3>
      <dl className="my-3 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
        {[...gap.differences, { label: "반올림 전 차이", points: gap.raw }].map(({ label, points }) => (
          <div key={label} className="rounded-lg bg-slate-50 px-2 py-2">
            <dt className="text-xs text-slate-600">{label}</dt>
            <dd data-change={changeTone(points / 100, 2)} className={points > 0 ? "font-bold text-emerald-700" : "font-bold text-navy-950"}>
              {signed(points / 100)}점
            </dd>
          </div>
        ))}
      </dl>
      <p className="text-xs leading-relaxed text-slate-600">
        1위에서 2위를 뺀 값에 가중치를 적용했습니다. 경쟁 강도는 낮을수록 유리하고 기업 준비도는 같습니다. {gap.note}
        {" "}수출 적합성과 경쟁 여건에는 예시 자료가 포함됩니다.
      </p>
    </div>
  );
}
