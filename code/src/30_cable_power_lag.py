"""Step 30 (5.0.0): cable/wireline and power recovery, the lag. Exploratory. Pre-registered in docs/analysis_plan.md,
addendum of 2026-12-13 (committed on its own, b3601e8, before this step was written or run).

  python src/30_cable_power_lag.py   # writes results.json key v5_0_cable_power_lag (no other key changes)

Series: per storm with an EAGLE-I release and per geography the module table prints (the whole area, or one state),
in report order, never added across geographies and never spliced across the cable wording regimes (R1, R2, R3;
docs/wireline_psap_inventory.csv); a figure of a shared report belongs to the storm it is attributed to. The power
series uses the same reports: EAGLE-I customers out at each report's as-of time, zero-filled, summed over that report's
counties of the storm for the same geography (counties without EAGLE-I coverage left out and counted). A report with
no county rows for the storm (the four Irma reports with only Puerto Rico and USVI rows) has no power value and is left
out of both series (counted). Peak: the maximum (ties: earliest). t50/t90: the first report after the peak at or below
50%/10% of the peak, in days since that series' peak report's as-of time; censored at the series' last report when not
reached. Lag: cable t50 minus power t50. Eligible: 3 or more reports, the peak not the last. Sensitivity: the power
series over the counties present in every report of the series (fixed footprint). No percent out for cable.
"""
import importlib
import sys

import numpy as np
import pandas as pd

from config import DOCS_BUILT, MODULES, OUTPUT, PROCESSED

step10 = importlib.import_module("10_analysis")
KEY = "v5_0_cable_power_lag"
CODES = {"Alabama": "AL", "Arkansas": "AR", "Florida": "FL", "Georgia": "GA", "Louisiana": "LA", "Mississippi": "MS",
         "North Carolina": "NC", "South Carolina": "SC", "Tennessee": "TN", "Texas": "TX", "Virginia": "VA"}
COVERED = ("matched", "no_record_within_30min")
CODE_NAMES = {v: k for k, v in CODES.items()}


def threshold_time(values: list, days: list, share: float) -> dict:
    """Peak, then the first report after it at or below share x peak; days since the peak report."""
    i = int(np.argmax(values))  # ties: the earliest
    peak, t0 = values[i], days[i]
    for v, d in zip(values[i + 1:], days[i + 1:]):
        if v <= share * peak:
            return {"days": round(d - t0, 3), "censored": False}
    return {"days": round(days[-1] - t0, 3), "censored": True}


def series_result(cable: list, power: list, days: list) -> dict:
    out = {}
    for name, vals in (("cable_wireline", cable), ("power", power)):
        i = int(np.argmax(vals))
        out[name] = {"peak": vals[i], "peak_report": i, "t50": threshold_time(vals, days, 0.5),
                     "t90": threshold_time(vals, days, 0.1)}
    c, p = out["cable_wireline"]["t50"], out["power"]["t50"]
    out["lag_t50_days"] = None if c["censored"] or p["censored"] else round(c["days"] - p["days"], 3)
    out["lag_censored"] = bool(c["censored"] or p["censored"])
    return out


