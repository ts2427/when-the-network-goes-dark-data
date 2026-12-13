"""Version 5.0.0 (Tim's decisions of 2026-12-13): one source for the cable/wireline figures, the corrections it makes to
context/dirs_cable_wireline.csv, the peak figure's basis, and the completeness sweep.

The printed forms step 17 used to read itself (until 4.0.1) are tested here on the module's extractor (step 25), which
now supplies every figure: the same wording, plus the three reports and 16 previous-day figures step 17 missed.
"""
import importlib
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
w = importlib.import_module("wireline_psap_text")
s25 = importlib.import_module("25_wireline_psap")
s17 = importlib.import_module("17_cable_wireline")
from config import OUTPUT  # noqa: E402

PDFS = (w.RAW / "dirs" / "DOC-354510A1.pdf").exists()
pdfs = pytest.mark.skipif(not PDFS, reason="the stored report PDFs are not here")
built = pytest.mark.skipif(not (s17.OUT.exists() and s17.MODULE.exists()),
                           reason="run steps 25 to 27 and 17 first")


def cable(text_or_doc: str) -> list[tuple]:
    sec = w.section(text_or_doc, "cable") if text_or_doc.startswith("DOC-") else text_or_doc
    return [(r["geography"], r["subscribers_out"], r["previous_day_printed"], r["at_least"], r["form"])
            for r in s25.parse_cable(sec)]


# ---- the printed forms, on the module's extractor (wording from the reports)
def test_sentence_with_next_sentence_previous_day():  # Beryl 2024-07-13 (DOC-403935A1)
    assert cable("Cable and wireline companies reported in the DIRS that there are 471,792 subscribers out of service "
                 "in the disaster area for Hurricane Beryl. This is down from 497,793 yesterday.\n") == [
        ("disaster area", 471792, 497793, "n", "sentence")]


def test_sentence_naming_several_states_is_the_area_and_mid_sentence_previous_day():  # Irma 2017-09-12
    assert cable("There are at least 7,184,909 (down from 7,597,945 yesterday) subscribers out of service in the "
                 "affected areas in Alabama, Florida, and Georgia. There are a total of 819 (up from 390 yesterday) "
                 "non-mobile switching centers out in Florida.\n") == [
        ("disaster area", 7184909, 7597945, "y", "sentence")]


def test_switching_centre_previous_day_is_not_taken():  # Harvey-style: the next "up from N yesterday" is not ours
    assert cable("There are 189,487 subscribers out of service in the affected areas. There are 5 switching centers "
                 "out (up from 11 yesterday).\n") == [("disaster area", 189487, None, "n", "sentence")]


@pdfs
@pytest.mark.parametrize("doc, rows", [
    # Michael 2018-10-21: one state named; the section, not the summary paragraph's 103,811
    ("DOC-354668A1", [("FL", 56334, 60300, "n", "sentence")]),
    ("DOC-354510A1", [("AL", 14855, None, "n", "state table"), ("FL", 185841, None, "n", "state table"),
                      ("GA", 63473, None, "n", "state table")]),  # Michael 2018-10-11, a state table
    # Zeta 2020-10-30: the state table runs past the page number "10" (step 17 kept AL only)
    ("DOC-367882A1", [("AL", 110054, None, "n", "state table"), ("FL", 1434, None, "n", "state table"),
                      ("GA", 86256, None, "n", "state table"), ("LA", 181885, None, "n", "state table"),
                      ("MS", 52841, None, "n", "state table"), ("NC", 126416, None, "n", "state table"),
                      ("SC", 45248, None, "n", "state table")]),
    ("DOC-375318A1", [("AL", 478, None, "n", "state list"), ("LA", 338115, None, "n", "state list"),
                      ("MS", 16106, None, "n", "state list")]),  # Ida 2021-08-30, names then figures
    # Ida 2021-09-15 and 16: "by state in the disaster area in Louisiana and Texas; ..." (step 17: "none printed")
    ("DOC-375778A1", [("LA", 102376, None, "n", "state list"), ("TX", 12461, None, "n", "state list")]),
    ("DOC-375808A1", [("LA", 104417, None, "n", "state list"), ("TX", 23416, None, "n", "state list")]),
    ("DOC-387810A1", [("FL", 441799, None, "n", "state list"), ("GA", None, None, "n", "state list"),
                      ("SC", 36620, None, "n", "state list")]),  # Ian 2022-10-01, "Georgia: None" kept
    ("DOC-346607A1", [("none printed", None, None, "n", "statement only")]),  # Irma 2017-09-07, no figure
    # previous-day figures step 17 left blank: "(up from at least N yesterday)" and "(down from N)"
    ("DOC-346381A1", [("disaster area", 189487, 148565, "y", "sentence")]),
    ("DOC-406099A1", [("disaster area", 654220, 750761, "n", "sentence")]),
])
def test_report_as_printed(doc, rows):
    assert cable(doc) == rows


