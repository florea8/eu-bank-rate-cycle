from datetime import date
from pathlib import Path

import pytest

from bankcycle.ingest import ecb

FIXTURE = Path(__file__).parent / "fixtures" / "ecb_dfr.csv"


def test_parse_real_response():
    rows = ecb.parse(FIXTURE.read_bytes())

    assert len(rows) == 4
    assert rows[0] == {
        "series_key": "FM.D.U2.EUR.4F.KR.DFR.LEV",
        "time_period": "2022-07-25",
        "obs_value": -0.5,
        "obs_status": "A",
        "title": "Deposit facility - date of changes (raw data) - Level",
    }
    assert [r["obs_value"] for r in rows] == [-0.5, -0.5, 0.0, 0.0]


def test_parse_fails_on_missing_columns():
    with pytest.raises(ValueError, match="OBS_VALUE"):
        ecb.parse(b"KEY,TIME_PERIOD,OBS_STATUS,TITLE\nX,2024-01-01,A,t\n")


def test_parse_empty_value_is_none():
    content = b"KEY,TIME_PERIOD,OBS_VALUE,OBS_STATUS,TITLE\nX,2024-01-01,,M,t\n"
    assert ecb.parse(content)[0]["obs_value"] is None


def test_save_raw_layout(tmp_path):
    path = ecb.save_raw(b"abc", "dfr", "2026-08", tmp_path, date(2026, 11, 3))
    assert path == tmp_path / "ecb" / "2026-11-03" / "dfr_from_2026-08.csv"
    assert path.read_bytes() == b"abc"


@pytest.mark.parametrize(
    "latest, expected",
    [
        (None, "2019-01"),
        ("2026-11-02", "2026-08"),
        ("2025-06", "2025-03"),
        ("2025-02-14", "2024-11"),
        ("2025-03", "2024-12"),
    ],
)
def test_incremental_start(latest, expected):
    assert ecb.incremental_start(latest, default="2019-01") == expected


def test_load_config_has_dfr():
    base_url, series = ecb.load_config()
    assert base_url.startswith("https://")
    assert ecb.Series("dfr", "FM", "D.U2.EUR.4F.KR.DFR.LEV") in series
