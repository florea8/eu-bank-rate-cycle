from pathlib import Path

from bankcycle.ingest import ecb

FIXTURE = Path(__file__).parent / "fixtures" / "ecb_dfr.csv"


def test_parse_real_response():
    rows = ecb.parse(FIXTURE.read_bytes())

    assert rows == [
        ("2022-07-25", -0.5),
        ("2022-07-26", -0.5),
        ("2022-07-27", 0.0),
        ("2022-07-28", 0.0),
    ]
