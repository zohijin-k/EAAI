import { useEffect, useMemo, useRef, useState, type RefObject } from "react";
import type { AnalyzeExportRequest, AnalyzeExportResponse, CountryScore } from "../types/export";
import { PdfReportDocument } from "../pdf/PdfReportDocument";
import { buildPdfFilename, generateExecutivePdf } from "../pdf/generatePdf";
import { countrySource, ksureDataLabel } from "../utils/sourceLabels";
import { flagOf, labelOf } from "../utils/countries";
import { MerchandiseImports, ScoreComparison, scoreGap } from "./MarketEvidence";
import { FoodImports } from "./FoodImports";
import { Icon } from "./Icon";

interface Props {
  report: AnalyzeExportResponse;
  submittedForm: AnalyzeExportRequest;
  presentation?: boolean;
  onEdit: () => void;
  titleRef: RefObject<HTMLHeadingElement>;
}

const sections = ["분석 요약", "국가 비교", "진출 전략", "분석 근거"];
const strategyFields = {
  market_entry: "시장 진입",
  positioning: "제품 포지셔닝",
  channel_strategy: "유통 채널",
  pricing_strategy: "가격 전략",
};
const riskFields = {
  overall_risk: "종합 위험",
  exchange_risk: "환율",
  payment_risk: "결제",
  logistics_risk: "물류",
  regulatory_risk: "규제",
};
const sizes = { small: "소기업", medium: "중기업", large: "대기업" };
const experience = {
  none: "수출 경험 없음",
  beginner: "수출 초급",
  intermediate: "수출 중급",
  advanced: "수출 고급",
};

function recommendation(report: AnalyzeExportResponse) {
  const gap = scoreGap(report);
  if (!gap) return report.country_scores[0].score_reason;
  if (gap.result === "동점") return gap.note;
  const driver = gap.differences.reduce((best, item) => (item.points > best.points ? item : best));
  return (
    "2위 " +
    labelOf(report.country_scores[1].country) +
    "보다 " +
    driver.label +
    " 항목에서 " +
    (driver.points / 100).toFixed(2) +
    "점 앞섰습니다."
  );
}

const riskLabels: Record<string, string> = {
  low: "낮음",
  medium: "보통",
  high: "높음",
  "low-medium": "낮음~보통",
  "medium-high": "보통~높음",
  stable: "안정",
  mixed: "혼조",
};
function riskLabel(text: string) {
  return text.replace(/[a-z]+(?:-[a-z]+)?/gi, (word) => riskLabels[word.toLowerCase()] ?? word);
}

function Country({ row }: { row: CountryScore }) {
  return (
    <span className="country">
      <span aria-hidden="true">{flagOf(row.country)}</span>
      {labelOf(row.country)}
      {row.preferred && <small>목표</small>}
    </span>
  );
}

