"""Step 20 (4.0.0, M12 of the pre-release review, 2026-11-28): the pre-registered sensitivity display "separately the
Helene-Milton overlap counties" (analysis plan, Sensitivity displays, item 1), missed and run late (DEVIATIONS.md).

  python src/20_overlap_sensitivity.py

The overlap counties are the FIPS listed in both Helene's and Milton's reports in the panel. Chapters 3, 4, 7 and 8
are rerun with those counties removed from both storms (every other storm unchanged), by the same code as the
published results, and reported beside the published values whatever they show:
  - chapter 3: the median across storms of each storm's peak % out;
  - chapter 4: the median times to 50% and 90% restored (point values, the published censoring rule);
  - chapter 7: the exposure model's storm-county count and odds ratios;
  - chapter 8: the main model's hazard ratios, SVI quartiles recut on the remaining storm-counties.
Writes config.DERIVED/sensitivity_helene_milton_overlap.csv (data/derived/ here; build/derived/ in the data
repository). No published value and no results.json key changes.
"""
import csv
import importlib
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
s22 = importlib.import_module("22_single_report_sensitivity")
from config import DERIVED, PROCESSED  # noqa: E402

OUT = DERIVED / "sensitivity_helene_milton_overlap.csv"
PAIR = ("Helene", "Milton")
Q4 = s22.Q4


def overlap(panel: pd.DataFrame) -> set:
    a, b = (set(panel.loc[panel.storm == s, "fips"]) for s in PAIR)
    return a & b


def rows_for(name: str, p: pd.DataFrame, storms: pd.DataFrame) -> list:
    a = s22.a
    tp = a.timed(p)
    m3, n3 = s22.ch3_median(tp)
    m4, n4 = s22.ch4_medians(tp, storms)
    n7, or7, _ = s22.ch7(p)
    hr, n8, info = s22.ch8(tp)
    fmt = s22.fmt
    return [
        (name, "chapter 3: median storm peak % out (headline)", fmt(m3), f"{n3} storms"),
        *[(name, f"chapter 3: peak % out, {s}", fmt(a.peak_report(a.report_totals(tp[tp.storm == s])).pct_out),
           f"{tp.loc[tp.storm == s, 'fips'].nunique()} counties") for s in PAIR],
        (name, "chapter 4: median time to 50% restored (days since peak)", fmt(m4["50"], 1), f"{n4} storms"),
        (name, "chapter 4: median time to 90% restored (days since peak)", fmt(m4["90"], 1), f"{n4} storms"),
        (name, "chapter 7: exposure model storm-counties", str(n7), ""),
        *[(name, f"chapter 7: odds ratio {k}", fmt(v), "") for k, v in or7.items()],
        *[(name, f"chapter 8: hazard ratio {k} (main model)",
           f"{fmt(h['value'])} ({fmt(h['ci_low'])} to {fmt(h['ci_high'])})",
           f"{n8} storm-counties at risk; {info['n_intervals']} intervals, {info['n_counties']} counties in the model")
          for k, h in hr.items() if k.startswith("svi_")],
    ]


def main():
    panel = pd.read_parquet(PROCESSED / "panel.parquet")
    storms = pd.read_parquet(PROCESSED / "storms.parquet")
    both = overlap(panel)
    milton = panel.loc[panel.storm == PAIR[1], "fips"].nunique()
    drop = panel.storm.isin(PAIR) & panel.fips.isin(both)
    out = rows_for("published", panel, storms) + rows_for(
        f"without the {len(both)} Helene-Milton overlap counties (of Milton's {milton})", panel[~drop], storms)
    DERIVED.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["panel", "measure", "value", "sample"])
        w.writerows(out)
    print(f"overlap counties: {len(both)} of Milton's {milton}; rows removed: {int(drop.sum())}")
    for x in out:
        print(" | ".join(x))


if __name__ == "__main__":
    main()