# ---- step 17: built from the module, row for row
def test_released_form_names():
    note = "state list: " + s17.NAME_LIST_NOTE
    assert s17.released_form("state table", "") == "code table"
    assert s17.released_form("state list", note) == "name list"
    assert s17.released_form("state list", "") == "colon list"
    assert s17.released_form("statement only", "") == "none"
    assert s17.released_form("sentence", note) == "sentence"


@built
def test_context_table_agrees_with_the_module_row_for_row():
    """Geography, value and form (in the released names); at_least has no column in the context table."""
    c = pd.read_csv(s17.OUT, dtype=str, keep_default_na=False)
    m = pd.read_csv(s17.MODULE, dtype=str, keep_default_na=False)
    notes = pd.read_csv(s17.INVENTORY, dtype=str, keep_default_na=False).set_index("doc_id").layout_notes
    want = sorted((r.doc_id, r.geography, r.subscribers_out, s17.released_form(r.form, notes.get(r.doc_id, "")))
                  for r in m.itertuples())
    have = sorted((r.doc_id, r.area, r.subscribers_out, r.form) for r in c.itertuples())
    assert have == want
    assert list(c.columns) == s17.COLS and set(c.source) == {"pdf"}


@built
def test_the_corrected_reports():
    c = pd.read_csv(s17.OUT, dtype=str, keep_default_na=False)
    got = {(r.doc_id, r.area): r.subscribers_out for r in c.itertuples()
           if r.doc_id in ("DOC-367882A1", "DOC-375778A1", "DOC-375808A1")}
    assert got == {("DOC-367882A1", "AL"): "110054", ("DOC-367882A1", "FL"): "1434", ("DOC-367882A1", "GA"): "86256",
                   ("DOC-367882A1", "LA"): "181885", ("DOC-367882A1", "MS"): "52841",
                   ("DOC-367882A1", "NC"): "126416", ("DOC-367882A1", "SC"): "45248",
                   ("DOC-375778A1", "LA"): "102376", ("DOC-375778A1", "TX"): "12461",
                   ("DOC-375808A1", "LA"): "104417", ("DOC-375808A1", "TX"): "23416"}
    assert (c.area == "none printed").sum() == 4 and set(c[c.area == "none printed"].storm) == {"Irma"}


@built
def test_previous_day_figures_now_read():
    c = pd.read_csv(s17.OUT, dtype=str, keep_default_na=False).set_index("doc_id")
    assert c.loc["DOC-346381A1", "previous_day_printed"] == "148565"  # Harvey 2017-08-28, "at least"
    assert c.loc["DOC-387727A1", "previous_day_printed"] == "26716"  # Ian 2022-09-29, next sentence
    assert c.loc["DOC-406099A1", "previous_day_printed"] == "750761"  # Helene 2024-10-02, no "yesterday"
    # two FCC inconsistencies, flagged and kept as printed
    assert c.loc["DOC-346478A1", "previous_day_check"] == "mismatch"  # Harvey 09-03: 179,981 vs 197,142
    assert c.loc["DOC-406099A1", "previous_day_check"] == "mismatch"  # Helene 10-02: 750,761 vs 796,999


# ---- the peak figure and its basis (results.json chapter_3)
@pytest.mark.skipif(not (OUTPUT / "results.json").exists(), reason="run step 10 first")
@built
def test_peak_cable_figure_and_basis():
    storms = json.loads((OUTPUT / "results.json").read_text(encoding="utf-8"))["chapter_3"]["storms"]
    c = pd.read_csv(s17.OUT, dtype=str, keep_default_na=False)
    for s in storms:
        v, basis = s["cable_wireline_subs_out_at_peak"]["value"], s["cable_peak_basis"]
        assert (v is None) == (basis is None)
        if basis == "sum of printed states":
            rows = c[(c.doc_id == s["peak_doc_id"]) & c.area.str.fullmatch(r"[A-Z]{2}") & (c.subscribers_out != "")]
            assert v == rows.subscribers_out.astype(int).sum()
        else:
            assert basis in ("area total", "Texas only; Louisiana figure covers both storms and stays with Ida", None)
    by = {s["storm"]: s for s in storms}
    assert by["Ida"]["cable_wireline_subs_out_at_peak"]["value"] == 478 + 338115 + 16106  # 354,699, not shared
    nich = by["Nicholas"]
    assert nich["cable_wireline_subs_out_at_peak"]["value"] == 12461  # Texas only (shared report, cell-site rule)
    assert nich["cable_peak_basis"] == "Texas only; Louisiana figure covers both storms and stays with Ida"
    assert all(nich[k].get("report_shared_by_storms") for k in ("peak_sites_out", "peak_pct_out", "sites_served_at_peak"))