export function ReportDashboard({ report, submittedForm: form, presentation, onEdit, titleRef }: Props) {
  const [section, setSection] = useState(0);
  const nav = useRef<HTMLElement>(null);
  function jumpTo(index: number) {
    setSection(index);
    nav.current?.querySelectorAll("button")[index]?.focus({ preventScroll: true });
    if ((nav.current?.getBoundingClientRect().top ?? 0) < 0) nav.current?.scrollIntoView();
  }
  const [active, setActive] = useState(0);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [toast, setToast] = useState("");
  const reportDate = useMemo(() => new Date(), [report]);
  const countries = report.country_scores;
  const top = countries.find((r) => r.country === report.recommended_country) ?? countries[0];
  const selected = countries[active] ?? top;
  const risk = report.risk_summary.find((r) => r.country === selected?.country);
  const prov = report.provenance;
  const ksureSource = report.data_sources?.find((s) => s.name.startsWith("K-SURE"));
  const topSource = prov?.country_risk_sources?.find((r) => r.country === top?.country);
  const status = topSource?.risk_data_status ?? ksureSource?.data_status ?? "mock";
  const ready = prov?.company_readiness;
  const llm = !!prov?.ai_generated_fields?.length;
  const ai = llm ? "AI 생성 문장" : "템플릿 문장";
  const showCandidate = (i: number) => {
    setActive(i);
    jumpTo(1);
  };
  useEffect(() => {
    if (!toast) return;
    const id = setTimeout(() => setToast(""), 3200);
    return () => clearTimeout(id);
  }, [toast]);

  const download = async () => {
    const root = document.querySelector<HTMLElement>("[data-pdf-root]");
    if (!root || pdfLoading) return;
    setPdfLoading(true);
    try {
      await generateExecutivePdf(root, buildPdfFilename(report.recommended_country, reportDate));
      setToast("PDF를 저장했습니다.");
    } catch {
      setToast("PDF를 저장하지 못했습니다. 다시 시도해 주세요.");
    } finally {
      setPdfLoading(false);
    }
  };

  if (!top) return <button onClick={onEdit}>분석할 후보가 없습니다. 조건 수정하기</button>;
  const localized = (text: string) =>
    text.startsWith(top.country + " ") ? labelOf(top.country) + text.slice(top.country.length) : text;
  const summary = prov?.ai_generated_fields?.includes("executive_summary")
    ? report.executive_summary
    : localized(report.strategy.market_entry);
  return (
    <div className="report">
      <div className="intro between">
        <div>
          <h1 ref={titleRef} tabIndex={-1}>
            수출 분석 보고서
          </h1>
          <p>
            {form.product} · {form.industry} · {form.region} · {sizes[form.company_size]} ·{" "}
            {experience[form.export_experience]}
            {form.target_country && " · 목표 국가 " + form.target_country}
          </p>
        </div>
        <div className="actions no-print">
          <button className="secondary" onClick={onEdit} disabled={pdfLoading}>
            <Icon name="back" />
            조건 수정
          </button>
          <button className="primary" onClick={download} disabled={pdfLoading}>
            <Icon name="download" />
            {pdfLoading ? "PDF 생성 중" : "PDF 저장"}
          </button>
        </div>
      </div>
      <nav ref={nav} aria-label="보고서 항목" className="sections">
        {sections.map((name, i) => (
          <button key={name} aria-current={section === i ? "page" : undefined} onClick={() => setSection(i)}>
            {name}
          </button>
        ))}
      </nav>
      <section aria-label={sections[section]} className="report-body">
        {section === 0 && (
          <>
            <div className="summary-row">
              <div className="panel hero block-pad">
                <p className="eyeline between">
                  추천 시장<span>{ksureDataLabel(status)}</span>
                </p>
                <div className="best">
                  <h2>
                    <Country row={top} />
                  </h2>
                  <div>
                    <strong>{top.export_suitability_score}</strong> / 100
                  </div>
                </div>
                <p>{recommendation(report)} 예시 시장 지표의 가중치는 75%입니다.</p>
                <div className="hero-meta">
                  <div>
                    위험등급<b>{top.risk_index ?? "—"}</b>
                  </div>
                  <div>
                    기업 준비도<b>{ready == null ? "—" : ready + "점"}</b>
                  </div>
                  <div>
                    인증 예시<b>{report.required_certifications.length}건</b>
                  </div>
                </div>
              </div>
              <div className="panel block-pad rank">
                <div className="between">
                  <h2>후보국 순위</h2>
                  <button className="subtle" onClick={() => jumpTo(1)}>
                    상세 비교 <Icon name="arrow" />
                  </button>
                </div>
                {countries.map((row, i) => (
                  <button key={row.country} className="rank-row" onClick={() => showCandidate(i)}>
                    <span>{i < 3 ? i + 1 : "–"}</span>
                    <Country row={row} />
                    <span className="track">
                      <i style={{ width: row.export_suitability_score + "%" }} />
                    </span>
                    <b>{row.export_suitability_score}점</b>
                  </button>
                ))}
              </div>
            </div>
            <ScoreComparison report={report} />
            <div className="panel block-pad insight">
              <div className="between">
                <h2>진출 전략 요약</h2>
                <span className="source">{ai}</span>
              </div>
              <p>{summary}</p>
              <button className="subtle" onClick={() => jumpTo(2)}>
                실행 계획 보기 <Icon name="arrow" />
              </button>
            </div>
          </>
        )}
        {section === 1 && (
          <>
            <div className="panel block-pad">
              <h2>국가별 평가 항목</h2>
              <div className="country-buttons">
                {countries.map((r, i) => (
                  <button key={r.country} onClick={() => setActive(i)} aria-pressed={i === active}>
                    <Country row={r} />
                    <b>{r.export_suitability_score}점</b>
                  </button>
                ))}
              </div>
              <div className="metrics">
                {Object.entries({
                  "시장 규모": selected.market_size,
                  성장성: selected.growth_potential,
                  "수출 적합성": selected.export_fit,
                  "경쟁 강도": selected.competition_intensity,
                  "위험 점수": selected.risk_score,
                }).map(([k, v]) => (
                  <div key={k}>
                    {k}
                    <b>{v == null ? "—" : v + "점"}</b>
                  </div>
                ))}
              </div>
              <p className="reading">{selected.summary.split(" | ").join(" · ")}</p>
              <p className="reading">{selected.score_reason}</p>
              <p className="caption">경쟁 강도는 낮을수록 유리합니다. 시장 지표는 예시입니다.</p>
              <details open key={selected.country}>
                <summary>
                  {labelOf(selected.country)} 위험등급 {selected.risk_index} ·{" "}
                  {countrySource(prov, selected.country)}
                </summary>
                {risk && (
                  <>
                    <dl className="metrics">
                      {Object.entries(riskFields).map(([k, label]) => (
                        <div key={k}>
                          <dt>{label}</dt>
                          <dd>{riskLabel(risk[k as keyof typeof riskFields])}</dd>
                        </div>
                      ))}
                    </dl>
                    <p className="reading">{riskLabel(risk.summary)}</p>
                  </>
                )}
                <p className="caption">환율·결제·물류·규제 위험은 예시입니다.</p>
              </details>
            </div>
            <MerchandiseImports countries={countries} />
            <FoodImports countries={countries} form={form} />
          </>
        )}
        {section === 2 && (
          <>
            <div className="panel block-pad">
              <div className="between">
                <h2>{labelOf(top.country)} 진출 전략</h2>
                <span className="source">{ai}</span>
              </div>
              <dl className="text-list">
                {Object.entries(strategyFields).map(([key, label]) => (
                  <div key={key}>
                    <dt>{label}</dt>
                    <dd>{localized(report.strategy[key as keyof typeof strategyFields])}</dd>
                  </div>
                ))}
              </dl>
            </div>
            <div className="panel block-pad">
              <h2>인증·규제 확인 항목</h2>
              <p className="caption">시연용 예시입니다. 실제 요건은 수입국의 담당 기관에서 확인하세요.</p>
              <ul className="checks">
                {report.required_certifications.map((item, i) => (
                  <li key={i}>
                    <Icon name="check" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
            <div className="panel block-pad">
              <h2>수출 실행 계획</h2>
              <ol className="plan">
                {report.roadmap.map((step, i) => (
                  <li key={i}>
                    <span>{i + 1}</span>
                    <div>
                      <b>{step.action}</b>
                      <p>{localized(step.expected_output)}</p>
                    </div>
                  </li>
                ))}
              </ol>
            </div>
          </>
        )}
        {section === 3 && (
          <>
            <div className="panel block-pad">
              <h2>점수 산정 기준</h2>
              <p className="reading">
                예시 시장 지표가 가중치의 75%를 차지합니다. 최종 점수는 가중합을 정수로 반올림한 값입니다.
                동점이면 수출 적합성, 성장성 순으로 비교합니다.
              </p>
              <dl className="metrics weights">
                {Object.entries({
                  "시장 규모": "market_size",
                  성장성: "growth_potential",
                  "수출 적합성": "export_fit",
                  "100 − 경쟁 강도": "competition_score",
                  "위험 점수": "risk_score",
                  "기업 준비도": "company_readiness",
                }).map(([k, v]) => (
                  <div key={k}>
                    <dt>{k}</dt>
                    <dd>
                      {prov?.score_weights?.[v] == null ? "—" : Math.round(prov.score_weights[v] * 100) + "%"}
                    </dd>
                  </div>
                ))}
              </dl>
              <dl className="text-list">
                {countries.map((row) => (
                  <div key={row.country}>
                    <dt>
                      <Country row={row} />
                    </dt>
                    <dd>
                      {row.risk_index} · {countrySource(prov, row.country)}
                      {row.matched_industry && " · " + row.matched_industry}
                    </dd>
                  </div>
                ))}
              </dl>
            </div>
            <div className="panel block-pad">
              <h2>데이터 출처와 검토 기록</h2>
              <dl className="text-list">
                {report.data_sources?.map((s, i) => (
                  <div key={i}>
                    <dt>{s.name}</dt>
                    <dd>
                      {s.description} ·{" "}
                      {s.mode === "mock"
                        ? "예시"
                        : s.data_status === "cached"
                          ? "캐시"
                          : s.status === "connected"
                            ? "연동"
                            : "대체 자료"}
                      {s.last_updated && " · " + s.last_updated}
                    </dd>
                  </div>
                ))}
                <div>
                  <dt>비교 통계</dt>
                  <dd>세계은행 WDI · WTO 상품 수입액과 식품 수입 비중은 점수와 AI 입력에서 제외합니다.</dd>
                </div>
                <div>
                  <dt>전략 작성</dt>
                  <dd>
                    {ai}
                    {llm && report.ai_metadata?.model ? " · " + report.ai_metadata.model : ""}
                    {prov?.ai_fields_replaced_by_grounding?.length
                      ? " · 근거 검사 후 교체한 항목 " + prov.ai_fields_replaced_by_grounding.join(", ")
                      : ""}
                  </dd>
                </div>
                {report.review && (
                  <div>
                    <dt>검토 결과</dt>
                    <dd>
                      {report.review.review_summary} {report.review.issues.join(" · ")}
                    </dd>
                  </div>
                )}
              </dl>
              <details>
                <summary>분석 과정과 자료 버전</summary>
                <ol className="trace">
                  {report.agent_trace?.map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ol>
                {prov && (
                  <p className="caption">
                    산식 v{prov.score_engine_version} · 시장 예시 {prov.example_data_version} · 위험 매핑{" "}
                    {prov.risk_mapping_version}
                    <br />
                    입력 SHA-256 · {prov.input_sha256}
                    <br />
                    위험 자료 SHA-256 · {prov.ksure_dataset_sha256 ?? "사용 자료 없음"}
                  </p>
                )}
              </details>
            </div>
          </>
        )}
      </section>
      <div className="footnote">
        <Icon name="circle" size={16} />
        <p>
          {ksureDataLabel(status)} · 시장·인증 자료는 예시입니다.
          {!presentation &&
            status === "mock" &&
            " " +
              mockReasonText(topSource?.fallback_reason ?? ksureSource?.fallback_reason) +
              " 예시 위험등급을 적용했습니다."}
        </p>
      </div>
      <div aria-hidden="true" className="no-print pointer-events-none">
        <PdfReportDocument
          report={report}
          form={form}
          ksureStatus={status}
          ksureSource={ksureSource}
          generatedAt={reportDate}
        />
      </div>
      {toast && (
        <div role="status" className="toast">
          {toast}
        </div>
      )}
    </div>
  );
}
function mockReasonText(reason?: string | null): string {
  switch (reason) {
    case "invalid_risk_index":
      return "K-SURE 위험등급이 1~5 정수 형식으로 확인되지 않아";
    case "country_not_mapped":
    case "country_not_in_dataset":
      return "K-SURE 데이터셋에 이 국가가 없어";
    case "public_data_mode_mock":
      return "서버가 시연 모드로 실행 중이어서";
    case "no_api_key":
      return "K-SURE API 키가 설정되지 않아";
    case "upstream_cooldown":
    case "cold_fetch_failed":
      return "K-SURE API 응답이 불안정해";
    case "refresh_in_progress":
      return "K-SURE 데이터를 불러오는 중이어서";
    default:
      return "K-SURE 실데이터를 사용할 수 없어";
  }
}
