import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const { report, form } = JSON.parse(readFileSync(new URL("./mixed.json", import.meta.url)));
const server = await createServer({ server: { middlewareMode: true, ws: false, hmr: false, watch: null } });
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
    assert(output.includes("Vietnam 8.80%"));
    assert(output.includes("United States 6.78%"));
    assert(output.includes("TM.VAL.FOOD.ZS.UN"));
  }
  const other = { industry: "machinery", product: "industrial part" };
  assert.equal(render(FoodImports, { form: other, countries: report.country_scores }), "");
  assert(render(FoodImports, { form, countries: [{ country: "Unknown" }] }).includes("자료 없음"));
  assert(pdf.includes("선택 국가"));
  assert(pdf.includes(report.provenance.input_sha256));
  assert(pdf.includes(report.provenance.ksure_dataset_sha256));
  console.log("PASS mixed sources, industry match, selected fourth country, fingerprints");
} finally {
  await server.close();
}
