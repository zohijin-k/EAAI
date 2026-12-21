import { useMemo, useRef, useState, type ReactNode } from "react";
import type { AnalyzeExportRequest, AnalyzeExportResponse } from "../types/export";
import { PdfReportDocument } from "../pdf/PdfReportDocument";
import { buildPdfFilename, generateExecutivePdf } from "../pdf/generatePdf";
import { aiTextLabel, countrySource, ksureDataLabel } from "../utils/sourceLabels";
import { localName, marketSources, TradePanel } from "./TradePanel";
import { MerchandiseImports, ScoreComparison } from "./MarketEvidence";
import { FoodImports } from "./FoodImports";
import type { Section } from "./Header";
import { Pages } from "./Pages";
import { Icon } from "./Icon";

interface Props {
  report: AnalyzeExportResponse;
  submittedForm: AnalyzeExportRequest;
  presentation: boolean;
  section: Section;
}
const strategyLabels = {
  market_entry: "시장 진입",
  positioning: "포지셔닝",
  channel_strategy: "유통 채널",
  pricing_strategy: "가격 정책",
};
// These bands follow the existing score stars, grouping the top two ratings.
// They are for display only and do not affect country rankings.
function scoreTone(value: number | null | undefined) {
  if (value == null || !Number.isFinite(value)) return "check";
  if (value >= 75) return "good";
  if (value >= 60) return "normal";
  if (value >= 45) return "check";
  return "poor";
}
const scoreLabels = { good: "양호", normal: "보통", check: "확인 필요", poor: "미흡" };

const levels = {
  Low: ["낮음", "good"],
  "Low-Medium": ["다소 낮음", "good"],
  Medium: ["보통", "normal"],
  "Medium-High": ["다소 높음", "check"],
  High: ["높음", "poor"],
} as const;
const trends = new Map([
  ["stable", "안정"],
  ["mixed", "혼조"],
  ["unknown", "추세 미상"],
]);
function riskLevel(value: string) {
  const match = /^([A-Za-z-]+)(?: \((.+)\))?$/.exec(value);
  if (!match || !Object.prototype.hasOwnProperty.call(levels, match[1])) {
    return { label: value || "확인 필요", tone: "check" };
  }
  const [name, tone] = levels[match[1] as keyof typeof levels];
  const trend = match[2];
  return { label: trend ? name + " · " + (trends.get(trend) ?? trend) : name, tone };
}

function ScoreDial({ score }: { score: number }) {
  return (
    <div className="score-total">
      <svg aria-hidden="true" viewBox="0 0 112 112" fill="none" strokeWidth="6">
        <circle cx="56" cy="56" r="50" stroke="currentColor" opacity=".16" />
        <circle
          cx="56"
          cy="56"
          r="50"
          pathLength="100"
          transform="rotate(-90 56 56)"
          stroke="var(--light)"
          strokeLinecap="round"
          strokeDasharray={score + " 100"}
        />
      </svg>
      <b>{score}</b>
      <small>/ 100점</small>
    </div>
  );
}