# ---- the completeness sweep (step 28; runs in the data repository too)
s28 = importlib.import_module("28_cable_sweep")


def test_sweep_heading_is_a_line_of_its_own():  # fix 1: Michael 2018-10-21's summary paragraph is not the section
    sw = s28
    text = ("In Florida, the number of cable systems and wireline subscribers out of service in the affected areas fell "
            "from 103,811 to 56,334 over the last three days.\n\nCable Systems and Wireline (Combined)\n\nThere are "
            "56,334 cable system and wireline outage subscribers out of service in the affected\nareas in Florida. "
            "This is down from 60,300 yesterday.\n\nBroadcast\n")
    assert sw.classify(sw.section(text)) == ("sentence", [("FL", 56334)])


def test_sweep_skips_previous_day_figures():  # fix 2: Ian 2022-09-29
    sw = s28
    sec = ("Cable and wireline companies reported 525,966 subscribers out of service in the disaster area for Hurricane\n"
           "Ian; this includes the loss of telephone, television, and/or Internet services. This is up from 26,716\n"
           "subscribers out of service yesterday.\n")
    assert sw.classify(sec) == ("sentence", [("disaster area", 525966)])


def poppler() -> bool:
    exe = os.environ.get("PDFTOTEXT", "pdftotext")
    try:
        import subprocess
        out = subprocess.run([shutil.which(exe) or exe, "-v"], capture_output=True, text=True)
    except OSError:
        return False
    return "poppler" in (out.stdout + out.stderr).lower()


@pdfs
@pytest.mark.skipif(not s17.MODULE.exists(), reason="the module is not built")
def test_every_stored_report_matches_the_module(tmp_path):
    if not poppler():
        if os.environ.get("PDFTOTEXT_REQUIRED") == "1":
            pytest.fail("the cable sweep needs poppler's pdftotext (set PDFTOTEXT)")
        pytest.skip("the cable sweep needs poppler's pdftotext (set PDFTOTEXT)")
    reports, mism = s28.sweep(tmp_path)
    assert mism.empty, mism.to_string()
    ins = reports[reports.status != "out_of_scope"]
    assert ins.layout.value_counts().to_dict() == {"sentence": 145, "state table": 20, "state list": 9,
                                                    "statement only": 4}


# ---- step 3.1: the layout fields of the inventory (report_layout.py), on the stored PDFs
layout = importlib.import_module("report_layout")


@pdfs
@pytest.mark.parametrize("doc, asof", [("DOC-366601A1", ("12:00 p.m.", "EDT")),  # Laura 2020-09-01: "September1, 2020"
                                       ("DOC-396514A1", ("12:00 p.m.", "EDT")),  # Idalia: "(EDT)"
                                       ("DOC-389077A1", ("12:00 p.m.", "EST"))])  # Nicole
def test_as_of_as_printed(doc, asof):
    assert layout.as_of(w.report_text(doc)) == asof


@pdfs
@pytest.mark.parametrize("doc, backup", [
    ("DOC-366394A1", "MS"),        # Laura 2020-08-25: the first backup-power column, Mississippi's table only
    ("DOC-367454A1", "TX"),        # Delta 2020-10-10
    ("DOC-366908A1", "none"),      # Sally 2020-09-15: none
    ("DOC-346754A1", "none"),      # Irma 2017-09-15: "Glades County Sheriff Back Up" is a PSAP name, not a column
    ("DOC-404487A1", "FL"),        # Debby 2024-08-05: county names without codes under a "Florida" heading
])
def test_backup_column(doc, backup):
    assert layout.backup_column(w.report_text(doc)) == backup


