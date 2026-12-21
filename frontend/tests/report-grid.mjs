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

  let evaluated = 0,
    rows = 0,
    ties = 0,
    changes = 0,
    saturated = 0;
  assert.equal(new Set(cases.map((r) => r.provenance.input_sha256)).size, cases.length);
  for (const report of cases) {
    const gap = scoreGap(report);
    assert(gap);
    const scores = report.country_scores;
    const [a, b] = scores;
    // v2와 v3의 공통 가중치 명세를 독립적으로 적용한다. 단위는 0.01점이며 0.5점 경계는 짝수 쪽으로 반올림한다.
    const version = report.provenance.score_engine_version;
    assert.equal(version, "3");
    const raw = (c) =>
      20 * c.market_size +
      20 * c.growth_potential +
      25 * c.export_fit +
      10 * (100 - c.competition_intensity) +
      20 * c.risk_score +
      5 * report.provenance.company_readiness;
    const even = (v) => (v % 100 === 50 ? Math.round(v / 200) * 2 : Math.round(v / 100));
    const ranking = report.provenance.candidate_ranking;
    assert([5, 6].includes(ranking.length));
    const countries = new Set(ranking.map((r) => r.country));
    assert.equal(countries.size, ranking.length);
    for (const country of ["United States", "Vietnam", "Japan", "Germany", "United Arab Emirates"])
      assert(countries.has(country));
    assert.deepEqual(new Set(report.provenance.country_risk_sources.map((r) => r.country)), countries);
    if (ranking.filter((row) => row.country !== "Canada").every((row) => row.export_fit === 100)) saturated++;
    for (const row of ranking) {
      const components = Object.values(row.fit_components);
      assert(row.export_fit >= 0 && row.export_fit <= 100);
      assert.equal(row.fit_components.target, row.preferred ? 10 : 0);
      assert.equal(
        components.reduce((sum, n) => sum + n, 0),
        row.export_fit,
      );
      assert.equal(even(raw(row)), row.export_suitability_score);
      evaluated++;
    }
    const sorted = [...ranking].sort(
      (x, y) =>
        even(raw(y)) - even(raw(x)) || y.export_fit - x.export_fit || y.growth_potential - x.growth_potential,
    );
    assert.deepEqual(ranking, sorted);
    const visible = sorted.filter((row, i) => i < 3 || row.preferred);
    assert.deepEqual(
      scores.map((row) => row.country),
      visible.map((row) => row.country),
    );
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
  assert.equal(evaluated, 2160);
  assert.equal(saturated, 0);
  console.log({ cases: cases.length, evaluated, rows, ties, lowerRawWins: changes, saturated });
} finally {
  await server.close();
}
