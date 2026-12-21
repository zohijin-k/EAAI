import { strict as assert } from "node:assert";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";
import { fileURLToPath } from "node:url";
const server = await createServer({
  root: fileURLToPath(new URL("..", import.meta.url)),
  optimizeDeps: { noDiscovery: true, include: [] },
  server: { middlewareMode: true, ws: false, hmr: false, watch: null },
});
try {
  const { TradePanel } = await server.ssrLoadModule("/src/components/TradePanel.tsx");
  const row = {
    country: "Japan",
    market_size: 80,
    growth_potential: 60,
    baseline: { market_size: 70, growth_potential: 65 },
    imports: 100000000,
    exports: 900,
    previous: 1000,
    change: -10,
    outlook: { 내수: 7 },
  };
  const trade = {
    code: "2005991000",
    export_year: 2025,
    import_year: 2023,
    growth_applied: true,
    rows: [row],
    sources: { reports: { state: "ok", cached: true } },
    fingerprint: "test-fingerprint",
  };
  function render(t, print = false) {
    return renderToStaticMarkup(
      createElement(TradePanel, {
        report: { recommended_country: "Japan", provenance: { trade: t } },
        print,
      }),
    );
  }
  for (const print of [true, false]) {
    const html = render(trade, print);
    for (const text of [
      "HSK 2005991000",
      "100,000,000",
      "+1.0점",
      "-10.00%",
      "2023년 UN Comtrade",
      "2025년 관세청",
    ]) {
      assert.ok(html.includes(text), text);
    }
    assert.equal(html.includes("test-fingerprint"), print);
    assert.equal(html.includes("수출유망추천정보"), !print);
    assert.ok(render({ reason: "unknown_product" }, print).includes("HS 6자리"));
    const partial = render({ ...trade, import_year: null, rows: [{ ...row, imports: null }] }, print);
    assert.ok(partial.includes("시장 규모 예시값"));
    assert.ok(!partial.includes("NaN"));
  }
  console.log("PASS trade panel and PDF source, delta, fallback");
} finally {
  await server.close();
}
