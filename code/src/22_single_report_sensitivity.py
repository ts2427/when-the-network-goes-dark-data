"""Sensitivity only (4.0.0 addendum, Tim, 2026-11-28): storm-counties listed in a single report of their storm.

  python src/22_single_report_sensitivity.py   (step 22; was tools/single_report_sensitivity.py)

The 4.0.0 restored report DOC-366524A1 (Laura, 2020-08-29) adds 102 Virginia counties that no other Laura report
prints, so each is listed once. This recomputes, without changing any published value or results.json:
  - chapter 3: the median across storms of each storm's peak % out (the headline), and the median county peak share
    (chapter 7's county peaks: each storm-county's highest share of sites out);
  - chapter 4: the median times to 50% and 90% restored (point values);
  - chapter 7: the storm-county count, the exposure model's odds ratios and the claim's two wind-zone shares (point values);
  - chapter 8: the main model's hazard ratios, with the SVI quartiles recut on the remaining storm-counties, as the
    chapter's other subset sensitivities do;
for (a) the published panel, (b) without every storm-county listed in a single report of its storm (n_reports_county
= 1) and (c) without the 102 Virginia counties new in 4.0.0 (those of DOC-366524A1 that no other storm lists) and (d) without
all 131 Virginia rows of DOC-366524A1. Writes docs/sensitivity_single_report_counties.csv
and prints the Virginia facts.
"""
import csv
import importlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
a = importlib.import_module("10_analysis")
from config import DOCS_BUILT, OUTPUT, PROCESSED  # noqa: E402

DOC = "DOC-366524A1"
OUT = DOCS_BUILT / "sensitivity_single_report_counties.csv"  # docs/ here; build/docs/ in the data repository
Q4 = "svi_Q4 (most)"


def ch3_median(tp):
    pct = [a.peak_report(a.report_totals(p)).pct_out for _, p in tp.groupby("storm_key")]
    return float(np.median(pct)), len(pct)


def county_peak_median(panel):
    c = a.county_peaks(panel)
    return float(np.median(100 * c.peak_out / c.peak_served)), len(c)


def ch4_medians(tp, storms):
    out = {}
    curves = [a.recovery_curve(tp[tp.storm_key == k]) for k in storms[storms.in_panel].storm_key if k in set(tp.storm_key)]
    curves = [c for c in curves if len(c) > 1]  # storms with a report after the peak, as chapter 4
    for label, thr in (("50", 0.5), ("90", 0.9)):
        t = [a.time_to(c, thr, "restored_share") for c in curves]
        out[label] = a.median_with_censoring([x["value"] if x["value"] is not None else x["censored_at"] for x in t],
                                             [x["censored"] for x in t])
    return out, len(curves)


def ch7(panel):
    c = a.county_peaks(panel)
    fit = a.fit_exposure_model(c)
    g = c.groupby("zone")
    zones = (100 * g.peak_out.sum() / g.peak_served.sum()).to_dict()  # chapter 7's band shares (point values)
    return len(c), {k: float(np.exp(v)) for k, v in fit.params.items() if k != "const"}, zones


def ch8(tp):
    recs = a.waiting_records(tp)
    recs["svi_q"], _ = a.svi_quartiles(recs.svi, "sample")
    fit, info = a.fit_waiting_hazard(a._pp_frame(recs))
    hr = a._hazard_ratios(fit)
    return hr, len(recs), info


def fmt(x, d=2):
    return "no median (censored)" if x is None else f"{x:.{d}f}"


