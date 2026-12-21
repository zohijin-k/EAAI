"""Fetch public trade series for a code, then score only comparable panels."""
import json
import math
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timezone
from functools import lru_cache
from http.client import HTTPSConnection
from threading import Lock
from urllib.parse import urlencode, unquote
from xml.etree import ElementTree as ET

from services.adapters.kotra_adapter import product_db_api_key
from services.provenance import canonical_sha256

# Korean customs, UN reporter, KOTRA country name
COUNTRIES = {
    "United States": ("US", 842, "미국"), "Japan": ("JP", 392, "일본"),
    "Germany": ("DE", 276, "독일"), "Vietnam": ("VN", 704, "베트남"),
    "United Arab Emirates": ("AE", 784, "아랍에미리트"),
    "China": ("CN", 156, "중국"), "United Kingdom": ("GB", 826, "영국"),
    "France": ("FR", 250, "프랑스"), "Australia": ("AU", 36, "호주"),
    "India": ("IN", 699, "인도"), "Canada": ("CA", 124, "캐나다"),
    "Singapore": ("SG", 702, "싱가포르"), "Thailand": ("TH", 764, "태국"),
    "Indonesia": ("ID", 360, "인도네시아"), "Brazil": ("BR", 76, "브라질"),
    "Mexico": ("MX", 484, "멕시코"), "Malaysia": ("MY", 458, "말레이시아"),
}
CODES = {"김치": "2005991000", "kimchi": "2005991000", "라면": "190230",
         "ramen": "190230", "립스틱": "330410", "lipstick": "330410"}
PROVIDERS = {
    "customs": ("apis.data.go.kr", "/1220000/nitemtrade/getNitemtradeList", "KCS_API_KEY"),
    "imports": ("comtradeapi.un.org", "/data/v1/get/C/A/HS", "COMTRADE_API_KEY"),
    "outlook": ("apis.data.go.kr", "/B410001/export-recommend-info/search", "KOTRA_API_KEY"),
    "reports": ("apis.data.go.kr", "/B410001/cmmdtDb/cmmdtDb", "KOTRA_PRODUCT_DB_API_KEY"),
}
_POOL = ThreadPoolExecutor(max_workers=8)
_LOCK = Lock()
_PENDING = {}


def _request(source, **params):
    host, path, key_name = PROVIDERS[source]
    key = product_db_api_key() if source == "reports" else os.getenv(key_name, "").strip()
    if not key:
        raise ValueError("missing_key")
    headers = {}
    if source == "imports":
        if any(key == os.getenv(name, "").strip() for _, _, name in PROVIDERS.values()
               if name != key_name):
            raise ValueError("wrong_provider_key")
        headers["Ocp-Apim-Subscription-Key"] = key
    else:
        params["serviceKey"] = unquote(key)
    # No redirects, retries, request logging or user-selected destinations.
    conn = HTTPSConnection(host, timeout=6)
    try:
        conn.request("GET", path + "?" + urlencode(params), headers=headers)
        res = conn.getresponse()
        if res.status != 200:
            raise ValueError("upstream")
        body = res.read(5_000_001)
        if len(body) > 5_000_000:
            raise ValueError("too_large")
        return body
    finally:
        conn.close()


def _customs(code, year):
    raw = _request("customs", strtYymm=f"{year}01", endYymm=f"{year}12", hsSgn=code)
    root = ET.fromstring(raw)
    if root.findtext(".//resultCode") != "00":
        raise ValueError("customs")
    months = {}
    seen = set()
    for item in root.iter("item"):
        hs, period, iso = (item.findtext(field) or "" for field in ("hsCd", "year", "statCd"))
        if not hs.startswith(code) or not re.fullmatch(r"[0-9]{10}", hs):
            continue
        if not re.fullmatch(rf"{year}\.(0[1-9]|1[0-2])", period):
            continue
        if (iso, period, hs) in seen:
            raise ValueError("duplicate")
        seen.add((iso, period, hs))
        total = months.setdefault(iso, {})
        amount = int(item.findtext("expDlr"))
        if not 0 <= amount <= 10**16:
            raise ValueError("negative")
        total[period] = total.get(period, 0) + amount
    # A missing month is not evidence of zero exports.
    return {iso: sum(values.values()) for iso, values in months.items() if len(values) == 12}


def _imports(code, year):
    years = range(year - 3, year + 1)
    raw = _request("imports", reporterCode=",".join(str(c[1]) for c in COUNTRIES.values()),
                   partnerCode="0", partner2Code="0", customsCode="C00", motCode="0",
                   period=",".join(map(str, years)), cmdCode=code, flowCode="M", maxRecords=500)
    result = {}
    for row in json.loads(raw)["data"]:
        if (row["flowCode"] != "M" or row["cmdCode"] != code or row["partnerCode"] != 0
                or row["partner2Code"] != 0 or row["motCode"] != 0 or row["customsCode"] != "C00"):
            continue
        period, reporter = int(row["period"]), int(row["reporterCode"])
        value = row.get("primaryValue")
        if period not in years or value is None or not 0 < value <= 10**16:
            continue
        panel = result.setdefault(period, {})
        if reporter in panel:
            raise ValueError("duplicate")
        panel[reporter] = value
    return result


