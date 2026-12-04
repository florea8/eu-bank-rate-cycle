import hashlib

import openpyxl
import pytest

from bankcycle.ingest import eba

CONTENT = b"LEI_Code,Period\nX,202506\n"


def _file(path):
    return eba.EbaFile(exercise=2025, name="tr_oth.csv", url="https://example.test/tr_oth.csv",
                       sha256=hashlib.sha256(CONTENT).hexdigest(), path=path)


def test_verify_accepts_the_pinned_file(tmp_path):
    path = tmp_path / "tr_oth.csv"
    path.write_bytes(CONTENT)

    eba.verify(_file(path))


def test_verify_says_where_to_download_a_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="Download it in a browser from https://example.test"):
        eba.verify(_file(tmp_path / "tr_oth.csv"))


def test_verify_rejects_a_different_file(tmp_path):
    path = tmp_path / "tr_oth.csv"
    path.write_bytes(b"another exercise's file")

    with pytest.raises(ValueError, match="is not the pinned file"):
        eba.verify(_file(path))


# The 2025 layout, with columns the loader does not keep
TR_OTH_HEADER = ["LEI_Code", "NSA", "Period", "Item", "Label", "ASSETS_FV", "ASSETS_Stages",
                 "Exposure", "Financial_instruments", "Amount", "Fin_end_year", "n_quarters"]


def _write_csv(path, rows, encoding="utf-8"):
    lines = [",".join(f'"{v}"' for v in r) for r in [TR_OTH_HEADER, *rows]]
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode(encoding))
    return path


def test_parse_tr_oth_keeps_the_used_columns(tmp_path):
    path = _write_csv(tmp_path / "tr_oth.csv", [
        ["LEI1", "DE", "202506", "2520101", "OWN FUNDS", "0", "0", "0", "0", "7054.23", "0", "2"],
        ["LEI1", "DE", "202506", "2520102", "CET1", "0", "0", "0", "0", "", "0", "2"],
    ])

    first, empty = eba.parse_tr_oth(path)

    assert first == {
        "lei_code": "LEI1", "nsa": "DE", "period": "202506", "item": "2520101",
        "assets_fv": "0", "assets_stages": "0", "exposure": "0", "financial_instruments": "0",
        "amount": "7054.23", "n_quarters": "2",
    }
    assert empty["amount"] is None


def test_parse_tr_oth_reads_windows_1252(tmp_path):
    path = _write_csv(tmp_path / "tr_oth.csv", [
        ["LEI–1", "DE", "202106", "2121007", "Hedge", "0", "0", "0", "0", "1.5", "0", "2"],
    ], encoding="cp1252")

    (parsed,) = eba.parse_tr_oth(path)

    assert parsed["lei_code"] == "LEI–1"


def _workbook(path, sheet, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    for row in rows:
        ws.append(row)
    wb.save(path)
    return path


def test_parse_items_keeps_previous_codes(tmp_path):
    path = _workbook(tmp_path / "SDD.xlsx", "SDD", [
        [None, None, None, None, "For reference, previous exercises' items"],
        ["CSV", "Template", "Collection", "Item", "Item_TR_2024", "Item_TR_2023", "Label"],
        ["tr_oth.csv", "Capital", "TR2025", 2520101, 2420101, 2320101, "OWN FUNDS"],
        ["tr_oth.csv", "Capital", "TR2025", 2520154, None, None, "NEW ITEM"],
        [None] * 7,
    ])

    first, new = eba.parse_items(path)

    assert first == {
        "csv_file": "tr_oth.csv",
        "template": "Capital",
        "item": "2520101",
        "label": "OWN FUNDS",
        "previous_items": {"Item_TR_2024": "2420101", "Item_TR_2023": "2320101"},
    }
    assert new["previous_items"] == {}


def test_parse_items_2022_layout(tmp_path):
    path = _workbook(tmp_path / "SDD.xlsx", "SDD", [
        ["CSV", "DERIVED_TEMPLATE", "Item", "Item_TR_2021", "Item_ST_TR_16", "Label"],
        ["tr_oth.csv", "Capital", 2220101, 2120101, 1690801, "OWN FUNDS"],
    ])

    (item,) = eba.parse_items(path)

    assert item["template"] == "Capital"
    assert item["previous_items"] == {"Item_TR_2021": "2120101", "Item_ST_TR_16": "1690801"}


@pytest.mark.parametrize("sheet", ["List of Institutions", "Banks list"])
def test_parse_institutions(tmp_path, sheet):
    path = _workbook(tmp_path / "TR_Metadata.xlsx", sheet, [
        ["2025 EU-wide Transparency Exercise"],
        ["Country", "Desc_country", "LEI_Code", "Name", "Finrep"],
        ["AT", "Austria", "LEI1", "Bank One", "Yes - IFRS"],
        ["AT", "Austria", "LEI2", "Bank Two", "Yes - IFRS"],
    ])

    banks = eba.parse_institutions(path)

    assert banks == [{"lei_code": "LEI1", "name": "Bank One"},
                     {"lei_code": "LEI2", "name": "Bank Two"}]
