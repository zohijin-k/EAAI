"""Refresh a complete, common-year pair of WTO merchandise import observations via WDI."""
import json
import math
from datetime import date
from pathlib import Path

import requests

if __package__:
    from .refresh_food_imports import COUNTRIES
else:
    from refresh_food_imports import COUNTRIES

SERIES = "TM.VAL.MRCH.CD.WT"
YEARS = ("2024", "2025")
URL = (f"https://api.worldbank.org/v2/country/{';'.join(COUNTRIES)}/indicator/{SERIES}"
       f"?date={YEARS[0]}:{YEARS[1]}&format=json&per_page=100")
OUTPUT = Path(__file__).resolve().parents[1] / "frontend/src/data/merchandise.json"


def snapshot(data):
    metadata, rows = data
    if (metadata["pages"] != 1 or metadata["page"] != 1 or metadata["sourceid"] != "2"
            or metadata["total"] != len(rows) or len(rows) != len(COUNTRIES) * len(YEARS)):
        raise ValueError("Expected one complete WDI response")
    updated = date.fromisoformat(metadata["lastupdated"])
    observations = {}
    for row in rows:
        iso, year, value = row["countryiso3code"], row["date"], row["value"]
        if (iso not in COUNTRIES or year not in YEARS or (iso, year) in observations
                or row["indicator"]["id"] != SERIES or type(value) not in (int, float)
                or not math.isfinite(value) or value <= 0):
            raise ValueError(f"Invalid import observation: {iso} {year}")
        observations[iso, year] = value
    return {"indicator": SERIES, "updated": updated.isoformat(), "api": URL,
            "source": f"https://data.worldbank.org/indicator/{SERIES}",
            "years": list(YEARS),
            "usd": {name: [observations[iso, year] for year in YEARS]
                    for iso, name in COUNTRIES.items()}}


def save(data, output=OUTPUT):
    content = json.dumps(snapshot(data), indent=2) + "\n"
    temp = output.with_suffix(".tmp")
    temp.write_text(content, encoding="utf8")
    temp.replace(output)


if __name__ == "__main__":
    response = requests.get(URL, timeout=60)
    response.raise_for_status()
    save(response.json())