@pdfs
@pytest.mark.parametrize("doc, causes, wording", [("DOC-354510A1", "none", "R2"),        # Michael 2018
                                                  ("DOC-358472A1", "county rows", "R2"),  # Barry 2019
                                                  ("DOC-346381A1", "none", "R1"),         # Harvey 2017
                                                  ("DOC-387679A1", "county rows", "R3"),  # Ian 2022-09-28
                                                  ("DOC-387842A1", "county rows", "R2"),  # Ian 2022-10-03
                                                  ("DOC-346607A1", "none", "none")])      # Irma 2017-09-07
def test_cause_columns_and_wording(doc, causes, wording):
    assert layout.cause_columns(w.report_text(doc)) == causes
    assert layout.cable_wording(w.section(doc, "cable")) == wording


@pytest.mark.skipif(not s17.INVENTORY.exists(), reason="run step 25 first")
def test_inventory_backup_agrees_with_the_panel():
    """Every report and state with a backup-power column in the inventory has backup values in the panel, and the
    reverse (the check of 2026-12-13, kept)."""
    from config import PROCESSED
    inv = pd.read_csv(s17.INVENTORY, dtype=str, keep_default_na=False)
    p = pd.read_parquet(PROCESSED / "panel.parquet", columns=["doc_id", "state", "on_backup_power"])
    codes = importlib.import_module("shared_reports").STATE_CODES
    got = {(d, s) for d, v in zip(inv.doc_id, inv.backup_column) if v != "none" for s in v.split("; ")}
    want = {(d, codes.get(s, s)) for d, s in zip(p[p.on_backup_power.notna()].doc_id, p[p.on_backup_power.notna()].state)}
    assert got == want


# ---- shared reports: the cell-site rule applied to state figures
@pytest.mark.skipif(not s17.OUT.exists(), reason="run step 17 first")
def test_shared_reports_texas_to_nicholas_louisiana_with_ida():
    c = pd.read_csv(s17.OUT, dtype=str, keep_default_na=False)
    shared = c[c.doc_id.isin(["DOC-375778A1", "DOC-375808A1"])]
    assert set(zip(shared.area, shared.storm)) == {("LA", "Ida"), ("TX", "Nicholas")}
    m = pd.read_csv(s17.MODULE, dtype=str, keep_default_na=False)
    la = m[m.doc_id.isin(["DOC-375778A1", "DOC-375808A1"]) & (m.geography == "LA")]
    assert la.shared_report.str.contains("covers counties of both storms").all()


# ---- step 30: the lag's definitions
s30 = importlib.import_module("30_cable_power_lag")


def test_threshold_time_and_censoring():
    assert s30.threshold_time([5, 10, 6, 4], [0, 1, 2, 3], 0.5) == {"days": 2.0, "censored": False}
    assert s30.threshold_time([5, 10, 6, 6], [0, 1, 2, 3], 0.5) == {"days": 2.0, "censored": True}
    r = s30.series_result([1, 10, 4], [10, 4, 1], [0, 1, 2])
    assert r["lag_t50_days"] == 0.0 and not r["lag_censored"]  # cable: 1 day after its peak; power: 1 day after its


@pytest.mark.skipif(not (OUTPUT / "results.json").exists(), reason="run step 30 first")
def test_lag_namespace_is_exploratory_and_complete():
    r = json.loads((OUTPUT / "results.json").read_text(encoding="utf-8"))[s30.KEY]
    assert r["label"] == "Exploratory" and r["n_series"] == len(r["series"])
    for s in r["series"]:
        assert s["reports"] >= 3 and len(s["points"]) == s["reports"]
        assert len({p["doc_id"] for p in s["points"]}) == s["reports"]


# ---- write_chapter reads no build file (5.0.0 CI fix: CI runs these tests before any build exists)
def test_write_chapter_needs_no_build_folder(tmp_path, monkeypatch):
    step10 = importlib.import_module("10_analysis")
    monkeypatch.setattr(step10, "PROCESSED", tmp_path / "no_build" / "processed")  # nothing there
    path = tmp_path / "results.json"
    step10.write_chapter(path, "k", {"storm": "Nicholas", "x": {"value": 1.0}})
    assert json.loads(path.read_text(encoding="utf-8")) == {"k": {"storm": "Nicholas", "x": {"value": 1.0}}}
    step10.write_chapter(path, "k", {"storm": "Nicholas", "x": {"value": 1.0}}, shared=(set(), {"Nicholas"}))
    assert json.loads(path.read_text(encoding="utf-8"))["k"]["x"] == {"value": 1.0, "report_shared_by_storms": True}
