"""The cable/wireline and PSAP module (5.0.0, steps 25 to 27): known readings of four reports, checked against the
PDFs as printed, and the module's published state (every difference read, every check accounted for).

The PDF tests read the stored reports (data/raw/dirs here, data/input/dirs in the data repository) with pdfplumber, a
few seconds each.
"""
import importlib
import sys
from pathlib import Path

import pandas as pd
import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
w = importlib.import_module("wireline_psap_text")
s25 = importlib.import_module("25_wireline_psap")
if not (w.RAW / "dirs" / "DOC-354510A1.pdf").exists():
    pytest.skip("the stored report PDFs are not here", allow_module_level=True)


def psap(doc):
    rows, totals, unparsed = s25.parse_psap(w.section(doc, "911"))
    return {(r["geography"], r["status"]): r for r in rows}, totals, unparsed


def test_michael_first_report_counts_and_names_by_state():
    """DOC-354510A1: "1 PSAP is reported down. (Jackson County ..., FL)"; "9 PSAPs have been re-routed with ALI
    (Cook County SO GA, ...)": the 9 split by the state after each name, and kept as a total to check."""
    rows, totals, _ = psap("DOC-354510A1")
    assert rows[("FL", "down")]["psaps"] == 1 and rows[("FL", "down")]["count_basis"] == "printed"
    assert rows[("GA", "rerouted with location")]["psaps"] + rows[("FL", "rerouted with location")]["psaps"] == 9
    assert {"geography": "disaster area", "scope": "rerouted with location", "printed_total": 9,
            "previous_day_printed": None} in totals


def test_irma_totals_by_state_equal_the_rows():
    rows, totals, _ = psap("DOC-346710A1")
    fl = sum(r["psaps"] for (g, _), r in rows.items() if g == "FL")
    assert fl == 29 and {"geography": "FL", "scope": "affected (any)", "printed_total": 29,
                         "previous_day_printed": 29} in totals


def test_ida_state_list_and_zeta_state_table():
    ida = {r["geography"]: r["subscribers_out"] for r in s25.parse_cable(w.section("DOC-375318A1", "cable"))}
    assert ida == {"AL": 478, "LA": 338115, "MS": 16106}
    zeta = s25.parse_cable(w.section("DOC-367882A1", "cable"))
    assert [r["geography"] for r in zeta] == ["AL", "FL", "GA", "LA", "MS", "NC", "SC"]  # the stray page number is no row
    assert all(r["form"] == "state table" for r in zeta)


MOD = s25.OUT


@pytest.mark.skipif(not (MOD / "checks.csv").exists(), reason="the module is not built (run steps 25 to 27)")
def test_every_check_and_difference_is_accounted_for():
    chk = pd.read_csv(MOD / "checks.csv", dtype=str, keep_default_na=False)
    fcc = pd.read_csv(MOD / "fcc_inconsistencies.csv", dtype=str, keep_default_na=False)
    assert len(fcc) == (chk.result == "differs").sum() and (fcc.reading != "").all()
    ext = pd.read_csv(MOD / "external_check.csv", dtype=str, keep_default_na=False)
    assert set(ext.match) <= {"y", "n", "partial"} and (ext[ext.match != "y"].explanation != "").all()


@pytest.mark.skipif(not (MOD / "cable_wireline.csv").exists(), reason="the module is not built")
def test_values_as_printed():
    """No imputation: every subscribers_out is the printed figure; no county geography; every report present."""
    c = pd.read_csv(MOD / "cable_wireline.csv", dtype=str, keep_default_na=False)
    has = c[c.subscribers_out != ""]
    assert (has.subscribers_out == has.printed.str.replace(",", "")).all()
    assert c.geography.str.fullmatch(r"disaster area|none printed|[A-Z]{2}").all()
    p = pd.read_csv(MOD / "psap_status.csv", dtype=str, keep_default_na=False)
    assert set(c.doc_id) == set(p.doc_id) == set(w.reports().doc_id)
