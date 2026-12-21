import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const { report, form } = JSON.parse(readFileSync(new URL("./mixed.json", import.meta.url)));
const server = await createServer({ optimizeDeps: { noDiscovery: true, include: [] }, server: { middlewareMode: true, ws: false, hmr: false, watch: null } });
try {
  const { PdfReportDocument } = await server.ssrLoadModule("/src/pdf/PdfReportDocument.tsx");
  const { TopCountryRanking } = await server.ssrLoadModule("/src/components/TopCountryRanking.tsx");
  const render = (component, props) => renderToStaticMarkup(createElement(component, props));
  const html = render(TopCountryRanking, { countries: report.country_scores, provenance: report.provenance });
  const pdf = render(PdfReportDocument, { report, form, ksureStatus: "cached", generatedAt: new Date(0) });
  for (const output of [html, pdf]) {
    for (const [name, label] of [
      ["Vietnam", "최근 캐시) · 업종명 일치"],
      ["Japan", "K-SURE 예시 데이터"],
      ["United States", "최근 캐시) · 업종 미일치 · 국가 대표값"],
    ]) {
      const rows = output.split(output === html ? "</article>" : "</tr>");
      assert(rows.some((row) => row.includes(name) && row.includes(label)), name);
    }
  }
  const { FoodImports } = await server.ssrLoadModule("/src/components/FoodImports.tsx");
  const context = render(FoodImports, { form, countries: report.country_scores });
  for (const output of [context, pdf]) {
    assert(output.includes("2023년 상품 수입액 중 식품 비중"));
    assert(output.includes(output === pdf ? "Vietnam 8.80%" : "베트남 8.80%"));
    assert(output.includes(output === pdf ? "United States 6.78%" : "미국 6.78%"));
    assert(output.includes("TM.VAL.FOOD.ZS.UN"));
  }
  const other = { industry: "machinery", product: "industrial part" };
  assert.equal(render(FoodImports, { form: other, countries: report.country_scores }), "");
  assert(render(FoodImports, { form, countries: [{ country: "Unknown" }] }).includes("자료 없음"));
  const { MerchandiseImports, ScoreComparison, scoreGap } =
    await server.ssrLoadModule("/src/components/MarketEvidence.tsx");
  const goods = render(MerchandiseImports, { countries: report.country_scores });
  const gap = render(ScoreComparison, { report });
  for (const output of [goods + gap, pdf]) {
    assert(output.includes("TM.VAL.MRCH.CD.WT"));
    assert(output.includes("4,537.8") && output.includes("+19.3%"));
    assert(output.includes("35,051.9") && output.includes("+4.4%"));
    assert(output.includes(output === pdf ? "Vietnam vs United Arab Emirates" : "베트남 vs 아랍에미리트") && output.includes("7점 차이"));
    assert(output.includes("+6.85점") && output.includes("-0.60점"));
  }
  const unknown = render(MerchandiseImports, { countries: [{ country: "Canada" }] });
  assert(unknown.includes("자료 없음") && !unknown.includes("NaN"));
  assert.equal(scoreGap({ ...report, provenance: null }), null);
  const [one, two] = report.country_scores;
  const tie = (extra) => scoreGap({ ...report, country_scores: [one, { ...one, country: two.country, ...extra }] });
  assert(tie({ export_fit: one.export_fit - 1 }).note.includes("수출 적합성 점수"));
  assert(tie({ growth_potential: one.growth_potential - 1 }).note.includes("성장성 점수"));
  assert(tie({}).note.includes("기존 후보 순서"));
  assert.equal(tie({ risk_score: null }), null);
  assert(pdf.includes("선택 국가"));
  assert(pdf.includes(report.provenance.input_sha256));
  assert(pdf.includes(report.provenance.ksure_dataset_sha256));
  const { ReportDashboard } = await server.ssrLoadModule("/src/components/ReportDashboard.tsx");
  const { default: App } = await server.ssrLoadModule("/src/App.tsx");
  const home = render(App, {});
  assert.equal(home.match(/<(input|select) /g).length, 6);
  assert(home.includes("수출 시장 분석하기") && home.includes("주요국 수입 동향"));
  const dashboard = render(ReportDashboard, { report: { ...report, required_certifications: [] }, submittedForm: form });
  const visible = dashboard.split('aria-hidden="true" class="no-print')[0];
  for (const label of ["국가 비교", "진출 전략", "분석 근거", "K-SURE 실데이터(최근 캐시)", "베트남 vs 아랍에미리트", "위험 점수 항목에서 4.00점", "PDF 저장"]) {
    assert(visible.includes(label), label);
  }
  assert(!visible.includes("data-pdf-root"));
  console.log("PASS mixed sources, industry match, selected fourth country, fingerprints");
} finally {
  await server.close();
}
