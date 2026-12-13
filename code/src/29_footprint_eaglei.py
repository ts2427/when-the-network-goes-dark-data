"""Step 29 (5.0.0, Step 3 of Tim's finishing prompt of 2026-12-13): two new tables for the cable/wireline module.

  python src/29_footprint_eaglei.py

Both are built from the panel (the county rows of each report's cell-site table, keyed by storm as the panel keys them,
so the shared Ida and Nicholas reports give each storm its own counties) and written to
config.MODULES / "wireline_psap" (data/modules/wireline_psap/ here, build/modules/wireline_psap/ in the data repository):

  dirs_footprint_changes.csv       per storm, the counties added and dropped between consecutive reports, with each
                                   report's date and its FCC document (the source of the change)
  eaglei_matched_to_dirs_area.csv  one row per report and storm: EAGLE-I customers out summed over exactly that report's
                                   counties at its as-of time (step 6's match, zero-filled first: EAGLE-I omits zero
                                   rows, so a county with EAGLE-I records but none within 30 minutes counts 0), with
                                   the counties that have no EAGLE-I coverage counted and listed, never filled

New files only. No value of the panel or of results.json is read back into them.
"""
import sys

import pandas as pd

from config import MODULES, PROCESSED
from tables import write_csv

OUT = MODULES / "wireline_psap"
COLS = ["doc_id", "storm_key", "storm", "report_date", "state", "county", "fips", "as_of_utc", "eaglei_match",
        "eaglei_customers_out_zero_filled", "eaglei_coverage_flag", "eaglei_release", "area_includes_out_of_scope",
        "report_shared_by_storms"]


def panel() -> pd.DataFrame:
    p = pd.read_parquet(PROCESSED / "panel.parquet", columns=COLS)
    return p.sort_values(["storm_key", "report_date", "doc_id", "fips"], kind="stable", ignore_index=True)


def footprint(p: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for key, g in p.groupby("storm_key", sort=False):
        reps = g.drop_duplicates("doc_id")[["doc_id", "report_date"]].itertuples(index=False)
        prev = None
        for doc, date in reps:
            here = g[g.doc_id == doc].drop_duplicates("fips").set_index("fips")
            if prev is not None:
                pdoc, pdate, there = prev
                for change, fips in (("added", sorted(set(here.index) - set(there.index))),
                                     ("dropped", sorted(set(there.index) - set(here.index)))):
                    src = here if change == "added" else there
                    rows += [{"storm_key": key, "storm": g.storm.iloc[0], "previous_doc_id": pdoc,
                              "previous_report_date": pdate, "doc_id": doc, "report_date": date, "change": change,
                              "state": src.at[f, "state"], "county": src.at[f, "county"], "fips": f} for f in fips]
            prev = (doc, date, here)
    cols = ["storm_key", "storm", "previous_doc_id", "previous_report_date", "doc_id", "report_date", "change", "state",
            "county", "fips"]
    return pd.DataFrame(rows, columns=cols)


def matched(p: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (key, doc), g in p.groupby(["storm_key", "doc_id"], sort=False):
        release = bool(g.eaglei_release.any())
        nocov = g[g.eaglei_match.isin(["county_not_in_eaglei_window", "no_eaglei_release"])]
        val = g.eaglei_customers_out_zero_filled
        rows.append({"storm_key": key, "storm": g.storm.iloc[0], "doc_id": doc, "report_date": g.report_date.iloc[0],
                     "as_of_utc": g.as_of_utc.iloc[0].isoformat() if pd.notna(g.as_of_utc.iloc[0]) else "",
                     "counties": g.fips.nunique(),
                     "counties_matched": int((g.eaglei_match == "matched").sum()),
                     "counties_zero_filled": int((g.eaglei_match == "no_record_within_30min").sum()),
                     "counties_no_coverage": len(nocov),
                     "counties_low_coverage": int(g.eaglei_coverage_flag.isin(["low_coverage", "coverage_unknown"]).sum()),
                     "customers_out": int(round(val.sum())) if release and val.notna().any() else None,
                     "eaglei_release": release,
                     "no_coverage_fips": "; ".join(sorted(nocov.fips.astype(str))),
                     "area_includes_out_of_scope": bool(g.area_includes_out_of_scope.iloc[0]),
                     "report_shared_by_storms": bool(g.report_shared_by_storms.iloc[0])})
    return pd.DataFrame(rows)


def main() -> int:
    p = panel()
    f, m = footprint(p), matched(p)
    write_csv(f, OUT / "dirs_footprint_changes.csv")
    write_csv(m, OUT / "eaglei_matched_to_dirs_area.csv", counts=["customers_out"])
    print(f"dirs_footprint_changes: {len(f)} rows ({(f.change == 'added').sum()} added, "
          f"{(f.change == 'dropped').sum()} dropped) over {f.storm_key.nunique()} storms; eaglei_matched_to_dirs_area: "
          f"{len(m)} report-storm rows, {m.customers_out.notna().sum()} with an EAGLE-I sum, "
          f"{(m.counties_no_coverage > 0).sum()} with counties not covered")
    return 0


if __name__ == "__main__":
    sys.exit(main())
