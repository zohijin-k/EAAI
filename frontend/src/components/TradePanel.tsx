import { useState } from "react";
import { changeTone } from "./MarketEvidence";
import type { AnalyzeExportResponse, TradeEvidence } from "../types/export";

const labels: Record<string, string> = {
  "United Arab Emirates": "아랍에미리트",
  "United States": "미국",
  Japan: "일본",
  Vietnam: "베트남",
  Germany: "독일",
};
export function localName(country: string) {
  return Object.prototype.hasOwnProperty.call(labels, country) ? labels[country] : country;
}
const money = (n: number | null) => (n == null ? "—" : Math.round(n).toLocaleString("ko-KR"));
const signed = (n: number, places: number) => (n > 0 ? "+" : "") + n.toFixed(places);
const stages = ["내수", "초보", "유망", "성장", "선도"];
export function marketSources(t?: TradeEvidence) {
  return [
    t?.import_year ? t.import_year + "년 UN Comtrade 품목군 수입액" : "시장 규모 예시값",
    t?.growth_applied ? t.export_year + "년 관세청 한국 수출액 증감률" : "성장성 예시값",
  ];
}
export function TradePanel({
  report,
  print = false,
  view = "full",
}: {
  report: AnalyzeExportResponse;
  print?: boolean;
  view?: "full" | "table" | "sources" | "kotra";
}) {
  const [stage, choose] = useState("내수");
  const t = report.provenance?.trade;
  const rows = t?.rows;
  const ranking = report.provenance?.candidate_ranking ?? [];
  const order = (c: string) => ranking.findIndex((x) => x.country === c);
  const sources = t?.sources ?? {};
  const names: Record<string, string> = {
    imports: "UN Comtrade",
    exports: "관세청 " + t?.export_year,
    previous: "관세청 " + ((t?.export_year ?? 0) - 1),
    outlook: "KOTRA 수출유망추천정보",
    reports: "KOTRA 상품DB",
  };
  if (!rows || !t?.code || !t.export_year)
    return (
      <p className="rounded-2xl bg-slate-100 p-4 text-sm leading-6 text-slate-600">
        {t?.reason === "unknown_product"
          ? "품목 코드를 확인하지 못했습니다. HS 6자리 또는 HSK 10자리를 입력하면 무역 통계를 조회합니다."
          : "이 보고서에는 품목별 무역 통계가 없습니다."}{" "}
        시장 규모와 성장성, 경쟁 여건 및 인증 정보는 예시입니다.
      </p>
    );
  const missing = t.unmapped?.length ? "국가 코드 미확인 · " + t.unmapped.join(", ") + ". " : "";
  const sorted = rows.slice().sort((a, b) => order(a.country) - order(b.country));
  return (
    <section data-trade className={print ? "trade printed" : "trade"}>
      <div className="trade-heading">
        <h2>
          {view === "kotra" ? "KOTRA" : view === "sources" ? "통계 출처" : "무역 통계와 추천 점수"}
        </h2>
        <span>
          {t.explicit ? "직접 입력" : "자동 분류"} · {t.code.length === 10 ? "HSK" : "HS"} {t.code}
        </span>
      </div>
      {(view === "full" || view === "table") && (
        <>
          <p>시장 규모와 성장성은 각각 20%씩 반영합니다. {marketSources(t).join(" · ")}</p>
          {(!t.import_year || !t.growth_applied) && (
            <p className="trade-warning">
              {missing || (!t.import_year ? "후보국 모두의 수입액이 있는 연도가 없습니다. " : "")}
              {!missing && !t.growth_applied
                ? "후보국 전체의 2개 연도 수출 통계를 비교할 수 없습니다. "
                : ""}
              자료가 부족한 지표는 모든 후보국에 예시값을 썼습니다.
            </p>
          )}
          <div className="trade-unit">금액 단위 · 미국 달러</div>
          <table>
            <thead>
              <tr>
                <th>후보국</th>
                <th>{t.import_year} 수입액</th>
                <th>{t.export_year} 한국 수출액</th>
                <th>전년 대비</th>
                <th>점수 변화</th>
              </tr>
            </thead>
            <tbody>
              {sorted.map((row) => {
                const weights = report.provenance?.score_weights;
                const diff =
                  (weights?.market_size ?? 0.2) * (row.market_size - row.baseline.market_size) +
                  (weights?.growth_potential ?? 0.2) *
                    (row.growth_potential - row.baseline.growth_potential);
                return (
                  <tr
                    key={row.country}
                    className={row.country === report.recommended_country ? "first" : ""}
                  >
                    <th scope="row">{localName(row.country)}</th>
                    <td data-label="품목군 수입액">{money(row.imports)}</td>
                    <td data-label="한국 수출액">{money(row.exports)}</td>
                    <td data-label="전년 대비" data-change={changeTone(row.change, 2)}>
                      {row.change == null ? "—" : signed(row.change, 2) + "%"}
                    </td>
                    <td data-label="점수 변화" data-change={changeTone(diff, 1)}>
                      {signed(diff, 1)}점
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p>
            점수 변화는 예시값을 무역 통계로 대체했을 때의 반올림 전 차이입니다. 수입액은 HS{" "}
            {t.code.slice(0, 6)} 품목군 전체 기준이며 한국 수출액은 {t.code} 기준입니다. 경쟁 여건과 인증
            정보는 예시입니다.
          </p>
        </>
      )}
      {print ? (
        <p>UN Comtrade · 관세청 | {t.fingerprint}</p>
      ) : (
        <>
          {(view === "sources" || view === "full") && (
            <div className="source-notes">
              <h3>산식과 조회 시각</h3>
              <p>
                UN Comtrade에서 직전 4개 연도 중 모든 후보국이 보고한 가장 최근 연도를 사용합니다. 시장
                규모는 달러 수입액의 상용로그에 10을 곱하고 0~100점으로 제한합니다.
              </p>
              <p>
                관세청의 최근 두 해 월별 수출액을 합산합니다. 수출액 증감률은 한국의 수출 추세를 나타내며
                현지 수요 증가율과 다를 수 있습니다. 성장성은 70점에 수출 증감률의 수치만큼 더하고
                40~100점으로 제한합니다. 두 지표는 정수로 반올림합니다. 점수 변환은 EAAI의 자체
                기준입니다.
              </p>
              {Object.entries(sources).map(([id, src]) => (
                <p key={id}>
                  <strong>{names[id]}</strong> ·{" "}
                  {src.state === "ok"
                    ? src.cached
                      ? "캐시"
                      : "조회"
                    : src.state === "empty"
                      ? "자료 없음"
                      : src.state === "timeout"
                        ? "시간 초과"
                        : "조회 불가"}{" "}
                  {src.fetched_at && new Date(src.fetched_at).toLocaleString("ko-KR")}
                </p>
              ))}
            </div>
          )}
          {(view === "kotra" || view === "full") && (
            <div className="source-notes">
              <h3>KOTRA 품목군 참고 자료</h3>
              {sorted.some((row) => Object.keys(row.outlook).length) ? (
                <>
                  <p>
                    수출유망추천정보의 수출 규모별 원점수입니다. 기업의 수출 경험과 별도로 선택하며 추천
                    순위에는 반영하지 않습니다.
                  </p>
                  <label className="report-filter">
                    수출 규모{" "}
                    <select value={stage} onChange={(e) => choose(e.target.value)}>
                      {stages.map((k) => (
                        <option key={k}>{k}</option>
                      ))}
                    </select>
                  </label>
                  <div className="outlook">
                    {sorted.map((row) => (
                      <span key={row.country}>
                        {localName(row.country)} <strong>{row.outlook[stage] ?? "—"}</strong>
                      </span>
                    ))}
                  </div>
                </>
              ) : (
                <p>비교할 수 있는 수출유망추천정보가 없습니다.</p>
              )}
              {t.reports?.length ? (
                t.reports.map((article) => (
                  <a
                    className="block underline"
                    key={article.url}
                    href={article.url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {article.title} ↗
                  </a>
                ))
              ) : (
                <p>
                  {sources.reports?.state === "ok"
                    ? "상품DB 최근 10건에 같은 HS 품목군의 보고서가 없습니다."
                    : "상품DB 자료를 확인할 수 없습니다."}
                </p>
              )}
            </div>
          )}
        </>
      )}
    </section>
  );
}
