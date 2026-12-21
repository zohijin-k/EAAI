"""Refresh the common-year WDI reference for the five built-in candidate markets."""
import json
from pathlib import Path

import requests

SERIES = "TM.VAL.FOOD.ZS.UN"
COUNTRIES = {"USA": "United States", "VNM": "Vietnam", "JPN": "Japan",
             "ARE": "United Arab Emirates", "DEU": "Germany"}
YEAR = 2023
OUTPUT = Path(__file__).resolve().parents[1] / "frontend/src/data/food-imports.json"


def snapshot(data):
    metadata, rows = data
    values = {}
    for row in rows:
        code = row["countryiso3code"]
        if code not in COUNTRIES or row["date"] != str(YEAR):
            continue
        raw = row["value"]
        if (row["indicator"]["id"] != SERIES or type(raw) not in (float, int)
                or not 0 <= raw <= 100 or code in values):
            raise ValueError("Invalid or duplicate indicator for " + code)
        values[code] = raw
    if values.keys() != COUNTRIES.keys() or metadata["pages"] != 1:
        raise ValueError("Incomplete World Bank response")
    return {"indicator": SERIES, "year": YEAR, "updated": metadata["lastupdated"],
            "source": "https://data.worldbank.org/indicator/" + SERIES,
            "percent": {country: values[iso] for iso, country in COUNTRIES.items()}}


if __name__ == "__main__":
    response = requests.get(
        f"https://api.worldbank.org/v2/country/{';'.join(COUNTRIES)}/indicator/{SERIES}",
        params={"date": YEAR, "format": "json", "per_page": 100}, timeout=30)
    response.raise_for_status()
    OUTPUT.write_text(json.dumps(snapshot(response.json()), indent=2) + "\n", encoding="utf8")