export function ReportDashboard({ report, submittedForm: form, presentation, section }: Props) {
  const [tabs, select] = useState<Partial<Record<Section, string>>>({});
  const [chosen, choose] = useState("");
  const [saving, save] = useState(false);
  const [notice, notify] = useState("");
  const root = useRef<HTMLDivElement>(null);
  const generated = useMemo(() => new Date(report.provenance?.generated_at ?? Date.now()), [report]);
  const countries = report.country_scores;
  const first = countries.find((c) => c.country === report.recommended_country) ?? countries[0];
  const active = countries.find((c) => c.country === chosen) ?? first;
  const risk = report.risk_summary.find((r) => r.country === active?.country);
  const prov = report.provenance;
  const ks = report.data_sources?.find((s) => s.name.startsWith("K-SURE"));
  const status = ks?.data_status ?? (first?.data_source === "K-SURE" ? "live" : "mock");
  if (!first)
    return <p role="alert">추천할 수 있는 후보국이 없습니다. 분석 조건을 다시 확인해 주세요.</p>;
  async function download() {
    if (!root.current || saving) return;
    save(true);
    notify("");
    try {
      await generateExecutivePdf(root.current, buildPdfFilename(report.recommended_country, generated));
      notify("PDF 저장 완료");
    } catch {
      notify("PDF를 저장하지 못했습니다. 다시 시도해 주세요.");
    } finally {
      save(false);
      window.setTimeout(() => notify(""), 3500);
    }
  }
  function riskBadge(country: string) {
    const summary = report.risk_summary.find((row) => row.country === country);
    return summary ? riskLevel(summary.overall_risk).tone : "check";
  }
  const source = countrySource(prov, active.country);
  const metrics = [
    ["시장 규모", active.market_size],
    ["성장성", active.growth_potential],
    ["수출 적합성", active.export_fit],
    ["경쟁 여건", 100 - active.competition_intensity],
    ["위험 점수", active.risk_score],
    ["기업 준비도", prov?.company_readiness],
  ] as const;
  const rank = prov?.candidate_ranking?.findIndex((c) => c.country === active.country) ?? -1;
  const pickCountry = (
    <div className="country-pick">
      <label className="report-filter">
        후보국
        <select value={active.country} onChange={(event) => choose(event.target.value)}>
          {countries.map((c) => (
            <option key={c.country} value={c.country}>
              {localName(c.country)}
              {c.preferred ? " · 목표국" : ""}
            </option>
          ))}
        </select>
      </label>
      <strong data-tone={scoreTone(active.export_suitability_score)}>
        {rank >= 0 ? rank + 1 + "위 · " : ""}
        {active.export_suitability_score}점
      </strong>
    </div>
  );
  const basis = (
    <p className="fineprint">
      {marketSources(prov?.trade).join(" · ")} · 경쟁 여건과 인증 정보는 예시입니다.
    </p>
  );
  const views: Record<Section, Record<string, ReactNode>> = {
    "분석 조건": {},
    "분석 요약": {
      "추천 결과": (
        <>
          <div className="snapshot">
            <section className="winner" data-tone={scoreTone(first.export_suitability_score)}>
              <div className="winner-head">
                <div>
                  <span>추천 시장 1위</span>
                  <h2>{localName(first.country)}</h2>
                </div>
                <ScoreDial score={first.export_suitability_score} />
              </div>
              <p>{first.score_reason}</p>
              <small>
                {ksureDataLabel(status)} · {prov?.ai_generated_fields?.length ? "AI 작성" : "기본 문안"}
              </small>
            </section>
            <section className="ranking">
              <h2>국가별 수출 적합도</h2>
              {countries.map((country, i) => {
                const ix =
                  prov?.candidate_ranking?.findIndex((c) => c.country === country.country) ?? -1;
                return (
                  <div
                    className="rank-line"
                    key={country.country}
                    data-tone={scoreTone(country.export_suitability_score)}
                  >
                    <span>{ix >= 0 ? ix + 1 : i + 1}</span>
                    <strong>
                      {localName(country.country)}
                      {country.preferred && <small>목표국</small>}
                    </strong>
                    <b>{country.export_suitability_score}점</b>
                    <div>
                      <i style={{ width: country.export_suitability_score + "%" }} />
                    </div>
                  </div>
                );
              })}
            </section>
          </div>
          {basis}
          <article className="brief">
            <h3>분석 요약</h3>
            <p>{report.executive_summary}</p>
          </article>
        </>
      ),
      "점수 차이": (
        <>
          <ScoreComparison report={report} />
          {countries.length < 2 && <p>비교할 후보국이 부족합니다.</p>}
          {basis}
        </>
      ),
      "기업 정보": (
        <>
          <h2>분석에 사용한 조건</h2>
          <dl className="facts">
            {[
              ["수출 품목", form.product],
              ["HS 코드", prov?.trade?.code ?? form.hs_code ?? "미지정"],
              ["업종", form.industry],
              ["소재 지역", form.region],
              ["기업 규모", { small: "소기업", medium: "중기업", large: "대기업" }[form.company_size]],
              [
                "수출 경험",
                { none: "없음", beginner: "초급", intermediate: "중급", advanced: "고급" }[
                  form.export_experience
                ],
              ],
              ["목표 국가", form.target_country || "미지정"],
              ["분석 시각", generated.toLocaleString("ko-KR")],
            ].map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
          <p className="fineprint">분석 조건에서 입력값을 수정한 뒤 다시 분석하면 결과가 갱신됩니다.</p>
        </>
      ),
      ...(!presentation
        ? {
            "분석 과정": (
              <>
                <h2>분석 과정</h2>
                <p className="fineprint">{aiTextLabel(prov)}</p>
                {report.agent_trace.map((line, i) => (
                  <article className="step" key={i}>
                    <b>{String(i + 1).padStart(2, "0")}</b>
                    <p>{line}</p>
                  </article>
                ))}
                {report.review && (
                  <article className="brief">
                    <h3>검토 결과 · {report.review.verdict}</h3>
                    <p>{report.review.review_summary}</p>
                    {report.review.issues.map((issue, i) => (
                      <p key={i}>{issue}</p>
                    ))}
                  </article>
                )}
              </>
            ),
          }
        : {}),
    },
    "국가 비교": {
      적합도: (
        <>
          {pickCountry}
          <div className="bars">
            {metrics.map(([label, value]) => {
              const tone = scoreTone(value);
              return (
                <div key={label} data-tone={tone}>
                  <strong>{label}</strong>
                  <span className="score-label">{scoreLabels[tone]}</span>
                  <b>{value ?? "—"}</b>
                  <div>
                    <i style={{ width: (value ?? 0) + "%" }} />
                  </div>
                </div>
              );
            })}
          </div>
          <article className="brief">
            <h3>
              {localName(active.country)} · {source}
            </h3>
            <p>{active.score_reason}</p>
            <p>{active.summary}</p>
            <p className="market-tags">
              {active.market_keywords.map((word, i) => (
                <span key={i}>{word}</span>
              ))}
            </p>
          </article>
          {basis}
        </>
      ),
      "무역 통계": <TradePanel report={report} view="table" />,
      KOTRA: <TradePanel report={report} view="kotra" />,
      세계은행: (
        <>
          <MerchandiseImports countries={countries} />
          <FoodImports form={form} countries={countries} />
        </>
      ),
      산식: <TradePanel report={report} view="sources" />,
    },
    "위험·인증": {
      "국가별 위험": (
        <>
          {pickCountry}
          <h2>
            {localName(active.country)} · 위험등급{" "}
            <span
              className="risk-index"
              data-tone={active.risk_index ? riskBadge(active.country) : "check"}
            >
              {active.risk_index ?? "—"}
            </span>
          </h2>
          <p className="fineprint">
            {source} · 위험 점수 {active.risk_score ?? "—"}점{" "}
            {active.matched_industry && " · " + active.matched_industry}
          </p>
          {risk && (
            <>
              <dl className="facts risk-facts">
                {[
                  ["종합 위험", risk.overall_risk],
                  ["환율", risk.exchange_risk],
                  ["결제", risk.payment_risk],
                  ["물류", risk.logistics_risk],
                  ["규제", risk.regulatory_risk],
                ].map(([title, value]) => {
                  const { label, tone } = riskLevel(value);
                  return (
                    <div key={title} data-tone={tone}>
                      <dt>{title}</dt>
                      <dd>{label}</dd>
                    </div>
                  );
                })}
              </dl>
              <article className="brief">
                <h3>위험 요약</h3>
                <p>{risk.summary}</p>
              </article>
            </>
          )}
          <p className="fineprint">
            환율·결제·물류·규제 항목은 예시입니다. 위험등급은 RI1이 가장 낮고 RI5가 가장 높습니다.
          </p>
        </>
      ),
      "인증 요건": (
        <>
          <h2>{localName(first.country)} 수출 준비</h2>
          <p className="fineprint">
            추천국 기준 예시입니다. 실제 수출 전 현지 기관의 최신 인증 요건을 확인하세요.
          </p>
          {report.required_certifications.length ? (
            report.required_certifications.map((cert, i) => (
              <article className="step" key={i}>
                <b>{String(i + 1).padStart(2, "0")}</b>
                <p>{cert}</p>
              </article>
            ))
          ) : (
            <p>등록된 인증 정보가 없습니다.</p>
          )}
        </>
      ),
      "자료 출처": (
        <>
          <h2>위험지수와 인증 자료</h2>
          {countries.map((c) => (
            <article className="step" key={c.country}>
              <b data-tone={c.risk_index ? riskBadge(c.country) : "check"}>{c.risk_index ?? "—"}</b>
              <div>
                <h3>{localName(c.country)}</h3>
                <p>
                  {countrySource(prov, c.country)}
                  {c.matched_industry ? " · " + c.matched_industry : ""}
                </p>
              </div>
            </article>
          ))}
          {report.data_sources?.map((s) => (
            <article className="brief" key={s.name}>
              <h3>{s.name === "KOTRA" ? "KOTRA 인증·규제" : s.name}</h3>
              <p>
                {s.description} {s.fetched_at && new Date(s.fetched_at).toLocaleString("ko-KR")}
              </p>
            </article>
          ))}
        </>
      ),
    },
    "진출 전략": {
      "시장 진입": (
        <>
          <h2>{localName(first.country)} 진출 전략</h2>
          {(Object.keys(strategyLabels) as (keyof typeof strategyLabels)[]).map((k, i) => (
            <article key={k} className="step">
              <b>0{i + 1}</b>
              <div>
                <h3>{strategyLabels[k]}</h3>
                <p>{report.strategy[k]}</p>
              </div>
            </article>
          ))}
        </>
      ),
      "실행 계획": (
        <>
          <h2>{localName(first.country)} 실행 계획</h2>
          {report.roadmap.map((r, i) => (
            <article key={i} className="step">
              <b>0{i + 1}</b>
              <div>
                <h3>{r.phase}</h3>
                <p>{r.action}</p>
                <p className="output">{r.expected_output}</p>
              </div>
            </article>
          ))}
        </>
      ),
    },
  };
  const options = views[section];
  const selected = tabs[section];
  const tab = selected && selected in options ? selected : Object.keys(options)[0];
  return (
    <>
      {section !== "분석 조건" && (
        <main className={"desk" + (presentation ? " presenting" : "")}>
          <div className="desk-top">
            <h1>
              <span title={form.product}>{form.product}</span> <strong>{section}</strong>
            </h1>
            <button className="save-pdf" type="button" disabled={saving} onClick={download}>
              <svg
                width="16"
                height="16"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                viewBox="0 0 24 24"
                aria-hidden
              >
                <path d="M12 3v12m0 0l-5-5m5 5 5-5M4 16v5h16v-5" />
              </svg>
              {saving ? "저장 중…" : "PDF 저장"}
            </button>
          </div>
          <div className="board">
            <div className="subnav" role="group" aria-label={section + " 상세 메뉴"}>
              {Object.keys(options).map((name) => (
                <button
                  key={name}
                  type="button"
                  aria-pressed={tab === name}
                  onClick={() => select({ ...tabs, [section]: name })}
                >
                  {name}
                </button>
              ))}
            </div>
            <Pages key={section + tab}>{options[tab]}</Pages>
          </div>
        </main>
      )}
      <div ref={root} aria-hidden className="pdf-host pointer-events-none">
        <PdfReportDocument
          report={report}
          form={form}
          ksureStatus={status}
          ksureSource={ks}
          generatedAt={generated}
        />
      </div>
      {notice && (
        <div role="status" className="saved">
          {notice}
          <button aria-label="닫기" onClick={() => notify("")}>
            <Icon name="close" size={15} />
          </button>
        </div>
      )}
    </>
  );
}
