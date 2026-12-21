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
  assert(pdf.includes("선택 국가"));
  assert(pdf.includes(report.provenance.input_sha256));
  assert(pdf.includes(report.provenance.ksure_dataset_sha256));
  console.log("PASS mixed sources, industry match, selected fourth country, fingerprints");
} finally {
  await server.close();
}
