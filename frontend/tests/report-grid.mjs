import { createServer } from "vite";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
// 저장소 루트에서 python scripts/score_grid_snapshot.py --reports | node frontend/tests/report-grid.mjs
const cases = JSON.parse(readFileSync(0, "utf8"));
assert.equal(cases.length, 420);
const server = await createServer({
  root: fileURLToPath(new URL("..", import.meta.url)),
  optimizeDeps: { noDiscovery: true, include: [] },
  server: { middlewareMode: true, ws: false, hmr: false, watch: null },
});
try {
  const { scoreGap } = await server.ssrLoadModule("/src/components/MarketEvidence.tsx");

  let rows = 0,
    ties = 0,
    changes = 0;
  for (const report of cases) {
    const gap = scoreGap(report);
    assert(gap);
    const scores = report.country_scores;
    const [a, b] = scores;
    // v2 명세를 독립적으로 적용한다. 단위는 0.01점이며 0.5점 경계는 짝수 쪽으로 반올림한다.
    assert.equal(report.provenance.score_engine_version, "2");
    const raw = (c) =>
      20 * c.market_size +
      20 * c.growth_potential +
      25 * c.export_fit +
      10 * (100 - c.competition_intensity) +
      20 * c.risk_score +
      5 * report.provenance.company_readiness;
    const even = (v) => (v % 100 === 50 ? Math.round(v / 200) * 2 : Math.round(v / 100));
    for (const row of scores) {
      assert.equal(even(raw(row)), row.export_suitability_score);
      rows++;
    }
    assert.equal(report.recommended_country, a.country);
    assert.equal(gap.raw, raw(a) - raw(b));
    const delta = a.export_suitability_score - b.export_suitability_score;
    assert.equal(gap.result, delta ? delta + "점 차이" : "동점");
    assert(delta >= 0);
    if (!delta) {
      ties++;
      assert(
        a.export_fit > b.export_fit ||
          (a.export_fit === b.export_fit && a.growth_potential >= b.growth_potential),
      );
      if (raw(a) < raw(b)) changes++;
      if (a.export_fit !== b.export_fit) assert(gap.note.includes("수출 적합성"));
      else if (a.growth_potential !== b.growth_potential) assert(gap.note.includes("성장성"));
      else assert(gap.note.includes("기존 후보 순서"));
    }
  }
  console.log({ cases: cases.length, rows, ties, lowerRawWins: changes });
} finally {
  await server.close();
}
