"""The ECB deposit facility rate, daily, from the ECB data API."""
import csv
import io
import logging

import psycopg
import requests

log = logging.getLogger(__name__)

SERIES_ID = "dfr"
URL = "https://data-api.ecb.europa.eu/service/data/FM/D.U2.EUR.4F.KR.DFR.LEV"
START_PERIOD = "2019-01"


def parse(content: bytes) -> list[tuple[str, float]]:
    """(day, rate) pairs from the API's CSV."""
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    return [(row["TIME_PERIOD"], float(row["OBS_VALUE"])) for row in reader]


def run(conn: psycopg.Connection) -> None:
    """Replace the whole series: it is a few thousand rows, small enough to reload each time.
    The caller commits."""
    resp = requests.get(URL, params={"format": "csvdata", "startPeriod": START_PERIOD}, timeout=60)
    resp.raise_for_status()
    rows = parse(resp.content)
    conn.execute("DELETE FROM raw.ecb_observations WHERE series_id = %s", (SERIES_ID,))
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO raw.ecb_observations (series_id, time_period, obs_value) "
            "VALUES (%s, %s, %s)",
            [(SERIES_ID, *row) for row in rows],
        )
    log.info("ecb/%s: %d rows loaded", SERIES_ID, len(rows))