def build() -> dict:
    cab = pd.read_csv(MODULES / "wireline_psap" / "cable_wireline.csv", dtype=str, keep_default_na=False)
    inv = pd.read_csv(DOCS_BUILT / "wireline_psap_inventory.csv", dtype=str, keep_default_na=False)
    regime = inv.set_index("doc_id").cable_wording
    p = pd.read_parquet(PROCESSED / "panel.parquet", columns=["doc_id", "storm", "storm_key", "state", "fips",
                                                               "as_of_utc", "eaglei_match", "eaglei_release",
                                                               "eaglei_customers_out_zero_filled"])
    p["code"] = p.state.map(CODES).fillna(p.state)
    keys = p.drop_duplicates("storm").set_index("storm").storm_key
    released = set(p[p.eaglei_release].storm)
    cab = cab[(cab.subscribers_out != "") & cab.storm.isin(released)].copy()
    cab["regime"] = cab.doc_id.map(regime)
    series, skipped = [], []
    for (storm, geo, reg), g in cab.groupby(["storm", "geography", "regime"], sort=False):
        rows = p[(p.storm_key == keys[storm])]
        rows = rows if geo == "disaster area" else rows[rows.code == geo]
        g = g.sort_values(["report_date", "doc_id"])
        reps, left_out = [], []
        for r in g.itertuples():
            cr = rows[rows.doc_id == r.doc_id]
            if cr.empty:
                left_out.append(r.doc_id)
                continue
            cov = cr[cr.eaglei_match.isin(COVERED)]
            reps.append({"doc_id": r.doc_id, "report_date": r.report_date, "as_of": cr.as_of_utc.iloc[0],
                         "cable": int(r.subscribers_out), "power": float(cov.eaglei_customers_out_zero_filled.sum()),
                         "fips": set(cov.fips), "no_coverage": int(len(cr) - len(cov))})
        base = {"storm": storm, "storm_key": keys[storm], "geography": geo, "cable_wording": reg,
                "reports": len(reps), "reports_without_county_rows": left_out}
        if len(reps) < 3:
            skipped.append({**base, "reason": "fewer than 3 reports"})
            continue
        cable = [x["cable"] for x in reps]
        if int(np.argmax(cable)) == len(cable) - 1:
            skipped.append({**base, "reason": "the cable/wireline peak is the last report"})
            continue
        t0 = reps[0]["as_of"]
        days = [(x["as_of"] - t0).total_seconds() / 86400 for x in reps]
        res = series_result(cable, [x["power"] for x in reps], days)
        fixed = set.intersection(*(x["fips"] for x in reps))
        fx = [float(rows[(rows.doc_id == x["doc_id"]) & rows.fips.isin(fixed)]
                    .eaglei_customers_out_zero_filled.fillna(0).sum()) for x in reps]
        sens = series_result(cable, fx, days)
        series.append({**base, "points": [{"doc_id": x["doc_id"], "report_date": x["report_date"], "day": round(d, 3),
                                           "cable_wireline": x["cable"], "power": x["power"]}
                                          for x, d in zip(reps, days)],
                       "counties_without_eaglei_coverage": [x["no_coverage"] for x in reps], **res,
                       "fixed_footprint": {"counties": len(fixed), "power": sens["power"],
                                           "lag_t50_days": sens["lag_t50_days"], "lag_censored": sens["lag_censored"]}})
    lags = [s["lag_t50_days"] for s in series if s["lag_t50_days"] is not None]
    flags = [s["fixed_footprint"]["lag_t50_days"] for s in series if s["fixed_footprint"]["lag_t50_days"] is not None]

    def summ(v):
        return ({"n": len(v), "median": float(np.median(v)), "min": float(min(v)), "max": float(max(v))} if v
                else {"n": 0, "median": None, "min": None, "max": None})
    # sensitivity (Tim's decision, 2026-12-13; not a deviation: the main result above is as pre-registered)
    nonzero = [s for s in series if s["cable_wireline"]["peak"] > 0]
    zero = [f"{s['storm']} ({CODE_NAMES.get(s['geography'], s['geography'])})" for s in series
            if s["cable_wireline"]["peak"] == 0]
    sens = {"label": "Sensitivity: excluding series whose cable figure is zero in every report",
            "excluded": zero, "n_series": len(nonzero),
            "lag_t50_days": summ([s["lag_t50_days"] for s in nonzero if s["lag_t50_days"] is not None]),
            "fixed_footprint_lag_t50_days": summ([s["fixed_footprint"]["lag_t50_days"] for s in nonzero
                                                  if s["fixed_footprint"]["lag_t50_days"] is not None])}
    return {"label": "Exploratory", "plan": "docs/analysis_plan.md, addendum of 2026-12-13 (commit b3601e8)",
            "definition": "lag = days from the cable/wireline peak to its first report at or below 50% of it, minus the "
                          "same for EAGLE-I customers out over the same reports and counties; positive: cable/wireline "
                          "came back later. Associations in time, not causes.",
            "n_series": len(series), "n_series_lag_uncensored": len(lags),
            "lag_t50_days": summ(lags), "fixed_footprint_lag_t50_days": summ(flags),
            "series": series, "not_eligible": skipped, "sensitivity_zero_cable_series_excluded": sens}


def main() -> int:
    res = build()
    step10.write_chapter(OUTPUT / "results.json", KEY, res, shared=step10.shared_only_storms())
    s = res["lag_t50_days"]
    print(f"{KEY}: {res['n_series']} series, {res['n_series_lag_uncensored']} with an uncensored lag; median lag "
          f"{s['median']} days (min {s['min']}, max {s['max']}); {len(res['not_eligible'])} not eligible")
    return 0


if __name__ == "__main__":
    sys.exit(main())
