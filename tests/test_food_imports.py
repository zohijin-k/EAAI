import json

import pytest
from scripts.refresh_food_imports import COUNTRIES, OUTPUT, SERIES, YEAR, snapshot


def test_reference_is_complete_and_refresh_fails_closed():
    saved = json.loads(OUTPUT.read_text())
    assert saved["year"] == YEAR and saved["indicator"] == SERIES
    rows = [dict(countryiso3code=iso, date=str(YEAR), indicator={"id": SERIES},
                 value=saved["percent"][name]) for iso, name in COUNTRIES.items()]
    meta = {"lastupdated": saved["updated"], "pages": 1}
    assert snapshot((meta, rows[::-1])) == saved
    for bad in [rows[:-1], rows + rows[:1], [dict(rows[0], value=None)] + rows[1:],
                [dict(rows[0], date="2024")] + rows[1:]]:
        with pytest.raises(ValueError):
            snapshot((meta, bad))