def _outlook(code):
    data = json.loads(_request("outlook", pageNo=1, numOfRows=1000, hscd=code))
    if str(data["resultCode"]) != "0" or len(data["records"]) != int(data["totalCount"]):
        raise ValueError("incomplete")
    result = {}
    for row in data["records"]:
        stage, value = row["EXPORTSCALE"], float(row["EXP_BHRC_SCR"])
        if row["HSCD"] == code and stage in ("내수", "초보", "유망", "성장", "선도") and math.isfinite(value):
            result.setdefault(row["NAT_NAME"], {})[stage] = value
    return result


def _reports():
    # The feed may ignore search filters. Keep only valid KOTRA links and exact HS prefixes.
    data = json.loads(_request("reports", pageNo=1, numOfRows=10, type="json"))["response"]
    if data["header"]["resultCode"] != "00":
        raise ValueError("reports")
    items = []
    for row in data["body"]["itemList"]["item"]:
        url = row.get("kotraNewsUrl") or ""
        if re.fullmatch(r"https://dream\.kotra\.or\.kr/[\w/.-]+\?dataIdx=[0-9]+", url):
            codes = re.findall(r"(?<!\d)\d{6}(?:\d{2}){0,2}(?!\d)", row.get("hsCdNm") or "")
            items.append(([c[:6] for c in codes], {"title": row["newsTitl"][:140], "url": url}))
    return items


@lru_cache(maxsize=128)
def _slot(key):
    return {}


def _load(slot, fn, args):
    try:
        data = fn(*args)
        state = "ok" if data else "empty"
    except Exception:
        # Exceptions from the transport can contain the service key.
        data, state = {}, "unavailable"
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _LOCK:
        slot.update(data=data, state=state, fetched_at=stamp if state != "unavailable" else None,
                    expires=time.monotonic() + (21600 if state == "ok" else 120))


def _snapshot(code, year):
    tasks = {"imports": (_imports, code[:6], year), "exports": (_customs, code, year),
             "previous": (_customs, code, year-1), "outlook": (_outlook, code[:6]),
             "reports": (_reports,)}
    jobs = {}
    with _LOCK:
        for name, key in tasks.items():
            slot = _slot(key)
            cached = slot.get("expires", 0) > time.monotonic()
            if not cached and key not in _PENDING and len(_PENDING) < 24:
                _PENDING[key] = _POOL.submit(_load, slot, key[0], key[1:])
            jobs[name] = (slot, cached, _PENDING.get(key))
    wait([f for _, _, f in jobs.values() if f], timeout=7)
    data, sources = {}, {}
    with _LOCK:
        for name, (slot, cached, future) in jobs.items():
            valid = slot.get("expires", 0) > time.monotonic()
            data[name] = slot["data"] if valid else {}
            sources[name] = dict(state=slot["state"] if valid else "timeout",
                                 cached=cached, fetched_at=slot.get("fetched_at") if valid else None)
        for key in list(_PENDING):
            if _PENDING[key].done():
                del _PENDING[key]
    return data, sources


def apply_trade(payload, candidates, mode):
    """Mutate the two market inputs before scoring, retaining all baseline inputs."""
    code = payload.hs_code or CODES.get(payload.product.casefold())
    if not code or mode != "real":
        return {"reason": "mock" if mode != "real" else "unknown_product", "code": code}
    year = datetime.now(timezone.utc).year - 1
    data, sources = _snapshot(code, year)
    countries = [COUNTRIES.get(item["country"], (None, None, None)) for item in candidates]
    unmapped = [item["country"] for item in candidates if item["country"] not in COUNTRIES]
    common = max((y for y, panel in data["imports"].items()
                  if all(un in panel for _, un, _ in countries)), default=None)
    growth = all(iso in data["exports"] and data["previous"].get(iso, 0) > 0
                 for iso, _, _ in countries)
    rows = []
    for item, (iso, un, ko) in zip(candidates, countries):
        imports = data["imports"].get(common, {}).get(un)
        exports, previous = data["exports"].get(iso), data["previous"].get(iso)
        change = 100 * (exports / previous - 1) if previous and exports is not None else None
        before = {k: item[k] for k in ("market_size", "growth_potential")}
        if common:
            item["market_size"] = max(0, min(100, round(10 * math.log10(imports))))
        if growth:
            item["growth_potential"] = round(70 + max(-30, min(30, change)))
        rows.append(dict(country=item["country"], imports=imports, exports=exports, previous=previous,
                         change=round(change, 2) if change is not None else None, baseline=before,
                         market_size=item["market_size"], growth_potential=item["growth_potential"],
                         outlook=data["outlook"].get(ko, {})))
    return dict(code=code, unmapped=unmapped, explicit=bool(payload.hs_code), import_year=common, export_year=year,
                growth_applied=growth, rows=rows, sources=sources, model="trade-v1",
                reports=[article for codes, article in data["reports"] if code[:6] in codes],
                fingerprint=canonical_sha256([code, year, common, growth, rows]))
