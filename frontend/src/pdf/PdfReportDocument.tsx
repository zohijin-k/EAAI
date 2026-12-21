import { useEffect, useRef, type ReactNode } from "react";
import { localName, TradePanel } from "../components/TradePanel";
import { MerchandiseImports, ScoreComparison, scoreGap } from "../components/MarketEvidence";
import { FoodImports } from "../components/FoodImports";
import { countrySource, ksureDataLabel } from "../utils/sourceLabels";
import type { AnalyzeExportRequest, AnalyzeExportResponse, DataSourceStatus } from "../types/export";
import "./report.css";

type ReportProps = {
  report: AnalyzeExportResponse;
  form: AnalyzeExportRequest;
  ksureStatus: string;
  ksureSource?: DataSourceStatus;
  generatedAt: Date;
};

const sizes = { small: "소기업", medium: "중기업", large: "대기업" };
const experience = { none: "없음", beginner: "초급", intermediate: "중급", advanced: "고급" };
const risk: Record<string, string> = { Low: "낮음", Medium: "보통", High: "높음", Critical: "매우 높음" };

export function PdfReportDocument({ report, form, ksureStatus, ksureSource, generatedAt }: ReportProps) {
  const root = useRef<HTMLDivElement>(null);
  // Browser printing keeps text selectable. Fit each sheet independently if extra rows wrap.
  useEffect(() => {
    const fit = () =>
      root.current?.querySelectorAll<HTMLElement>("[data-pdf-page]").forEach((el) => {
        el.style.setProperty("--print-scale", String(Math.min(0.997, 1119 / el.offsetHeight)));
      });
    window.addEventListener("beforeprint", fit);
    return () => window.removeEventListener("beforeprint", fit);
  }, []);
  const { country_scores: countries, provenance: prov, strategy } = report;
  const rec = countries.find((c) => c.country === report.recommended_country) ?? countries[0]!;
  const name = localName(rec.country);
  const trade = prov?.trade;
  const code = trade?.code || form.hs_code;
  const gap = scoreGap(report);
  const driver = gap?.differences.reduce((best, item) => (item.points > best.points ? item : best));
  const comparison =
    driver && driver.points > 0
      ? [
          name,
          "의 평가에서 ",
          localName(countries[1].country),
          "보다 가장 앞선 항목은 ",
          driver.label,
          "입니다. 가중치를 반영한 차이는 ",
          Number((driver.points / 100).toFixed(2)),
          "점입니다.",
        ].join("")
      : gap?.note;
  const date = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Seoul" }).format(generatedAt);
  const source = prov?.country_risk_sources?.find((r) => r.country === rec.country);
  const fetched = source?.fetched_at ?? ksureSource?.fetched_at;
  const timestamp =
    fetched && Number.isFinite(Date.parse(fetched))
      ? new Intl.DateTimeFormat("ko-KR", {
          dateStyle: "medium",
          timeStyle: "short",
          timeZone: "Asia/Seoul",
        }).format(new Date(fetched)) + " (한국 시간)"
      : "";
  const totalRisk = report.risk_summary.find((r) => r.country === rec.country)?.overall_risk;
  const status = source?.risk_data_status ?? ksureStatus;
  const w = prov?.score_weights;
  const metrics = [
    ["시장 규모", rec.market_size, w?.market_size],
    ["성장성", rec.growth_potential, w?.growth_potential],
    ["수출 적합성", rec.export_fit, w?.export_fit],
    ["경쟁 여건", 100 - rec.competition_intensity, w?.competition_score],
    ["위험 점수", rec.risk_score, w?.risk_score],
    ["기업 준비도", prov?.company_readiness, w?.company_readiness],
  ] as const;
  const page = (number: string, title: string, body: ReactNode) => (
    <div className="pdf-paper" data-pdf-page={number}>
      <div className="pdf-mast">
        <b>
          <i /> EAAI
        </b>
        <span>수출 시장 분석　/　{title}</span>
        <time>{date}</time>
      </div>
      {body}
      <div className="pdf-folio">
        <b>EAAI</b>
        <span>수출 시장 분석 보고서　·　{form.product}</span>
        <strong>{number}　/　03</strong>
      </div>
    </div>
  );
  const text = (value: string) =>
    value
      .split(rec.country)
      .join(name)
      .split("Arabic Labeling Review")
      .join("아랍어 표시사항 검토")
      .split("Import food safety inspection")
      .join("수입 식품 안전 검사")
      .split("Halal Review if applicable")
      .join("해당 시 할랄 요건 검토");
  return (
    <div ref={root} data-pdf-root>
      {page(
        "01",
        "분석 요약",
        <>
          <div className="pdf-lead">
            <div>
              <p>{form.product}　/　추천 시장</p>
              <h1>{name}</h1>
              <span>
                {form.region} · {form.industry} · {sizes[form.company_size]}　 |　 수출 경험{" "}
                {experience[form.export_experience]}
              </span>
            </div>
            <div className="pdf-total">
              <p>수출 적합도</p>
              <b>{rec.export_suitability_score}</b> / 100
            </div>
          </div>
          <div className="pdf-brief">
            <div>
              <small>목표 국가</small>
              <b>{localName(form.target_country) || "미지정"}</b>
            </div>
            <div>
              <small>품목 코드</small>
              <b>{code ? (code.length === 10 ? "HSK " : "HS ") + code : "미지정"}</b>
            </div>
            <div>
              <small>추천국 위험등급</small>
              <b>{rec.risk_index ?? "미확인"}</b>
            </div>
            <div>
              <small>1·2위 격차</small>
              <b>{gap?.result ?? "비교 불가"}</b>
            </div>
          </div>
          <h2>후보국 순위</h2>
          <table className="pdf-rank">
            <thead>
              <tr>
                <th>순위</th>
                <th>후보국</th>
                <th>적합도</th>
                <th>등급</th>
                <th>위험 자료와 업종 기준</th>
              </tr>
            </thead>
            <tbody>
              {countries.slice(0, 4).map((c, i) => (
                <tr key={c.country}>
                  <td>{i === 3 ? "선택 국가" : i + 1}</td>
                  <td>
                    <b>{localName(c.country)}</b>
                    {localName(c.country) !== c.country && <small>{c.country}</small>}
                  </td>
                  <td>
                    <b>{c.export_suitability_score}점</b>
                  </td>
                  <td>{c.risk_index ?? "—"}</td>
                  <td>{countrySource(prov, c.country)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h2>{name}의 점수 구성</h2>
          <div className="pdf-measures">
            {metrics.map(([key, value, weight]) => (
              <div key={key}>
                <p>
                  {key}
                  <small>{weight != null ? Math.round(weight * 100) + "%" : ""}</small>
                  <b>{value ?? "—"}</b>
                </p>
                <div>
                  <i style={{ width: (value ?? 0) + "%" }} />
                </div>
              </div>
            ))}
          </div>
          <p className="pdf-note">{comparison ?? "각 항목의 점수에 가중치를 곱한 뒤 합산합니다."}</p>
          <ScoreComparison report={report} print />
        </>,
      )}
      {page(
        "02",
        "무역 통계",
        <>
          <h1>{form.product} 무역 통계</h1>
          <TradePanel report={report} print />
          <h2>국가별 시장 배경</h2>
          <MerchandiseImports countries={countries} print />
          <FoodImports countries={countries} form={form} print />
          <div className="pdf-callout">
            <b>통계를 읽을 때</b>
            <p>
              수입액은 해당 국가가 전 세계에서 들여온 금액입니다. 한국 수출액의 증감률은 한국에서 해당 국가로
              보낸 금액의 변화로, 현지 수요 전체의 성장률과 차이가 있습니다.
            </p>
          </div>
        </>,
      )}
      {page(
        "03",
        "진출 전략",
        <>
          <h1>{name} 진출 계획</h1>
          <p className="pdf-intro">
            {form.product}　·　{prov?.ai_generated_fields?.length ? "AI 작성 문장 포함" : "기본 전략 문안"}
            　/　인증과 환율 정보는 예시입니다.
          </p>
          <div className="pdf-plan">
            {[
              ["시장 진입", strategy.market_entry],
              ["제품 제안", strategy.positioning],
              ["유통 채널", strategy.channel_strategy],
              ["가격 정책", strategy.pricing_strategy],
            ].map(([label, value]) => (
              <div key={label}>
                <b>{label}</b>
                <p>{text(value)}</p>
              </div>
            ))}
          </div>
          <h2>단계별 실행 계획</h2>
          <table className="pdf-steps">
            <thead>
              <tr>
                <th>단계</th>
                <th>할 일</th>
                <th>확인할 내용</th>
              </tr>
            </thead>
            <tbody>
              {report.roadmap.map((s, i) => (
                <tr key={i}>
                  <td>0{i + 1}</td>
                  <td>
                    <b>{s.action}</b>
                  </td>
                  <td>{text(s.expected_output)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h2>위험 자료와 분석 기준</h2>
          <p className="pdf-origin">
            {ksureDataLabel(status)}　·　
            {rec.matched_industry ?? ksureSource?.industry_matched ?? "업종 미확인"}　·　종합 위험{" "}
            {totalRisk ? (risk[totalRisk] ?? totalRisk) : "미확인"}
          </p>
          <p className="pdf-note">
            {ksureSource?.dataset_name ?? "한국무역보험공사 국가별 업종별 위험지수"}　{timestamp}
          </p>
          <div className="pdf-trace">
            <p>
              <b>산식 / 예시 / 매핑 버전</b>
              {[prov?.score_engine_version, prov?.example_data_version, prov?.risk_mapping_version]
                .map((id) => id ?? "미기록")
                .join(" / ")}
            </p>
            <p>
              <b>입력 SHA-256</b>
              {prov?.input_sha256 ?? "미기록"}
            </p>
            <p>
              <b>K-SURE SHA-256</b>
              {prov?.ksure_dataset_sha256 ?? "사용 자료 없음"}
            </p>
          </div>
          <p className="pdf-note">
            후보국을 비교하기 위한 참고 자료입니다. 계약 전에는 수입국의 최신 통관·표시 요건과 거래 상대방의
            결제 조건을 별도로 확인하세요.
          </p>
        </>,
      )}
    </div>
  );
}
