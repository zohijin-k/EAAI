"""Network-free contracts for actual provider shapes and market scoring."""
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from pydantic import ValidationError

from main import _run_pipeline
from schemas import AnalyzeExportRequest
from services import trade

BASE = dict(region="전북", product="김치", industry="식품", company_size="small",
            export_experience="none", target_country="미국")


def candidates():
    return [dict(country=name, market_size=72, growth_potential=65)
            for name in ("United States", "Japan")]


@pytest.mark.parametrize("code", ["", "1234", "１２３４５６", "20059900", "200599&x=y"])
def test_hs_validation(code):
    with pytest.raises(ValidationError):
        AnalyzeExportRequest(**BASE, hs_code=code)


def test_no_lookup_for_mock_or_uncertain_products(monkeypatch):
    monkeypatch.setattr(trade, "_snapshot", lambda *a: pytest.fail("unexpected request"))
    for mode, product in [("mock", "kimchi"), ("real", "김치맛 과자")]:
        items = candidates()
        result = trade.apply_trade(AnalyzeExportRequest(**dict(BASE, product=product)), items, mode)
        assert result["reason"] in {"mock", "unknown_product"}
        assert items == candidates()


def test_customs_rejects_partial_year_and_ignores_total(monkeypatch):
    def item(code, month, hs="2005991000"):
        return (f"<item><hsCd>{hs}</hsCd><year>2025.{month:02}</year>"
                f"<statCd>{code}</statCd><expDlr>100</expDlr></item>")
    rows = [item("US", i) for i in range(1, 13)] + [item("JP", 1), item("US", 1, "2005999000")]
    def fake(*a, **kw):
        return ("<res><resultCode>00</resultCode><item><year>총계</year></item>"
                + "".join(rows) + "</res>").encode()
    monkeypatch.setattr(trade, "_request", fake)
    assert trade._customs("2005991000", 2025) == {"US": 1200}
    assert trade._customs("200599", 2025) == {"US": 1300}
    rows.append(rows[0])
    with pytest.raises(ValueError):
        trade._customs("2005991000", 2025)


def test_only_world_import_totals(monkeypatch):
    row = dict(period="2023", reporterCode=842, partnerCode=0, partner2Code=0,
               motCode=0, customsCode="C00", flowCode="M", cmdCode="200599", primaryValue=33)
    records = [row, dict(row, partnerCode=99), dict(row, flowCode="X"), dict(row, cmdCode="TOTAL")]
    monkeypatch.setattr(trade, "_request", lambda *a, **k: json.dumps(dict(data=records)))
    assert trade._imports("200599", 2025) == {2023: {842: 33}}


def test_kotra_matches_and_link_validation(monkeypatch):
    rec = dict(HSCD="200599", EXPORTSCALE="내수", NAT_NAME="미국", EXP_BHRC_SCR=2.53)
    article = dict(hsCdNm="2005991000,200899", newsTitl="품목", kotraNewsUrl="https://dream.kotra.or.kr/a?dataIdx=5")
    bad = dict(article, kotraNewsUrl="https://dream.kotra.or.kr.example/a?dataIdx=5")
    db = dict(header=dict(resultCode="00"), body=dict(itemList=dict(item=[article,bad])))
    def response(source, **kw):
        if source == "reports":
            return json.dumps(dict(response=db))
        return json.dumps(dict(resultCode=0, totalCount=2, records=[rec, dict(rec, HSCD="200598")]))
    monkeypatch.setattr(trade, "_request", response)
    assert trade._outlook("200599") == {"미국": {"내수": 2.53}}
    assert trade._reports() == [(["200599", "200899"], dict(title="품목", url=article["kotraNewsUrl"]))]


def test_common_year_and_independent_fallback(monkeypatch):
    data = dict(imports={2024: {842: 1e6}, 2023: {842: 1e7, 392: 1e9}},
                exports={"US": 99, "JP": 200}, previous={"US": 100, "JP": 0}, outlook={}, reports=[])
    monkeypatch.setattr(trade, "_snapshot", lambda *a: (data, {}))
    items = candidates()
    t = trade.apply_trade(AnalyzeExportRequest(**BASE), items, "real")
    assert t["import_year"] == 2023 and not t["growth_applied"]
    assert [r["market_size"] for r in items] == [70, 90]
    assert [r["growth_potential"] for r in items] == [65, 65]
    data["previous"]["JP"] = 100
    data["imports"] = {}
    items = candidates()
    again = trade.apply_trade(AnalyzeExportRequest(**BASE, hs_code="200599"), items, "real")
    assert again["growth_applied"] and again["explicit"] and not again["import_year"]
    assert [r["market_size"] for r in items] == [72, 72]
    assert [r["growth_potential"] for r in items] == [69, 100]
    assert t["fingerprint"] != again["fingerprint"]


def test_ranking_responds_to_trade_without_editing_kotra(monkeypatch):
    monkeypatch.setenv("PUBLIC_DATA_MODE", "real")
    monkeypatch.setenv("AI_MODE", "mock")
    monkeypatch.setenv("KSURE_API_KEY", "")
    def run(winner):
        values = {un: 1e10 if name == winner else 100 for name, (_, un, _) in trade.COUNTRIES.items()}
        data = dict(imports={2024: values}, exports={}, previous={}, outlook={}, reports=[])
        monkeypatch.setattr(trade, "_snapshot", lambda *a: (data, {}))
        report = _run_pipeline(AnalyzeExportRequest(**BASE))
        fields = report.provenance["example_data_fields"]
        assert "country_scores[].market_size" not in fields and "country_scores[].growth_potential" in fields
        assert report.recommended_country == winner
    run("Japan")
    run("Vietnam")


def test_concurrent_calls_share_requests_and_cache_failure(monkeypatch):
    trade._slot.cache_clear()
    gate = Event()
    calls = []
    def fake(source, **kwargs):
        calls.append(source)
        gate.wait(2)
        raise ValueError("credential-not-for-output")
    monkeypatch.setattr(trade, "_request", fake)
    with ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(trade._snapshot, "200599", 2025) for _ in range(3)]
        gate.set()
        for job in jobs:
            assert "credential-not-for-output" not in repr(job.result())
    _, meta = trade._snapshot("200599", 2025)
    assert all(s["state"] == "unavailable" and s["cached"] for s in meta.values())
    assert sorted(calls) == ["customs","customs","imports","outlook","reports"]
    trade._slot.cache_clear()
