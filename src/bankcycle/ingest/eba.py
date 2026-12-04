"""Load the EBA Transparency Exercise files: bank values (tr_oth.csv), the item dictionary
(SDD.xlsx) and the list of banks (TR_Metadata.xlsx)."""
import csv
import hashlib
import io
import logging
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import openpyxl
import psycopg
import yaml
from psycopg import sql
from psycopg.types.json import Jsonb

from bankcycle.settings import DATA_DIR, REPO_ROOT

log = logging.getLogger(__name__)

SOURCES_FILE = REPO_ROOT / "config" / "sources.yaml"

# The files are pinned by checksum, so their layout cannot change: only the columns the dbt
# models use are read. CSV header -> raw column.
TR_OTH_COLUMNS = {
    "LEI_Code": "lei_code",
    "NSA": "nsa",
    "Period": "period",
    "Item": "item",
    "ASSETS_FV": "assets_fv",
    "ASSETS_Stages": "assets_stages",
    "Exposure": "exposure",
    "Financial_instruments": "financial_instruments",
    "Amount": "amount",
    "n_quarters": "n_quarters",
}


@dataclass(frozen=True)
class EbaFile:
    exercise: int
    name: str
    url: str
    sha256: str
    path: Path


def load_config() -> list[EbaFile]:
    exercises = yaml.safe_load(SOURCES_FILE.read_text(encoding="utf-8"))["eba"]["exercises"]
    return [
        EbaFile(
            exercise=ex["year"],
            name=name,
            url=f"{ex['base_url'].rstrip('/')}/{name}",
            sha256=sha,
            path=DATA_DIR / "raw" / "eba" / str(ex["year"]) / name,
        )
        for ex in exercises
        for name, sha in ex["files"].items()
    ]


def verify(file: EbaFile) -> None:
    """EBA refuses scripted downloads, so the files are saved by hand. Check that this one
    is in place and is the pinned version."""
    if not file.path.exists():
        raise FileNotFoundError(
            f"{file.path} is missing. Download it in a browser from {file.url}"
        )
    with file.path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != file.sha256:
        raise ValueError(
            f"{file.path} is not the pinned file (SHA-256 {digest}, expected {file.sha256}). "
            f"Download it again from {file.url}"
        )


def parse_tr_oth(path: Path) -> list[dict]:
    """One dict per row, keyed by raw column. Empty cells become NULL."""
    data = path.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("cp1252")  # the 2021 file
    reader = csv.DictReader(io.StringIO(text, newline=""))
    return [{col: row[h] or None for h, col in TR_OTH_COLUMNS.items()} for row in reader]


def read_sheet(
    path: Path, sheets: tuple[str, ...], key: str, aliases: dict[str, str] | None = None
) -> list[dict]:
    """Rows of the first of `sheets` in the workbook, keyed by header, that have a `key` value.
    The header is the first row with a `key` cell: exercises put it on different rows."""
    aliases = aliases or {}
    with closing(openpyxl.load_workbook(path, read_only=True, data_only=True)) as wb:
        rows = wb[next(s for s in sheets if s in wb.sheetnames)].iter_rows(values_only=True)
        for row in rows:
            header = [str(h).strip() if h is not None else "" for h in row]
            header = [aliases.get(h, h) for h in header]
            if key in header:
                break
        records = [
            {h: str(v) if v is not None and str(v).strip() else None for h, v in zip(header, row)}
            for row in rows
        ]
    return [r for r in records if r[key]]


def parse_items(path: Path) -> list[dict]:
    """The item dictionary. previous_items holds the item's codes in earlier exercises."""
    # DERIVED_TEMPLATE is the 2022 and 2023 name
    rows = read_sheet(path, ("SDD",), key="Item", aliases={"DERIVED_TEMPLATE": "Template"})
    return [
        {
            "csv_file": r["CSV"],
            "template": r["Template"],
            "item": r["Item"],
            "label": r["Label"],
            "previous_items": {h: v for h, v in r.items() if h.startswith("Item_") and v},
        }
        for r in rows
    ]


def parse_institutions(path: Path) -> list[dict]:
    # "Banks list" is the 2021 name
    rows = read_sheet(path, ("List of Institutions", "Banks list"), key="LEI_Code")
    return [{"lei_code": r["LEI_Code"], "name": r["Name"]} for r in rows]


# Source file -> the raw table it fills and the parser that returns its rows.
LOADERS = {
    "tr_oth.csv": ("eba_tr_oth", parse_tr_oth),
    "SDD.xlsx": ("eba_items", parse_items),
    "TR_Metadata.xlsx": ("eba_institutions", parse_institutions),
}


def already_loaded(conn: psycopg.Connection, table: str, exercise: int, sha256: str) -> bool:
    query = sql.SQL("SELECT 1 FROM {} WHERE exercise = %s AND source_sha256 = %s LIMIT 1")
    row = conn.execute(query.format(sql.Identifier("raw", table)), (exercise, sha256)).fetchone()
    return row is not None


def replace_rows(
    conn: psycopg.Connection, table: str, exercise: int, sha256: str, rows: list[dict]
) -> int:
    """Swap one exercise's rows in a raw table for the given ones. The caller commits."""
    target = sql.Identifier("raw", table)
    conn.execute(sql.SQL("DELETE FROM {} WHERE exercise = %s").format(target), (exercise,))
    if not rows:
        return 0
    columns = sql.SQL(", ").join(map(sql.Identifier, ["exercise", *rows[0], "source_sha256"]))
    copy_sql = sql.SQL("COPY {} ({}) FROM STDIN").format(target, columns)
    with conn.cursor() as cur, cur.copy(copy_sql) as copy:
        for row in rows:
            values = (Jsonb(v) if isinstance(v, dict) else v for v in row.values())
            copy.write_row((exercise, *values, sha256))
    return len(rows)


def run(conn: psycopg.Connection) -> None:
    """Load each verified file into its raw tables, unless this version is already there."""
    for file in load_config():
        verify(file)
        table, parse = LOADERS[file.name]
        if already_loaded(conn, table, file.exercise, file.sha256):
            continue
        rows = replace_rows(conn, table, file.exercise, file.sha256, parse(file.path))
        conn.commit()
        log.info("eba/%s/%s: %d rows loaded", file.exercise, file.name, rows)