def main():
    panel = pd.read_parquet(PROCESSED / "panel.parquet")
    storms = pd.read_parquet(PROCESSED / "storms.parquet")
    ready = pd.read_parquet(PROCESSED / "panel_analysis_ready.parquet", columns=["storm_key", "fips", "n_reports_county"])
    n = ready.drop_duplicates(["storm_key", "fips"]).set_index(["storm_key", "fips"]).n_reports_county
    counts = panel.groupby(["storm_key", "fips"]).doc_id.nunique()
    assert counts.reindex(n.index).eq(n).all(), "n_reports_county differs from the panel's report count"
    single = counts[counts == 1].index
    key = pd.MultiIndex.from_frame(panel[["storm_key", "fips"]])
    is_va = (panel.doc_id == DOC) & (panel.state == "Virginia")
    # the 102: Virginia counties of DOC-366524A1 that no other storm's report lists (29 others are in earlier storms)
    new = set(panel[is_va].fips) - set(panel[panel.storm_key != panel[is_va].storm_key.iloc[0]].fips)
    assert len(new) == 102, len(new)
    variants = {"published": panel,
                "without storm-counties in a single report": panel[~key.isin(single)],
                "without the 102 Virginia counties new in 4.0.0": panel[~(is_va & panel.fips.isin(new))],
                "without all 131 Virginia rows of DOC-366524A1": panel[~is_va]}

    va = panel[is_va & panel.fips.isin(new)]
    va_keys = pd.MultiIndex.from_frame(va[["storm_key", "fips"]])
    share = va.sites_out / va.sites_served.where(va.sites_served > 0)
    facts = {"virginia_rows": len(va), "virginia_counties": int(va.fips.nunique()),
             "with_any_site_out": int((va.sites_out > 0).sum()), "sites_out_total": int(va.sites_out.sum()),
             "sites_served_total": int(va.sites_served.sum()),
             "at_or_above_5pct": int((share >= a.WAIT_THRESHOLD).sum()),
             "listed_in_one_report": int(va_keys.isin(single).sum()),
             "storm_counties_in_one_report_all_storms": len(single),
             "of_which_laura_virginia": int(pd.Index(single).isin(va_keys).sum()),
             "time_flagged": int((va.time_flag.fillna("") != "").sum())}
    tp_all = a.timed(panel)
    lk = va.storm_key.iloc[0]
    pk = a.peak_report(a.report_totals(tp_all[tp_all.storm_key == lk]))
    facts["laura_peak_report"] = f"{pk.doc_id} ({pk.report_date})"
    print(json.dumps(facts, indent=1, default=str))
    print(va.loc[va.sites_out > 0, ["county", "sites_served", "sites_out"]].to_string(index=False))

    r = json.loads((OUTPUT / "results.json").read_text(encoding="utf-8"))
    rows = []
    for name, p in variants.items():
        tp = a.timed(p)
        m3, n3 = ch3_median(tp)
        mc, nc = county_peak_median(p)
        m4, n4 = ch4_medians(tp, storms)
        n7, or7, z7 = ch7(p)
        hr, n8, info = ch8(tp)
        h = hr[Q4]
        rows += [
            (name, "chapter 3: median storm peak % out (headline)", fmt(m3), f"{n3} storms"),
            (name, "chapter 3/7: median county peak share of sites out (%)", fmt(mc), f"{nc} storm-counties"),
            (name, "chapter 4: median time to 50% restored (days since peak)", fmt(m4["50"], 1), f"{n4} storms"),
            (name, "chapter 4: median time to 90% restored (days since peak)", fmt(m4["90"], 1), f"{n4} storms"),
            (name, "chapter 7: exposure model storm-counties", str(n7), ""),
            *[(name, f"chapter 7: odds ratio {k}", fmt(v), "") for k, v in or7.items()],
            *[(name, f"chapter 7: peak share of sites out, {k} (%)", fmt(z7[k]), "") for k in ("inside 64 kt", "outside 34 kt")],
            (name, "chapter 8: hazard ratio, most vulnerable quartile (main model)",
             f"{fmt(h['value'])} ({fmt(h['ci_low'])} to {fmt(h['ci_high'])})",
             f"{n8} storm-counties at risk; {info['n_intervals']} intervals, {info['n_counties']} counties in the model"),
        ]
    pub = r["chapter_3"]["headlines"]["median_peak_pct_out"]["value"]
    assert fmt(pub) == rows[0][2], (pub, rows[0][2])  # the recomputation reproduces the published headline
    hq = r["chapter_8"]["headlines"]["hazard_ratios"][Q4]
    assert rows[len(rows) // 4 - 1][2].startswith(fmt(hq["value"])), "chapter 8 headline not reproduced"
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["panel", "measure", "value", "sample"])
        w.writerows(rows)
    for x in rows:
        print(" | ".join(x))


if __name__ == "__main__":
    main()
