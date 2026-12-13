"""Step 17 (v3.2.0; rebuilt in 5.0.0): cable and wireline subscribers out of service, per report and area.

Since 5.0.0 this step no longer reads the reports. It builds context/dirs_cable_wireline.csv, kept at its released path
and with its released columns for continuity, from the module's checked extraction,
data/modules/wireline_psap/cable_wireline.csv (step 25, checked by steps 26 and 27), which is the main table. One
source for the figures (Tim's decision, 2026-12-13): before 5.0.0 this step had its own extraction, which missed three
reports' figures (Ida DOC-375778A1 and DOC-375808A1, Zeta DOC-367882A1) and 16 printed previous-day figures; see
ERRATA.md and the CHANGELOG's 5.0.0 corrections.

The released form names are kept: state table -> "code table"; state list -> "name list" where the state names are on
one line and the figures on the next (the inventory's layout note), "colon list" where it prints "State: N";
statement only -> "none" (area "none printed"); sentence -> "sentence". In a report shared by two storms (Ida and
Nicholas, from 2021-09-15) a state's figure takes the storm whose counties it covers, by the cell-site rule
(shared_reports.py): Texas goes to Nicholas; Louisiana, covering counties of both, stays with Ida (the module table's
shared_report column says so). source is "pdf" on every row: the module reads
the report PDFs only. at_least has no column here; it is in the module table. Checks (flagged, never corrected): a
printed previous-day figure against the previous report's figure for the same storm and area, as before. No
allocation to counties; no total is added up from state rows.

  python src/17_cable_wireline.py   # writes processed/dirs_cable_wireline.csv (after steps 25 to 27)
"""
import sys

import pandas as pd

import shared_reports
from config import DOCS_BUILT, MANIFEST, MODULES, PROCESSED
from tables import write_csv

OUT = PROCESSED / "dirs_cable_wireline.csv"
MODULE = MODULES / "wireline_psap" / "cable_wireline.csv"
INVENTORY = DOCS_BUILT / "wireline_psap_inventory.csv"
NAME_LIST_NOTE = "the state names on one line, the figures on the next"
COLS = ["storm_key", "nhc_id", "storm", "doc_id", "report_date", "area", "subscribers_out", "printed", "form",
        "source", "previous_day_printed", "previous_report_value", "previous_day_check", "from_excluded_report"]


def released_form(form: str, doc_notes: str) -> str:
    """The module's form in the released vocabulary."""
    if form == "state list":
        return "name list" if NAME_LIST_NOTE in doc_notes else "colon list"
    return {"state table": "code table", "statement only": "none", "sentence": "sentence"}[form]


def build() -> pd.DataFrame:
    man = pd.read_csv(MANIFEST, dtype=str)
    man = man[man.status != "out_of_scope"]
    storms = pd.read_csv(PROCESSED / "storms.csv", dtype=str)
    excluded = " ".join(storms.excluded_reports.dropna())
    mod = pd.read_csv(MODULE, dtype=str, keep_default_na=False)
    notes = pd.read_csv(INVENTORY, dtype=str, keep_default_na=False).set_index("doc_id").layout_notes
    missing = set(man.doc_id) - set(mod.doc_id)
    if missing:
        sys.exit(f"step 17: the module has no row for {sorted(missing)}; run steps 25 to 27 first")
    rows = []
    for r in mod.itertuples():
        m = man.loc[man.doc_id == r.doc_id].iloc[0]
        a = shared_reports.attribute(r.doc_id, m.storm_name, f"{m.nhc_id}_{m.dirs_activation_date}", m.nhc_id,
                                     r.geography)  # 5.0.0: the shared Ida/Nicholas reports follow the cell-site rule
        rows.append({"storm_key": a["storm_key"], "nhc_id": a["nhc_id"], "storm": a["storm"],
                     "doc_id": r.doc_id, "report_date": r.report_date, "area": r.geography,
                     "subscribers_out": int(r.subscribers_out) if r.subscribers_out else None, "printed": r.printed,
                     "form": released_form(r.form, notes.get(r.doc_id, "")), "source": "pdf",
                     "previous_day_printed": int(r.previous_day_printed) if r.previous_day_printed else None,
                     "from_excluded_report": r.doc_id in excluded})
    d = pd.DataFrame(rows).sort_values(["storm_key", "report_date", "area"], ignore_index=True)
    # previous-day check: the printed figure against the previous report's figure for the same storm and area
    d["previous_report_value"] = None
    d["previous_day_check"] = ""
    for (key, area), g in d.groupby(["storm_key", "area"], sort=False):
        prev_val = g.subscribers_out.shift(1)
        prev_date = g.report_date.shift(1)
        for i, pv, pd_ in zip(g.index, prev_val, prev_date):
            printed = d.at[i, "previous_day_printed"]
            if pd.isna(printed):
                continue
            if pd.isna(pd_):
                d.at[i, "previous_day_check"] = "no previous figure for this area"
                continue
            d.at[i, "previous_report_value"] = pv
            d.at[i, "previous_day_check"] = "match" if not pd.isna(pv) and int(pv) == int(printed) else "mismatch"
    return d[COLS].sort_values(["storm_key", "report_date", "area"], ignore_index=True)


def main():
    d = build()
    write_csv(d, OUT, counts=["subscribers_out", "previous_day_printed", "previous_report_value"])
    print(f"dirs_cable_wireline: {len(d)} rows, {d.doc_id.nunique()} reports, "
          f"{(d.area == 'none printed').sum()} reports with no figure; previous-day checks: "
          f"{d.previous_day_check.value_counts().to_dict()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
