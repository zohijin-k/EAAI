import json

import pytest
from scripts.refresh_merchandise import COUNTRIES, OUTPUT, SERIES, YEARS, save, snapshot


def records():
    data = json.loads(OUTPUT.read_text())
    rows = [dict(countryiso3code=iso, date=year, indicator={"id": SERIES},
                 value=data["usd"][name][i])
            for iso, name in COUNTRIES.items() for i, year in enumerate(YEARS)]
    return dict(pages=1, page=1, sourceid="2", total=len(rows), lastupdated=data["updated"]), rows


def test_all_countries_use_consecutive_years_in_any_row_order():
    meta, rows = records()
    assert int(YEARS[1]) == int(YEARS[0]) + 1
    assert snapshot([meta, rows[::-1]]) == json.loads(OUTPUT.read_text())


@pytest.mark.parametrize("bad", [None, 0, -1, True, "123", float("nan"), float("inf")])
def test_invalid_refresh_preserves_previous_snapshot(tmp_path, bad):
    meta, rows = records()
    file = tmp_path / "snapshot.json"
    save((meta, rows), file)
    rows[0]["value"] = bad
    with pytest.raises(ValueError):
        save((meta, rows), file)
    assert file.read_bytes() == OUTPUT.read_bytes()


def test_reject_wrong_source_year_and_duplicate():
    meta, rows = records()
    for invalid in [(dict(meta, pages=2), rows), (dict(meta, sourceid="3"), rows),
                    (meta, rows[1:]), (meta, [rows[1]] + rows[1:]),
                    (meta, [dict(rows[0], date="2022")] + rows[1:]),
                    (meta, [dict(rows[0], indicator={"id": "other"})] + rows[1:])]:
        with pytest.raises(ValueError):
            snapshot(invalid)
