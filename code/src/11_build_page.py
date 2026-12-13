"""Step 11: build the web page from output/results.json, in the threshold-site demos convention.

Writes (into the threshold-site repo that contains this project):
* content/analysis/when-the-network-goes-dark.md (published: draft: false, 2026-11-23), laid out like the
  retention playbook: numbered chapters, each claim -> exhibit -> what it means; then methods, data and licenses;
  sources. The demonstration tag comes from the site's analysis template.
* content/data/hurricane-*.csv: one CSV per figure. Each is re-read and checked value by value against
  results.json; a figure is marked verified: true only if every value matches (the site build refuses an
  unverified figure on a published page).
* static/data/hurricane-dirs-county-day.csv: the cleaned county-report panel (CC BY 4.0), DIRS fields only.
* demos/hurricane_resilience/README.md: a pointer to the public data repository and its DOIs, which replaced the
  code snapshot (Phase C). write_pointer() refuses to publish if any report failed validation; the validation tables
  are published in the data repository (data/analysis/validation/).
Every number on the page is generated here from results.json and the project's CSVs; none is typed in.
"""
import importlib
import csv
import json
import re
import shutil
from pathlib import Path

import pandas as pd

import why_layer as why_text

from config import DOCS, DOWNLOADS_LOG, MODULES, OPENFEMA_DISCLAIMER, OUTPUT, PROCESSED, RAW, ROOT

SITE = ROOT.parent
SNAPSHOT = SITE / "demos" / "hurricane_resilience"
SLUG = "when-the-network-goes-dark"
PAGE = SITE / "content" / "analysis" / f"{SLUG}.md"
FIG_DIR = SITE / "content" / "data"
PANEL_PUBLIC = SITE / "static" / "data" / "hurricane-dirs-county-day.csv"
LOOKUP_JSON = SITE / "static" / "data" / "hurricane-county-lookup.json"  # v2-4: generated from the published panel
MAP_TOPO = SITE / "static" / "data" / "hurricane-counties.topo.json"     # v2-6: county shapes (TopoJSON)
MAP_JSON = SITE / "static" / "data" / "hurricane-map.json"               # v2-6: generated from the published panel
STUDY_FIPS = ("48", "22", "28", "01", "12", "13", "45", "37", "47", "51")
MAP_TOLERANCE_DEG = 0.02
TOPO_QUANT = 10_000
MAP_SCALE = "steps"  # Tim's choice, 2026-11-23 (option B), from the panel's overall distribution
MAP_SCALE_TEXT = {"cap50": "the same fixed scale for every storm, from 0% to 50% and above",
                  "steps": "fixed steps for every storm: 0%, under 5%, 5–15%, 15–30%, 30–50% and 50% or more"}
DATE = "2026-11-22"
# Release mechanics (round 2, 2026-11-28, replacing the reserved-DOI plan): Zenodo's GitHub integration mints the
# version DOI only when the release is published, so nothing archived needs it. The page and every archived file cite
# the concept DOI with "version 4.0.0"; the version DOI, once minted, is set in the site (site.yaml:
# hurricane_version_doi), whose build adds it to the page (VERSION_DOI_TOKEN). Releasing never needs a commit to the
# data repository after the tag (docs/update_procedure.md).
RELEASE_DATE_4_0_0 = "2026-11-28"  # the release day (Tim, 2026-11-28); the page's "Published" date
# 4.0.1 (presentation only): the release day (Tim, 2026-12-02); it drives "Last updated" only, never "Published"
RELEASE_DATE_4_0_1 = "2026-12-02"
# 5.0.0 (major: the cable-table corrections and the peak cable figure, with the wireline/PSAP module and the queued
# fixes): a placeholder, reset to the release day at step 0 of the
# release procedure; it drives "Last updated" only, never "Published"
RELEASE_DATE_5_0_0 = "2026-12-02"
UPDATED = RELEASE_DATE_5_0_0  # the page's "Last updated" date
VERSION_DOI_TOKEN = "@@VERSIONDOI@@"  # the site build replaces it with the version DOI's sentence, or removes it
DRAFT = False  # published 2026-11-23 (Tim's decision); the site build's guards apply to a published page
WORK_YAML = SITE / "content" / "work.yaml"
WORK_URL = f"/analysis/{SLUG}/"
# Public data repository and its Zenodo archive (DOIs read from the Zenodo records): v2.0.0 is record 24477811,
# archiving tag v2.0.0 = commit f587207; v2.1.0 is record 24480432, tag v2.1.0 = commit 0311a8b (2026-11-23);
# v3.0.0 is record 24514963, tag v3.0.0 = commit 7d54a2b (2026-11-24); concept record 24477809 resolves to the latest.
DATA_REPO = "https://github.com/ts2427/when-the-network-goes-dark-data"
DATA_VERSION = "5.0.0"
CONTEXT_VERSION = "3.2.0"  # the version that added the context tables (CHANGELOG [3.2.0])
REPO_URL = f"{DATA_REPO}/tree/v{DATA_VERSION}"  # the files that produced the numbers on this page
CONCEPT_DOI = "10.5281/zenodo.24477809"  # every version; resolves to the latest
# Every archived version and its DOI, each read from its Zenodo record. Add a version only after its release.
VERSION_DOIS = {"2.0.0": "10.5281/zenodo.24477811", "2.1.0": "10.5281/zenodo.24480432",
                "3.0.0": "10.5281/zenodo.24514963", "3.1.0": "10.5281/zenodo.24534469",
                "3.1.1": "10.5281/zenodo.24537335", "3.2.0": "10.5281/zenodo.24542647",
                "3.2.1": "10.5281/zenodo.24595378"}  # 4.0.0's is minted at release and set in the site, never here
VERSION_DOI = VERSION_DOIS.get(DATA_VERSION)  # None for 4.0.0: the page cites the concept DOI with the version
# The archive's zip has a URL only once its Zenodo record exists; the page's own CSV stays the dataset's download.
ZENODO_FILE = None
DATASET_TITLE = ("When the Network Goes Dark: Gulf Coast cell-site outages in hurricanes, 2017-2026 (data and code)")
TOLERANCE = 0.051  # figure values are rounded to one decimal
# Methods note, v2.2.0 (docs/decisions.md, 2026-11-24): wording only; no interval changes.
BOOTSTRAP_CAPTION = ("Intervals from the county bootstrap treat counties within a storm as independent, so they may be "
                     "somewhat narrow.")
BOOTSTRAP_READING = ("Intervals marked county bootstrap treat counties hit by the same storm as independent, so they "
                     "may be somewhat narrow.")
BOOTSTRAP_METHODS = (
    "The county bootstrap (chapters 3 to 6 within each storm; chapters 8 and 13 across storm-counties) resamples "
    "counties as if they were independent. Counties hit by the same storm share its wind, flooding, power grid and "
    "networks, so their outcomes are correlated, and these intervals may be somewhat narrow. The storm bootstrap "
    "(medians and pooled shares across storms, chapter 7's zone shares, chapter 12) resamples whole storms, and the "
    "models in chapters 7, 8 and 13 use storm- or county-clustered intervals. This is a note on the method, not a "
    "change to any result.")
EAGLEI_DOIS = ["10.1038/s41597-024-03095-5", "10.6084/m9.figshare.24237376", "10.13139/ORNLNCCS/3012826"]


# ---------------------------------------------------------------- formatting --

def f1(x, d=1):
    return "–" if x is None else f"{x:,.{d}f}".replace("-", "−")


def n0(x):
    """Whole number, rounding halves up (1,474.5 -> 1,475)."""
    import math
    return "–" if x is None else f"{int(math.floor(x + 0.5)):,}"


PERIOD_LABELS = {"P0": "neither rule (DIRS activated before May 1, 2024)",
                 "P1": "MDRI in force, DIRS voluntary (May 1, 2024 to February 19, 2025)",
                 "P2": "MDRI and mandatory DIRS (February 20, 2025 to June 29, 2026)",
                 "P3": "MDRI and mandatory DIRS, with FCC 26-34's exemption for providers without their own facilities and "
                       "the end of the final report in force from June 30, 2026; its revised reporting list is delayed "
                       "indefinitely"}
READABLE = [("t90_best", "time to 90% (leaving counties restored)"), ("t90", "time to 90% (leaving counties still out)"),
            ("t50", "time to 50%"), ("days_peak_to_last", "days from peak to last report"),
            ("still_out_share_at_last", "share still out at the last report"), ("max_wind_kt", "strongest wind"),
            ("peak_pct_out", "peak % out")]


def readable(text: str) -> str:
    for a, b in READABLE:
        text = text.replace(a, b)
    return text


SVI_URL = "https://www.atsdr.cdc.gov/placeandhealth/svi/data_documentation_download.html"  # in CDC's own citation
CENSUS_API_NOTICE = "This product uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau."


def svi_access() -> str:
    d = pd.read_csv(DOWNLOADS_LOG, dtype=str, keep_default_na=False)
    w = pd.to_datetime(d[d.path.str.startswith("data/raw/svi/")].when, utc=True).min().tz_convert("America/New_York")
    return f"{w:%B} {w.day}, {w.year}"


def fema_access() -> str:
    d = pd.read_csv(DOWNLOADS_LOG, dtype=str, keep_default_na=False)
    w = pd.to_datetime(d[d.kind == "openfema"].when, utc=True)
    e = w.min().tz_convert("America/New_York")
    hour = e.hour % 12 or 12
    return (f"{w.min():%Y-%m-%d %H:%M:%S}–{w.max():%H:%M:%S} UTC ({e:%B} {e.day}, {e.year}, {hour}:{e.minute:02d} "
            f"{'a.m.' if e.hour < 12 else 'p.m.'} Eastern)")


def boundary_download() -> dict:
    d = pd.read_csv(DOWNLOADS_LOG, dtype=str, keep_default_na=False)
    row = d[d.kind == "census_cartographic_boundary"].iloc[0]
    return {"url": row.url, "when": row.when[:10]}


def ci(rec, d=1, unit=""):
    lo, hi = rec.get("ci_low"), rec.get("ci_high")
    u = f" {unit}" if unit else ""
    if hi is None and lo is not None:  # a time whose upper limit censoring leaves open
        return f"from {f1(lo, d)}{u}, with no upper limit identified because of censoring"
    return f"{f1(lo, d)} to {f1(hi, d)}{u}"


def fdays(x):
    """Days at their stated precision, one decimal, dropping a trailing .0 (7.000000000000001 -> 7, 2.5 -> 2.5,
    1.958 -> 2)."""
    if x is None:
        return "–"
    v = round(float(x), 1)
    return f1(v, 0) if v == round(v) else f1(v, 1)


STATUS_LABELS = {"pass": "passed", "known_fcc_inconsistency": "known FCC inconsistency", "flagged": "flagged",
                 "excluded": "excluded", "fail": "failed"}


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def doi(x):
    return f"[doi:{x}](https://doi.org/{x})"


def days(t, cens, at):
    return f"not reached by day {f1(at, 0)}" if cens else f1(t, 0)


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


# ---------------------------------------------------------------- validation --

# ---------------------------------------------------------------- figures --

def figure_rows(r: dict) -> dict:
    """Each figure's rows, taken straight from results.json."""
    c2, c3, c4, c5, c6, c7, c8 = (r[f"chapter_{i}"] for i in (2, 3, 4, 5, 6, 7, 8))
    isaias = [{"county": f"{x['county']}, {abbr(x['state'])}", "peak_pct_out": round(x["peak_pct_out"], 1)}
              for x in c2["county_peaks"][:15]]
    peaks = [{"storm": s["storm"], "peak_pct_out": round(s["peak_pct_out"]["value"], 1),
              "ci95_low": round(s["peak_pct_out"]["ci_low"], 1), "ci95_high": round(s["peak_pct_out"]["ci_high"], 1)}
             for s in c3["storms"]]
    restored = [{"storm": s["storm"], "restored_pct_counties_stay_out": round(100 * s["curve"][-1]["restored_share"], 1),
                 "low": round(100 * s["curve"][-1]["restored_share"], 1),
                 "restored_pct_counties_restored": round(100 * s["curve"][-1]["restored_share_best"], 1)}
                for s in c4["storms"] if s["n_reports_after_peak"] > 0]
    pooled = c5["headlines"]["pooled_all_storms"]
    causes = [{"cause": k.capitalize() if k != "overattributed" else "Over-attributed (beside, not netted)",
               "pct_of_sites_out": round(pooled[k]["value"], 1)}
              for k in ("power", "transport", "damage", "unattributed", "overattributed")]
    lags = [{"hours_before_report": lag.split("_")[1], "median_rank_correlation": round(v["pct_sites_out"]["value"], 2)}
            for lag, v in c6["headlines"]["median_by_lag"].items()]
    zone = [{"wind_zone": k, "peak_pct_out": round(v["value"], 1)} for k, v in c7["by_wind_zone"].items()]
    dist = [{"distance_to_track": k, "peak_pct_out": round(v["value"], 1)} for k, v in c7["by_distance_band"].items()]
    wait = [{"svi_quartile": q, "median_days": round(v["median_days_since_landfall"]["value"], 1),
             "ci95_low": round(v["median_days_since_landfall"]["ci_low"], 1),
             "ci95_high": round(v["median_days_since_landfall"]["ci_high"], 1)}
            for q, v in c8["headlines"]["raw_by_quartile"].items()]
    period = {s["storm"]: s["rule_period"] for s in c3["storms"]}
    curves = []
    for s in c4["storms"]:
        if s["n_reports_after_peak"] == 0:
            continue
        for pt in s["curve"]:
            curves.append({"storm": s["storm"], "period": period[s["storm"]], "day": round(pt["days_since_peak"], 2),
                           "series": "stay_out", "pct": round(100 * pt["restored_share"], 1),
                           "lo": round(100 * pt["ci_low"], 1), "hi": round(100 * pt["ci_high"], 1)})
        for pt in s["curve"]:
            curves.append({"storm": s["storm"], "period": period[s["storm"]], "day": round(pt["days_since_peak"], 2),
                           "series": "restored", "pct": round(100 * pt["restored_share_best"], 1), "lo": "", "hi": ""})
    flags = time_flags(r)
    heat = []
    for s in c3["storms"]:
        seen = set()
        for t in r["chapter_1"]["coverage_by_report"][s["storm"]]:
            day = calendar_day(s, t["report_date"])
            if day in seen:
                raise ValueError(f"{s['storm']}: two reports fall on day {day}")
            seen.add(day)
            heat.append({"storm": s["storm"], "period": period[s["storm"]], "day": day, "pct_out": round(t["pct_out"], 1),
                         "flag": flags.get(t["doc_id"], "")})
        for x in excluded_days(r)[s["storm"]]:  # an FCC report exists but is excluded: drawn crossed, value blank
            if x["day"] in seen:
                raise ValueError(f"{s['storm']}: an excluded report falls on a used report's day {x['day']}")
            seen.add(x["day"])
            heat.append({"storm": s["storm"], "period": period[s["storm"]], "day": x["day"], "pct_out": "", "flag": ""})
    overlay = []
    for s in c3["storms"]:
        for t in c6["overlay"].get(s["storm"], []):
            if t["doc_id"] in flags:  # time-flagged: kept off the storm's timeline
                continue
            overlay.append({"storm": s["storm"], "period": period[s["storm"]], "day": round(t["days_since_landfall"], 2),
                            "series": "sites", "pct": round(t["pct_sites_out"], 1), "counties": t["n_counties"]})
            overlay.append({"storm": s["storm"], "period": period[s["storm"]], "day": round(t["days_since_landfall"], 2),
                            "series": "power", "pct": round(t["pct_customers_out"], 1), "counties": t["n_counties"]})
    calib = [{"decile": d["bin"], "mean_predicted_pct": round(d["mean_predicted_pct"], 1),
              "observed_pct": round(d["observed_pct"], 1), "storm_counties": d["n"]}
             for d in c7["headlines"]["calibration_held_out"]["deciles"]]
    return {"hurricane-isaias-counties.csv": isaias, "hurricane-peaks.csv": peaks, "hurricane-restored.csv": restored,
            "hurricane-recovery-curves.csv": curves, "hurricane-coverage-heatmap.csv": heat,
            "hurricane-power-overlay.csv": overlay, "hurricane-calibration.csv": calib,
            "hurricane-isaias-map.csv": isaias_map_rows(c2),
            "hurricane-causes.csv": causes, "hurricane-power-lags.csv": lags, "hurricane-wind-zone.csv": zone,
            "hurricane-distance.csv": dist, "hurricane-svi-wait.csv": wait,
            "hurricane-cable-power.csv": cable_power_rows(r)}


def series_label(s: dict, all_series: list) -> str:
    """A panel label: the storm, with the state where the series is one state's, and the wording regime where the
    storm has series in two regimes (Ian)."""
    label = s["storm"] + ("" if s["geography"] == "disaster area" else f" ({s['geography']})")
    same = [x for x in all_series if x["storm"] == s["storm"] and x["geography"] == s["geography"]]
    return label + (f", {s['cable_wording']}" if len(same) > 1 else "")


def cable_power_rows(r: dict) -> list:
    """5.0.0, Explore (Exploratory, pre-registered 2026-12-13): each lag series' cable/wireline subscribers out and
    EAGLE-I customers out over the same reports and counties, each as a percent of its own peak. No percent out for
    cable: the reports print no denominator."""
    out, s_all = [], r["v5_0_cable_power_lag"]["series"]
    for s in s_all:
        label = series_label(s, s_all)
        for name, key in (("cable", "cable_wireline"), ("power", "power")):
            peak = s[key]["peak"]
            for pt in s["points"]:
                out.append({"series_id": label, "storm": s["storm"], "geography": s["geography"],
                            "day": round(pt["day"], 2), "series": name,
                            "pct_of_peak": round(100 * pt[key] / peak, 1) if peak else 0.0,
                            "report_date": pt["report_date"]})
    return out


def outlined_cell_text(r: dict, short: bool = False) -> str:
    """Caption / description text for time-flagged cells (the coverage chart's one exception to the timeline rule)."""
    xs = r["chapter_1"].get("time_flagged_reports", [])
    if not xs:
        return ""
    if short:
        return " ".join(f"the outlined cell, {x['storm']} day {calendar_day_of(r, x)}, is the combined Marco–Laura "
                        f"report, before Laura's winds arrived; " for x in xs)
    return " ".join(f"Outlined cell: {x['storm']}'s report of {x['report_date']}, the combined Marco–Laura report, "
                    f"before Laura's winds arrived (shown here as the one exception to keeping it off Laura's timeline; "
                    f"see Laura's note in chapter 2). " for x in xs)  # page numbering of 2026-11-25


def calendar_day_of(r: dict, x: dict) -> int:
    st = next(s for s in r["chapter_3"]["storms"] if s["storm"] == x["storm"])
    return calendar_day(st, x["report_date"])


def time_flags(r: dict) -> dict:
    """doc_id -> time flag, for reports kept out of anything that places them on the storm's timeline."""
    return {x["doc_id"]: x["flag"] for x in r["chapter_1"].get("time_flagged_reports", [])}


def calendar_day(storm: dict, report_date: str) -> int:
    """A report's calendar day since day 0: report date minus day 0's date in Eastern time."""
    origin = pd.Timestamp(storm["landfall_utc"]).tz_convert("America/New_York").date()
    return (pd.Timestamp(report_date).date() - origin).days


def excluded_days(r: dict) -> dict:
    """Per storm, the calendar days of its excluded FCC reports."""
    out = {s["storm"]: [] for s in r["chapter_3"]["storms"]}
    by_name = {s["storm"]: s for s in r["chapter_3"]["storms"]}
    for e in r["chapter_1"]["excluded_reports"]:
        if e["storm_name"] in by_name:
            out[e["storm_name"]].append({"doc_id": e["doc_id"], "report_date": e["report_date"],
                                         "day": calendar_day(by_name[e["storm_name"]], e["report_date"])})
    return out


def peak_headline_footnote(r: dict) -> tuple[str, str]:
    """(marker, footnote) when the report holding the largest peak prints a headline share that disagrees with its
    own table (4.0.0, Tim's item 18: Helene, Sep 28, 2024). Every figure is read here: the headline sentence from the
    report's own text, the table's sum from the published panel."""
    lc = r["chapter_3"]["headlines"]["largest_peak_sites_out"]
    storm = next(s for s in r["chapter_3"]["storms"] if s["storm"] == lc["storm"])
    doc = storm["peak_doc_id"]
    v = pd.read_csv(OUTPUT / "validation_dirs.csv", dtype=str, keep_default_na=False).set_index("doc_id").loc[doc]
    if not v.stated_pct_out or abs(float(v.stated_pct_out) - float(v.computed_pct_out)) <= 0.2:
        return "", ""
    raw = (RAW / "dirs" / f"{doc}.txt").read_bytes()
    text = " ".join((raw.decode("utf-16") if b"\x00" in raw[:400] else raw.decode("utf-8", "replace")).split())
    m = re.search(r"(\d+(?:\.\d+)?)% \(up from (\d+(?:\.\d+)?)% yesterday\) of the cell sites", text)
    if not m or abs(float(m.group(1)) - float(v.stated_pct_out)) > 1e-9:
        raise ValueError(f"{doc}: the headline sentence was not found as checked on 2026-11-27")
    p = pd.read_csv(PROCESSED / "dirs_county_day.csv", usecols=["doc_id", "sites_served", "sites_out"])
    t = p[p.doc_id == doc]
    out, served = int(t.sites_out.sum()), int(t.sites_served.sum())
    date = storm["peak_report_date"]
    return "[^peak-headline]", (
        f"[^peak-headline]: The FCC's own text in that report ({lc['storm']}, {date}, {doc}) says "
        f"\"{m.group(1)}% (up from {m.group(2)}% yesterday)\" of cell sites were out, while its table gives "
        f"{f1(100 * out / served)}% ({n0(out)} of {n0(served)}). The page uses the table, as for every report; the "
        "report is flagged as a headline mismatch (methods).")


def excluded_days_text(r: dict) -> str:
    """The excluded reports' days, by storm; empty when none is excluded (4.0.0)."""
    parts = []
    for storm, xs in excluded_days(r).items():
        if xs:
            d = sorted(x["day"] for x in xs)
            span = f"day {d[0]}" if len(d) == 1 else (f"days {d[0]}–{d[-1]}" if d == list(range(d[0], d[-1] + 1))
                                                      else "days " + _and([str(v) for v in d]))
            parts.append(f"{storm} {span}")
    return _and(parts) if parts else ""


def _verb(measure: dict, one: str, many: str) -> str:
    """Agreement with "N of M reports": singular when N is 1."""
    return one if measure["count"] == 1 else many


def _status_label(key: str, n: int) -> str:
    label = STATUS_LABELS.get(key, key.replace("_", " "))
    return label.replace("inconsistency", "inconsistencies") if n != 1 else label


def _and(items: list) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def overlay_notes(r: dict) -> dict:
    """Which storms' matched county set narrows by more than half, and which reports have no power match."""
    narrow, missing = [], []
    flags = time_flags(r)
    for s in r["chapter_3"]["storms"]:
        o = [t for t in r["chapter_6"]["overlay"].get(s["storm"], []) if t["doc_id"] not in flags]
        if not o:
            continue
        first, last = o[0]["n_counties"], o[-1]["n_counties"]
        if last < first / 2:
            narrow.append(f"{s['storm']} {first} to {last}")
        gap = len([t for t in r["chapter_1"]["coverage_by_report"][s["storm"]] if t["doc_id"] not in flags]) - len(o)
        if gap:
            missing.append(f"{'one' if gap == 1 else gap} of {s['storm']}'s reports")
    return {"narrow": narrow, "missing": missing}


BOUNDARIES = RAW / "census" / "cb_2022_us_county_500k.zip"  # Census cartographic boundary, 2022
MAP_STATES = ("01", "12", "13", "28")  # AL, FL, GA, MS
MAP_MARGIN_DEG = 0.4
MAP_WIDTH = 720
MAP_SIMPLIFY_DEG = 0.004


def isaias_map_rows(c2: dict) -> list:
    """Counties around Isaias's reporting area as projected SVG paths, with each reporting county's peak share from
    results.json (blank where it was not in a report), and the best-track points from results.json."""
    import geopandas as gpd
    import numpy as np
    g = gpd.read_file(f"zip://{BOUNDARIES.as_posix()}")
    g = g[g.STATEFP.isin(MAP_STATES)]
    peaks = {x["fips"]: x for x in c2["county_peaks"]}
    area = g[g.GEOID.isin(peaks)]
    minx, miny, maxx, maxy = area.total_bounds
    minx, miny, maxx, maxy = minx - MAP_MARGIN_DEG, miny - MAP_MARGIN_DEG, maxx + MAP_MARGIN_DEG, maxy + MAP_MARGIN_DEG
    g = g.cx[minx:maxx, miny:maxy]
    k = np.cos(np.radians((miny + maxy) / 2))
    scale = MAP_WIDTH / ((maxx - minx) * k)

    def xy(lon, lat):
        return (lon - minx) * k * scale, (maxy - lat) * scale

    def ring(coords):
        pts = [xy(lon, lat) for lon, lat in coords]
        return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"
    rows = []
    for r in g.sort_values("GEOID").itertuples():
        geom = r.geometry.simplify(MAP_SIMPLIFY_DEG, preserve_topology=True)
        polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
        d = " ".join(ring(pl.exterior.coords) + "".join(" " + ring(h.coords) for h in pl.interiors) for pl in polys)
        hit = peaks.get(r.GEOID)
        rows.append({"kind": "area", "fips": r.GEOID, "county": f"{r.NAME}, {r.STUSPS}",
                     "peak_pct_out": round(hit["peak_pct_out"], 1) if hit else "", "d": d,
                     "lat": "", "lon": "", "x": "", "y": ""})
    for t in c2["track"]:  # every best-track point; the chart clips the line to the map frame
        x, y = xy(t["lon"], t["lat"])
        rows.append({"kind": "track", "fips": "", "county": "", "peak_pct_out": "", "d": "",
                     "lat": t["lat"], "lon": t["lon"], "x": round(x, 1), "y": round(y, 1)})
    return rows


def map_height(rows: list) -> int:
    ys = [float(n) for r in rows if r["kind"] == "area" for n in re.findall(r"-?\d+\.\d", r["d"])[1::2]]
    return int(max(ys)) + 10


STATE_ABBR = {"Alabama": "AL", "Florida": "FL", "Georgia": "GA", "Louisiana": "LA", "Mississippi": "MS",
              "North Carolina": "NC", "South Carolina": "SC", "Tennessee": "TN", "Texas": "TX", "Virginia": "VA"}


def abbr(state):
    return STATE_ABBR.get(state, state)


def write_figure_csvs(rows: dict, folder: Path = FIG_DIR) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in rows.items():
        pd.DataFrame(data).to_csv(folder / name, index=False, lineterminator="\n")


def verify_figure_csvs(rows: dict, folder: Path = FIG_DIR) -> dict:
    """Re-read each written CSV and compare every value with the rows taken from results.json."""
    out = {}
    for name, expected in rows.items():
        got = pd.read_csv(folder / name, dtype=str, keep_default_na=False).to_dict("records")
        ok = len(got) == len(expected)
        for g, e in zip(got, expected):
            for k, v in e.items():
                if k == "d":
                    ok &= g[k] == v  # projected shape from the Census boundary file, not a value
                elif isinstance(v, (int, float)):
                    ok &= abs(float(g[k]) - float(v)) <= TOLERANCE
                else:
                    ok &= g[k] == str(v)
        out[name] = bool(ok)
    return out


def figures_front_matter(verified: dict, r: dict) -> list:
    rows_all = figure_rows(r)
    rows_map = rows_all["hurricane-isaias-map.csv"]
    overlay_max = 10 * -(-max(x["pct"] for x in rows_all["hurricane-power-overlay.csv"]) // 10)  # next 10 above the data
    n_isaias = len(figure_rows(r)["hurricane-isaias-counties.csv"])
    n_causes = r["chapter_5"]["headlines"]["pooled_all_storms"]["power"]["n"]
    n_power = r["chapter_6"]["headlines"]["comovement_at_as_of_time"]["n"]
    left_out = r["chapter_4"]["headlines"]["storms_left_out_of_time_summaries"]
    not_shown = " ".join(f"{x['note']} Not shown." for x in left_out)
    neg = sorted({x["storm"] for x in rows_all["hurricane-recovery-curves.csv"] if x["lo"] != "" and x["lo"] < 0})
    neg_note = (f" Where the band's lower end falls below 0% ({_and(neg)}: resampled counties with more sites out than "
                f"at the peak), it is drawn from 0; the data table gives the values." if neg else "")
    ov = overlay_notes(r)
    ov_note = (f" The matched counties narrow as the FCC's reporting area shrinks ({'; '.join(ov['narrow'])} counties, "
               f"first to last report), so late values describe only the counties still reported." if ov["narrow"] else "")
    ov_missing = (f" Reports with no power match are left out: {_and(ov['missing'])} (its Sep 1, 2020 report, which "
                  f"prints no as-of time)." if ov["missing"] else "")
    def fig(fid, ftype, data, x, y, title, caption, source, **extra):
        return {"id": fid, "type": ftype, "data": data, "x": x, "y": y, "title": title, "caption": caption,
                "source": source, "source_url": "", "data_public": True, "verified": verified[data], **extra}
    dirs = "FCC DIRS Communications Status Reports."
    return [
        fig("fig-isaias", "bar", "hurricane-isaias-counties.csv", "county", "peak_pct_out",
            f"Isaias: the {n_isaias} counties with the highest peak share of sites out",
            f"Each county's highest share of cell sites out across Isaias's reports, percent; the {n_isaias} highest.", dirs),
        fig("fig-peaks", "interval", "hurricane-peaks.csv", "storm", "peak_pct_out",
            "Peak share of cell sites out, by storm",
            "Share of sites served that were out in each storm's report with the most sites out, percent, with 95% "
            "county-resampling ranges (a county bootstrap of the printed total). Storms in date order. " + BOOTSTRAP_CAPTION, dirs, lo="ci95_low",
            hi="ci95_high",
            vertical_labels=True),
        fig("fig-restored", "interval", "hurricane-restored.csv", "storm", "restored_pct_counties_stay_out",
            "How much was back by each storm's last report, under both bounds",
            "Share of the sites out at the peak that were back by the storm's last report, percent. The dot and lower "
            "end: counties that leave the reports keep their last reported outages. Upper end: they are counted as "
            f"restored. {not_shown}", dirs, lo="low",
            hi="restored_pct_counties_restored", vertical_labels=True),
        fig("fig-causes", "bar", "hurricane-causes.csv", "cause", "pct_of_sites_out",
            "Lost power at the site is the largest cause the FCC records",
            f"Shares of cell sites out, pooled over {n_causes} storms with cause columns, percent. Over-attribution is shown "
            "beside the others and never netted against unattributed sites.", dirs),
        fig("fig-power", "column", "hurricane-power-lags.csv", "hours_before_report", "median_rank_correlation",
            "Cell outages line up with power outages up to about 12 hours earlier",
            f"Median across {n_power} storms of the within-storm rank correlation between % of customers (meters) without "
            "power and % of cell sites out, by how many hours before the report the power value is taken.",
            "FCC DIRS; ORNL/DOE EAGLE-I."),
        fig("fig-zone", "bar", "hurricane-wind-zone.csv", "wind_zone", "peak_pct_out",
            "Peak share of cell sites out, by wind zone",
            "Sum of county peak sites out over sum of sites served, percent, by the strongest wind radius the county "
            "fell inside.", "FCC DIRS; NHC HURDAT2 and GIS best track."),
        fig("fig-distance", "bar", "hurricane-distance.csv", "distance_to_track", "peak_pct_out",
            "Peak share of cell sites out, by distance to the track",
            "Sum of county peak sites out over sum of sites served, percent, by distance from the county's internal "
            "point to the storm track.", "FCC DIRS; NHC HURDAT2 and GIS best track; Census Gazetteer."),
        fig("fig-coverage", "heatmap", "hurricane-coverage-heatmap.csv", "day", "pct_out",
            "Every storm's reports, day by day",
            "Each row is a storm, in date order; each cell is one FCC report, by calendar days since the storm's 34-knot "
            "winds first reached a study-state county (day 0; see the methods), shaded by the share of sites served that were out. Blank cells: no FCC report that day. "
            + (f"Crossed cells: an FCC report that exists but is excluded ({excluded_days_text(r)}; listed in the "
               "methods). " if excluded_days_text(r) else "No report is excluded. ") +
            f"{outlined_cell_text(r)}"
            "Rule periods are marked at the right. Late dark cells can reflect a reporting area narrowed to a few "
            "hard-hit counties (Laura).",
            dirs, row="storm", col="day", value="pct_out", group="period", legend_label="% of sites out",
            flag="flag", flag_label="combined Marco–Laura report, before Laura's winds arrived",
            x_label="Days since 34-kt winds arrived", blank_label="no report",
            description="A grid of storms by days since their 34-knot winds arrived. Darker cells mean a larger share of cell sites out in "
                        f"that day's report; {outlined_cell_text(r, short=True)}"
                        "rows end where the FCC's reports for that storm end."),
        fig("fig-isaias-map", "map", "hurricane-isaias-map.csv", "county", "peak_pct_out",
            "Isaias: peak share of cell sites out by county, with the storm's track",
            "Each county's highest share of sites out across Isaias's reports, percent. White counties were not in its "
            "reports; the lightest grey ones were, with no sites out. The orange line is the NHC best track.",
            "FCC DIRS; NHC GIS best track; U.S. Census Bureau cartographic boundary file (2022, 1:500,000).",
            value="peak_pct_out", path="d", tx="x", ty="y", width=MAP_WIDTH, height=map_height(rows_map),
            legend_label="peak % of sites out", track_label="Isaias track", no_data_label="not in the reports",
            table_where=["kind", "area"], table_columns=["county", "fips", "peak_pct_out"],
            description="A map of the Florida Panhandle, southern Alabama and nearby counties. Counties are shaded by "
                        "their peak share of cell sites out; the darkest lie near the track, on the coast and inland."),
        fig("fig-curves", "multiples", "hurricane-recovery-curves.csv", "day", "pct",
            "Recovery curves for every storm, under both bounds",
            "Share of the sites out at the peak that were back, percent, by days since the peak. Solid: counties that "
            "leave the reports keep their last reported outages, with the 95% county-bootstrap band. Dashed: they are "
            f"counted as restored. Panels in date order; rule periods marked in orange. {not_shown}{neg_note} "
            + BOOTSTRAP_CAPTION, dirs,
            panel="storm", series="series", series_order=["stay_out", "restored"],
            series_labels={"stay_out": "leaving counties still out", "restored": "leaving counties restored"},
            lo="lo", hi="hi", group="period", y_max=100, x_label="Days since the peak",
            description="Small panels, one per storm, each with two rising lines from 0% at the peak; where the dashed "
                        "line sits above the solid one, counties left the reports while still out."),
        fig("fig-power-overlay", "multiples", "hurricane-power-overlay.csv", "day", "pct",
            "Power outages and cell outages, storm by storm",
            "Share of electricity customers (meters) without power and share of cell sites out, percent, in each "
            "report over the counties matched to EAGLE-I in that report, by days since the storm's 34-knot winds arrived. "
            "EAGLE-I ends in 2025, "
            f"so Isaias is not shown.{ov_note}{ov_missing}",
            "FCC DIRS; ORNL/DOE EAGLE-I.", panel="storm", series="series", series_order=["sites", "power"],
            series_labels={"sites": "% of cell sites out", "power": "% of customers without power"},
            group="period", y_max=overlay_max, x_label="Days since 34-kt winds arrived",
            table_columns=["storm", "period", "day", "series", "pct", "counties"],
            description="Small panels, one per storm, each with a line for cell sites out and one for customers without "
                        "power. The two lines often move together, but not in every storm: in some the power share rises "
                        "late as the reporting area narrows to a few hard-hit counties, and in others sites stay out "
                        "after power is back."),
        fig("fig-calibration", "calibration", "hurricane-calibration.csv", "mean_predicted_pct", "observed_pct",
            "Exposure model: predicted against observed, on held-out storms",
            "Each dot is a tenth of the storm-counties, ordered by predicted peak share: mean predicted against observed "
            "peak share of sites out, percent, with each storm held out of the fit. Dots on the dashed line would be "
            "perfectly calibrated.", "FCC DIRS; NHC; model in the methods.",
            x_label="Mean predicted peak % out", y_label="Observed peak % out",
            description="Ten dots near the diagonal at both ends, with the middle deciles scattered on either side."),
        fig("fig-cable-power", "multiples", "hurricane-cable-power.csv", "day", "pct_of_peak",
            "Exploratory: cable and wireline outages and power outages, each against its own peak",
            "Exploratory. Cable and wireline subscribers out of service (as the FCC's reports print them, for the whole "
            "reporting area or one state) and EAGLE-I customers (meters) without power over the same reports' counties, "
            "each as a percent of its own peak, by days since the series' first report. Neither is a share of "
            "subscribers or customers: the reports print no denominator for cable and wireline. One panel per storm and "
            "geography, never adding areas together and never joining reports whose definition of the figure "
            "differs (Ian's two panels). Storms through 2025 only (EAGLE-I has no 2026 release). Cable and wireline "
            "filing was voluntary before February 20, 2025.",
            "FCC DIRS Communications Status Reports (Cable Systems and Wireline section); ORNL/DOE EAGLE-I. Analysis "
            "pre-registered 2026-12-13 (results.json v5_0_cable_power_lag).",
            panel="series_id", series="series", series_order=["cable", "power"],
            series_labels={"cable": "cable and wireline subscribers out, % of its peak",
                           "power": "customers without power, % of its peak"},
            y_max=100, x_label="Days since the series' first report",
            table_columns=["series_id", "day", "series", "pct_of_peak", "report_date"],
            description="Small panels, one per storm and geography, each with a line for cable and wireline "
                        "subscribers out and one for customers without power, both falling from their own peaks."),
        fig("fig-svi", "interval", "hurricane-svi-wait.csv", "svi_quartile", "median_days",
            "Days until a county stayed below 5% of sites out, by SVI quartile",
            "Kaplan-Meier median days since the storm's 34-knot winds arrived, with 95% county-bootstrap intervals. Quartiles of the at-risk "
            "counties' SVI 2022 national percentiles. " + BOOTSTRAP_CAPTION, "FCC DIRS; CDC/ATSDR SVI 2022.",
            lo="ci95_low", hi="ci95_high"),
    ]


# ---------------------------------------------------------------- page text --

def deviations(decisions: str) -> list:
    rows = [ln for ln in decisions.splitlines() if ln.startswith("| 2026") and "DEVIATION" in ln]
    out = []
    for ln in rows:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        out.append((cells[0], cells[1], cells[2] if len(cells) > 2 else ""))
    return out


def corrections(decisions: str) -> list:
    rows = [ln for ln in decisions.splitlines() if ln.startswith("| 2026") and "CORRECTION" in ln]
    return [tuple([c.strip() for c in ln.strip("|").split("|")] + [""])[:3] for ln in rows]


SUPERSEDED = {  # deviations replaced by a later decision: the page names them without the outdated text
    "DEVIATION (page exhibits)": "superseded the same day by the new exhibits (next list): the heatmap, map and "
                                 "small-multiple charts on this page replace the tables this deviation planned"}
EXHIBIT_DECISIONS = ("New exhibits", "The Isaias map draws")


def optimizer_note(c8: dict) -> str:
    w = c8["sensitivity"]["censored_worst_case"]
    if w.get("optimizer", "IRLS") == "IRLS":
        return ""
    return ("The worst-case sensitivity display is fitted by Newton's method because the default fitter (IRLS) did not "
            "converge; the model and its likelihood are the same. ")


SUPERSEDED_NOTES = [  # (condition on an entry, note appended on the page; {n_excluded} is filled in)
    (lambda d, w: w.startswith("CORRECTION (time origin; made after seeing results)"),
     "Superseded by the second time-origin correction below."),
    (lambda d, w: d < "2026-11-23" and "landfall" in w and not w.startswith(EXHIBIT_DECISIONS),
     "Superseded: day 0 is now the first time 34-knot winds reach a study-state county (2026-11-23 corrections)."),
    (lambda d, w: w.startswith("DEVIATION from the plan (Validation: 'every report in scope must pass step 4"),
     "Superseded by the combined correction of 2026-11-24 below, and by the 4.0.0 corrections of 2026-11-27: "
     "{n_excluded} reports are now excluded, and Nate's report is in use.")]
# Log entries the page shows beside the corrections because a correction refers to them ("the entry ... above")
AUDIT_ALSO = ("Found while building the 3.2.0 cable and wireline table",  # "the entry of 2026-11-25 above"
              "3.0.0 engineering: each storm's bootstrap seed")  # "(engineering change, 2026-11-24 below"


def superseded_note(date: str, what: str, n_excluded: int = 0) -> str:
    return next((f" *{n.format(n_excluded=n_excluded)}*" for c, n in SUPERSEDED_NOTES if c(date, what)), "")


TOTAL_COLUMN_WORDS = {"sites_served": "sites served", "sites_out": "sites out", "out_damage": "sites out due to damage",
                      "out_transport": "sites out due to transport", "out_power": "sites out due to power",
                      "on_backup_power": "sites on backup power"}


def audit_rows(decisions: str, kind: str) -> list:
    """(line number in docs/decisions.md, date, what, why) for the page's audit trail; kind is 'deviations',
    'exhibits' or 'corrections' (the CORRECTION entries plus the entries they refer to, AUDIT_ALSO)."""
    out = []
    for no, ln in enumerate(decisions.splitlines(), 1):
        if not ln.startswith("| 2026"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")] + ["", ""]
        date, what, why = cells[:3]
        hit = {"deviations": "DEVIATION" in what, "exhibits": what.startswith(EXHIBIT_DECISIONS),
               "corrections": "CORRECTION" in what or what.startswith(AUDIT_ALSO)}[kind]
        if hit:
            out.append((no, date, what, why))
    return out


class AuditTextError(SystemExit):
    pass


def check_entry(no: int, text: str) -> None:
    """The word guard (since 3.2.1): the page shows each entry word for word, so instead of deleting words it stops
    the build, naming the line of docs/decisions.md, when an entry's parentheses do not balance."""
    depth = 0
    for ch in text:
        depth += {"(": 1, ")": -1}.get(ch, 0)
        if depth < 0:
            break
    if depth != 0:
        raise AuditTextError(f"docs/decisions.md line {no}: unbalanced parentheses in the audit-trail entry")


# The page says what changed and why, without naming who proposed or chose it; docs/decisions.md keeps that record.
NEUTRAL_SUBS = [
    (r"The ambiguous rule was proposed by Claude Code as option \(a\) and adopted, in generalized form, in Tim's "
     r"instruction: ", ""),
    (r";? ?the base rule was proposed by Claude Code as option \(a\) and adopted, in generalized form, in Tim's "
     r"instruction; its two refinements \(([^)]*)\) were chosen by Tim from options proposed by Claude Code"
     r"(, \d{4}-\d\d-\d\d)?", lambda m: "; the rule's two refinements: " + m.group(1).replace("; ", ", and ")),
    (r"Exhibits chosen by Tim from options proposed by Claude Code; the chart rules are Tim's instruction"
     r"(, \d{4}-\d\d-\d\d)?", ""),
    (r"\b[Cc]hosen by Tim from options proposed by Claude Code(, \d{4}-\d\d-\d\d)?", ""),
    (r"Assigned by Claude Code, not named by Tim:", "Also classified:"),
    (r"\b(Serious|Benign) \(Tim\):", r"\1:"),
    (r"Tim's decision after seeing", "Decided after seeing"),
    (r"Tim's stopping rule", "the stopping rule"),
    (r"\bTim's (instruction|decisions?|request|approval|confirmation|check)( \(Prompt 5\))?(,? \d{4}-\d\d-\d\d)?",
     ""),
]
ATTRIBUTION = re.compile(r"\bTim\b|\bTim's\b|Claude")


PAGE_REWORDS = {  # rows whose neutral page wording is written out (the substitutions would cut them mid-sentence)
    "CORRECTION (V2-1 page text; correction of an ambiguous instruction)": (
        "CORRECTION (V2-1 page text; made after seeing results): the headline covers every storm (21 storms and 1,883 "
        "sites still out; it had covered 19 storms and 1,679 sites, leaving out Nicholas and Nicole), and the median "
        "(9.0%) and the upper bound (16.9%) leave out only Nicole, whose share is 100% by construction (the chapter 4 "
        "rule), keeping Nicholas with its footnote: 20 storms", "correction of an ambiguous instruction")}


def neutral(text: str) -> str:
    """Remove who proposed or chose a decision; keep what changed and why."""
    for a, b in NEUTRAL_SUBS:
        text = re.sub(a, b, text)
    # inside parentheticals, ;-parts that only attribute (e.g. "the footnote wording is Tim's") go; the rest stay
    def keep_parts(m):
        kept = [p for p in re.split(r";\s*", m.group(1)) if p.strip() and not ATTRIBUTION.search(p)]
        return f" ({'; '.join(kept)})" if kept else ""
    text = re.sub(r"\s*\(([^()]*(?:\bTim\b|Tim's|Claude)[^()]*)\)", keep_parts, text)
    parts = [p.strip() for p in re.split(r";\s*", text)]
    parts = [p for p in parts if p and not ATTRIBUTION.search(p)]
    text = "; ".join(parts)
    text = re.sub(r"\(\s*[,;]?\s*\)", "", text)
    text = re.sub(r"\(\s*[,;]\s*", "(", text)
    text = re.sub(r"\s+:", ":", re.sub(r"\s{2,}", " ", text)).strip(" ;,")
    if text.startswith("(") and text.endswith(")") and text.count("(") == 1:  # a reason left wrapped in parentheses
        text = text[1:-1]
    return text[:1].upper() + text[1:] if text else text


def entry(date: str, what: str, why: str, note: str = "", no: int = 0) -> str:
    """One audit-trail entry, word for word from docs/decisions.md (since 3.2.1; until then names and the clauses
    around them were cut, which damaged some entries). check_entry() stops the build on a malformed entry."""
    text = f"{what}" + (f" ({why})" if why else "")
    check_entry(no, text)
    return f"- *{date}.* {text}" + note


PLAN_SUBS = [
    ("**Not seen (at first registration):**", "**Not seen (when the plan was first committed):**"),
    ("**Seen after registration, before chapter 3 was computed", "**Seen after the plan was committed, before chapter 3 was computed"),
    ("Claude Code, which drafted it, saw these while building and checking the parser, and showed some to the author:",
     "These were seen during data preparation and validation:"),
    ("while building steps 3-8, Claude Code saw every report's",
     "during data preparation and validation (steps 3-8), these were seen: every report's"),
    ("the validation summaries shown to the author (", "the validation summaries ("),
    ("the author has seen only what Claude Code reported during setup:",
     "the author has seen only what was reported during data preparation and validation:"),
]


def neutral_plan(text: str) -> str:
    for a, b in PLAN_SUBS:
        if a not in text:
            raise ValueError(f"plan wording changed; update PLAN_SUBS: {a[:60]}")
        text = text.replace(a, b)
    if "Claude" in text:
        raise ValueError("the plan excerpt still names the coding assistant")
    return text


def bdc_methods_line() -> str:
    """The FCC Broadband Data Collection files used in chapter 13, from the logged file list."""
    files = pd.read_csv(RAW / "bdc" / "listings" / "provider_summary_files.csv", dtype=str)
    rel = json.loads((RAW / "bdc" / "listings" / "storm_releases.json").read_text(encoding="utf-8"))
    used = sorted({v["release"] for v in rel.values()})
    files = files[files.release.isin(used)].sort_values("release")
    from datetime import datetime as _dt

    def when(code):
        d = _dt.strptime(code, "%d%b%Y")
        return f"{d:%B} {d.day}, {d.year}"
    revs = "; ".join(f"the {r.release} release revised {when(r.file_name.rsplit('_', 1)[-1])}" for r in files.itertuples())
    return ("Provider counts come from the FCC's Broadband Data Collection public data (National Broadband Map, "
            "\"Provider Summary by Geography Type\"), downloaded through the FCC's Public Data API with an account "
            "and token, at most one call every 6.5 seconds (the API allows 10 per minute). Each storm uses the "
            "latest release on or before its day 0. The files are the FCC's current revisions of those releases ("
            + revs + "), so the counts include the FCC's later corrections. Only counts are kept: no provider is named "
            "or identified.")


PLAN_COMMIT = {"hash": "9fc17a4", "date": "November 22, 2026"}  # test: tests/test_build_page.py checks it in git
# The page's statement on the plan (Tim's wording, 2026-11-28, M10), with the timestamp caveat; the quotation from the
# plan is no longer on the page. The last sentence keeps the plan's own caveat (it lists what was seen before it).
PLAN_STATEMENT = ("The analysis plan was committed before the analyses it specifies were run. The commit is in a "
                  "private repository, so its date is the author's own record; the first public copy, with its "
                  "SHA-256, is version 2.0.0 (November 23, 2026), and the hash shows the file has not changed since. "
                  "The plan lists the figures that had been seen before it was committed; it is not blind to them.")


def plan_seen_sentence() -> str:
    """Round 2 (2026-11-28): one sentence on what the plan says was seen, linking the plan's full list."""
    return ("Before it was committed, some figures from the Isaias, Michael, Helene, Debby, Ian and Fiona reports had "
            "been seen; after it was committed and before chapter 3 was computed, every report's parsed county rows "
            "and totals, each storm's day-by-day overall % out and the validation summaries were seen. The full list is "
            f"in [`docs/analysis_plan.md`]({DATA_REPO}/blob/v{DATA_VERSION}/docs/analysis_plan.md).")
DECISION_LOG_LINE = ("The full decision log, with who proposed and who decided each step, is in the data repository: "
                     "`docs/decisions.md`.")
PLAN_SENTENCE = ("The analysis plan was committed on November 22, 2026, in the project's private version-controlled repository ("
                 "commit 9fc17a4), before any recovery outcome was computed. The plan file as committed is published in the data repo"
                 "sitory with its SHA-256, so it can be checked against later changes.")
FINAL_REPORT_SENTENCE = ("The FCC's order FCC 26-34 (adopted May 20, 2026; in effect from its Federal Register publication on "
                         "June 30, 2026) ended the requirement for providers to file a DIRS final report within 24 hours "
                         "of deactivation.")
FCC_CAVEAT = ("The number of cell site outages in a specific area does not necessarily correspond to the availability of "
              "wireless service to consumers in that area.")
# M23: the caveat is in every stored report from 2018 on and in none of the 24 reports of 2017 (checked 2026-11-28)
FCC_CAVEAT_SENTENCE = (f"Every FCC report from 2018 on says: \"{FCC_CAVEAT}\" The 2017 reports carry no such caveat, but "
                       "the same limit applies.")
# Tim's wording, 2026-11-28 (author decisions): the page's one disclosure line; the README and the DATASHEET use
# FUNDING_AND_INTERESTS. Neither mentions an employer.
FUNDING = "None."
CONTACT_EMAIL = "timothy@thresholddatasciences.com"
DISCLOSURE = "Unfunded work on public data. The views are the author's alone."  # Tim's wording, round 2
FUNDING_AND_INTERESTS = DISCLOSURE  # the same sentence in the README and the DATASHEET
# (citation, how it differs from this work): each citation VERIFIED in docs/literature.md; the sentences say only
# what was read (2026-11-25 entries there). Shared with the README and the datasheet (step 14).
RELATED_WORK_ITEMS = [  # APA 7 (3.2.1), each checked against its DOI or official page (docs/literature.md)
    ("Olukola, O., Addeh, O. D., Konan, E. A., & Rahimi, N. (2026). *The towers were standing: A cause decomposition "
     "of cellular outages during Hurricane Helene* [Preprint]. arXiv. https://doi.org/10.48550/arXiv.2609.10944",
     "Helene only, from the same FCC reports; its abstract says the dataset is released, and its arXiv record links "
     "none (checked November 28, 2026). This dataset adds {n_storms} storms, county reports linked to power outages "
     "(EAGLE-I), storm hazard (NHC tracks and wind fields) and social vulnerability (SVI), and a public, versioned "
     "release. This page uses it as a check (chapter 4 and the methods)."),
    (why_text.BENTON,
     "A related effort: a census-tract index of broadband outage risk (HABRI) for North Carolina and Tennessee, built "
     "from public pre-storm data and checked against Helene, including the county outage reports providers filed with "
     "the FCC; it estimates risk, where this work records the outages the FCC reported."),
    ("Du, A. (2024). Data-driven telecommunication outage prediction during hurricane events. *ASCE-ASME Journal of "
     "Risk and Uncertainty in Engineering Systems, Part A: Civil Engineering, 10*(3), 04024046. "
     "https://doi.org/10.1061/AJRUA6.RUENG-1285",
     "Ten hurricanes in eight states at county level, to predict outages; I found no public data release. This work "
     "is a checked record of the outages the FCC reported, not a prediction."),
    ("Anonymous. (n.d.). *grid-to-lifeline-site: Interactive companion site, cross-infrastructure dependency and "
     "resilience across nine Florida hurricanes* [Source code]. GitHub. Retrieved November 25, 2026, from "
     "https://github.com/ac5907846/grid-to-lifeline-site",
     "Florida only, the companion to a manuscript under review, with no licence stated; this work covers ten states "
     "under CC BY 4.0."),
    ("Reed, D. A., & Wang, S. (2018). Numerical modeling of power delivery and telecommunications infrastructure for "
     "Hurricanes Harvey and Irma. In *Forensic Engineering 2018* (pp. 1008–1016). American Society of Civil "
     "Engineers. https://doi.org/10.1061/9780784482018.097",
     "Models power and telecommunications for two 2017 storms; this work records what the reports show for every "
     "storm in scope."),
    ("Feeny, N., White, A., & Guikema, S. (2026). A quantitative spatial approach to estimate cellular network coverage "
     "during natural hazards using publicly available data. *Journal of Infrastructure Preservation and Resilience, "
     "7*, 14. https://doi.org/10.1186/s43065-026-00176-0",
     "Simulates where cell coverage is likely to be lost (Ann Arbor, Michigan, under high winds); this work uses "
     "observed outages."),
    ("Cortes, M., Arora, P., Ceferino, L., Ibrahim, H., Istrati, D., Reed, D., Roueche, D., Safiey, A., Tomiczek, T., "
     "Zisis, I., Alam, M., Kijewski-Correa, T., Prevatt, D., & Robertson, I. (2022). *StEER: Hurricane Ian preliminary "
     "virtual reconnaissance report (PVRR)* (PRJ-3709) [Data set]. DesignSafe-CI. "
     "https://doi.org/10.17603/ds2-kc9k-s242",
     "One storm, from virtual (not field) reconnaissance across power, telecommunications and transportation; this "
     "work is cell sites only, across storms."),
    ("claffy, k., & Clark, D. (2022). Challenges in measuring the Internet for the public interest. *Journal of "
     "Information Policy, 12*, 195–233. https://doi.org/10.5325/jinfopoli.12.2022.0003",
     "Describes the access limits on NORS/DIRS data that make an open panel useful."),
    ("U.S. Government Accountability Office. (2017). *Telecommunications: FCC should improve monitoring of industry "
     "efforts to strengthen wireless network resiliency* (GAO-18-198). https://www.gao.gov/products/gao-18-198",
     "An audit of the FCC's role and of industry efforts; not an outage dataset."),
    ("U.S. Government Accountability Office. (2021). *Telecommunications: FCC assisted in Hurricane Maria network "
     "restoration, but a clarified disaster response role and enhanced communication are needed* (GAO-21-297). "
     "https://www.gao.gov/products/gao-21-297",
     "An audit of the FCC's role after Hurricane Maria; not an outage dataset."),
    ("Peskin, A. H. (2025). *Cellular network outage reporting and restoration during disasters* (CRS Report R48776). "
     "Congressional Research Service. https://www.congress.gov/crs-product/R48776",
     "A report to Congress on outage reporting; not a dataset."),
    ("Gallagher, J. C., & Peskin, A. H. (2024). *Restoration of cell phone services: Hurricane Helene* (CRS In Focus "
     "IF12779). Congressional Research Service. https://www.congress.gov/crs-product/IF12779",
     "A brief for Congress on Helene's restoration; not a dataset."),
    ("Federal Communications Commission. (2021). *Resilient networks* (Notice of proposed rulemaking, FCC 21-99). "
     "https://docs.fcc.gov/public/attachments/FCC-21-99A1.pdf; Federal Communications Commission. (2024). *Resilient "
     "networks* (Second report and order, FCC 24-5), effective April 11, 2024 (Federal Register 2024-07402), with "
     "compliance required from February 20, 2025 (DA 25-74; Federal Register 2025-00495, 90 FR 6839); Federal Communications Commission. (2026). *Resilient networks* (Third report and order, FCC 26-34). "
     "Federal Register 2026-13155, 91 FR 39516.",
     "The rules behind the reports; chapter 12 describes the periods they define."),
]
def related_work_items() -> list:
    """RELATED_WORK_ITEMS with the storm count from results.json (every number on the page from code)."""
    n = json.loads((OUTPUT / "results.json").read_text(encoding="utf-8"))["chapter_1"]["headlines"]["n_storms"]["value"]
    return [(c, d.replace("{n_storms}", str(n))) for c, d in RELATED_WORK_ITEMS]
# README and datasheet only, not a page headline (Tim's wording, 2026-11-25)
# 5.0.0 (A6 of Tim's finishing prompt, 2026-12-13): what was searched and found, with no claim to be first
NOVELTY = ("What we looked for and found: other public releases of data derived from FCC DIRS reports (the related work "
           "below, `docs/literature.md`, and the search log in `docs/gap_audit_2026-11-28.md`). The DIRS-derived "
           "compilations we found cover a single storm (Helene) or a single state (Florida); for a ten-hurricane "
           "county-level study (Du, 2024) we found no public data release; and the Olukola et al. (2026) preprint "
           "says its data are released, but its arXiv record links none. None of these is an openly licensed, "
           "versioned, DOI-archived county-by-report panel spanning several hurricanes and states.")
# The page does not mention AI (Tim, 2026-11-28); the data repository's AI_ASSISTANCE.md does.
CODE_LINE = "Every number on this page is generated by the code in the data repository from public data."


def exhibit_decisions(decisions: str) -> list:
    rows = [ln for ln in decisions.splitlines() if ln.startswith("| 2026")]
    cells = [[c.strip() for c in ln.strip("|").split("|")] for ln in rows]
    return [(c[0], c[1], c[2] if len(c) > 2 else "") for c in cells if c[1].startswith(EXHIBIT_DECISIONS)]


def origin_sentence(r: dict) -> str:
    """How day 0 is set, with any storm that uses the fallback, generated from chapter 3."""
    fb = [x["storm"] for x in r["chapter_3"]["storms"] if x["landfall_source"].startswith("fallback")]
    tail = (f"For {_and(fb)}, whose 34-knot radii reach no county, day 0 is the first landfall in the study states."
            if fb else "Every storm has 34-knot radii at that time, so none uses the fallback (its first landfall in "
                       "the study states).")
    return ("Days count from day 0: the first time the storm's 34-knot (tropical-storm-force) winds reach any study-state "
            "county in its reports, from the NHC best-track wind radii. " + tail)


def before_day0_sentence(r: dict) -> str:
    """Nothing to say when every report before day 0 carries a time flag (each is explained in its storm's note);
    otherwise name the unflagged ones."""
    flagged = {x["doc_id"] for x in r["chapter_1"].get("time_flagged_reports", [])}
    cov = r["chapter_1"]["coverage_by_report"]
    hits = [(k, [t for t in v if t["days_since_landfall"] < 0 and t["doc_id"] not in flagged]) for k, v in cov.items()]
    hits = [(k, v) for k, v in hits if v]
    if not hits:
        return ""
    parts = [f"{k}'s report of {_and([t['report_date'] for t in v])}" for k, v in hits]
    return f"Reports before day 0 have negative days: {_and(parts)}."


TIME_FLAG_TEXT = {"pre_onset_likely_marco": (
    "{storm}'s report of {date} is the FCC's combined report for Marco and Laura, keyed to Laura; it falls {days} days "
    "before Laura's 34-knot winds reached a study-state county, so its outages are likely Marco's. It stays in the "
    "published panel, flagged pre_onset_likely_marco. It is left out of anything that places it on Laura's timeline "
    "(peak timing, recovery, waiting times, rule periods, the power overlay chart), with one exception: the coverage "
    "heatmap shows it as a marked (outlined) cell. It is kept where only same-time comparisons are made (the power-cell "
    "correlations).")}
CORRELATION_FLAG_TEXT = {"pre_onset_likely_marco": (
    "Note. {storm}'s correlation includes its report of {date}, the combined Marco–Laura report: same-time co-movement "
    "of power and cell outages doesn't depend on which storm caused the outage.")}


def time_flag_notes(r: dict) -> dict:
    """Per storm, the note on its time-flagged reports (the page's one mention of each)."""
    out = {}
    for x in r["chapter_1"].get("time_flagged_reports", []):
        out.setdefault(x["storm"], []).append(TIME_FLAG_TEXT[x["flag"]].format(
            storm=x["storm"], date=x["report_date"], days=f1(-x["days_since_landfall"])))
    return {k: " ".join(v) for k, v in out.items()}


def earlier_origins_line(c8: dict) -> str:
    """One line on chapter 8 under the earlier day-0 rules (both corrected after results were seen)."""
    e = c8["sensitivity"].get("earlier_time_origins") or {}
    if not e:
        return ""

    def hrs(x):
        h = x["hazard_ratios"]
        return ", ".join(f"{f1(h[k]['value'], 2)} ({ci(h[k], 2)})" for k in ("svi_Q2", "svi_Q3", "svi_Q4 (most)"))
    names = {"original": "the original rule (earliest landfall nearest a county)",
             "landfall_or_closest_approach": "the first correction (first study-state landfall or closest approach)"}
    same = not any(x["headline_changes"] for x in e.values())

    def bound(headline):
        return re.search(r"more than (\d+)% slower", headline).group(1) + "%"
    now = bound(c8["page_text"]["headline"])
    short = {"original": "the original rule", "landfall_or_closest_approach": "the first correction"}
    then = _and([f"{bound(x['headline'])} under {short[k]}" for k, x in e.items()])
    head = (" The headline is the same under all three rules." if same else
            f" Under all three rules the most vulnerable quartile's interval excludes only a rate of recovery more than "
            f"a few percent slower: {then}, and {now} now.")
    return ("Day 0 was redefined twice after results were seen (methods). The second- to fourth-quartile hazard ratios "
            "were " + "; ".join(f"{hrs(x)} under {names[k]}" for k, x in e.items()) + "." + head)


def seen_before_registration(plan: str) -> str:
    m = re.search(r"## Seen before registration\n(.*?)\n## ", plan, re.S)
    return m.group(1).strip()


RED_FLAG_LABELS = {
    "1_drop_one_storm_reverses_order": "Dropping any one storm reverses the order of the periods",
    "2_order_depends_on_threshold_or_censoring": "The order depends on 50% versus 90%, or on the treatment of censoring",
    "3_recovery_already_shortening_in_P0": "Recovery was already shortening across P0",
    "4_denominators_jump_or_move_over_10pct": "Sites-served counts jump at a rule date, or move more than 10% within a storm",
    "5_activations_end_differently_by_period": "Activations end sooner, or with more sites still out, in one period",
    "6_no_overlap_in_wind_or_peak": "Wind or peak outage has no overlap across periods"}


ORDINAL = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh"}
NUMBER_WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven"}
# the plan file as committed (docs/analysis_plan_as_committed_9fc17a4.md in the data repository); a test checks the
# hash against that file
PLAN_SHA256 = "d4aa966e3874d69bc256bbe1c8d1153da9fb35429551d2bae25403e61db1dd8e"  # PLAN_COMMIT["hash"]
FCC_CAVEAT_SHORT = "a site out is not a count of people without service"


Q4 = "svi_Q4 (most)"
# the plan's censoring display (item 3) and its serious-flag display (item 5b), whose lower ends the claim quotes
CH8_SENSITIVITIES_IN_CLAIM = ("censored_worst_case", "without_serious_flag_reports")
CH8_SENSITIVITY_LABELS = [  # (key in results.json chapter_8.sensitivity, label on the page)
    ("censored_best_case", "Counties that left while out counted as reaching 5% at their next report (plan item 3)"),
    ("censored_worst_case", "Counties that left while out counted as never reaching 5% (plan item 3)"),
    ("without_flagged_reports", "Without any flagged report (plan item 5)"),
    ("without_serious_flag_reports", "Without reports with a serious flag (plan item 5b)"),
    ("without_state_total_missing_reports", "Without the report kept by the state-total rule (plan item 6)"),
    ("hold_sites_served_at_peak", "Sites served held at each county's peak (plan item 2)"),
    ("first_crossing", "First crossing below 5% instead of staying below"),
    ("national_svi_cut_points", "National SVI quartile cut points"),
]


# the private project keeps docs/ beside src/; the data repository keeps it at its root, beside code/
SENSITIVITY_SINGLE_REPORT = next((d / "docs" / "sensitivity_single_report_counties.csv" for d in (ROOT, ROOT.parent)
                                  if (d / "docs" / "sensitivity_single_report_counties.csv").exists()),
                                 ROOT / "docs" / "sensitivity_single_report_counties.csv")
OUTSIDE_34KT_MEASURE = "chapter 7: peak share of sites out, outside 34 kt (%)"


def outside_34kt_text(zone: dict) -> str:
    """Chapter 7's outside-34-knot share (Tim's wording, 2026-11-28, replacing "under 1%", which the interval's upper
    end of 1.5% contradicts). The point value and interval come from results.json; the range across the single-report
    and Virginia sensitivities from docs/sensitivity_single_report_counties.csv. The build stops if the printed range
    does not match the CSV and the published results."""
    sens = pd.read_csv(SENSITIVITY_SINGLE_REPORT, dtype=str, keep_default_na=False)
    vals = sens[sens.measure == OUTSIDE_34KT_MEASURE].set_index("panel").value.astype(float)
    if round(vals["published"], 2) != round(zone["value"], 2):
        raise ValueError("docs/sensitivity_single_report_counties.csv is not from this results.json: rerun "
                         "src/22_single_report_sensitivity.py")
    point, lo, hi = f1(zone["value"]), f1(zone["ci_low"]), f1(zone["ci_high"])
    s_lo, s_hi = f1(vals.min()), f1(vals.max())
    text = (f"about {point}% of sites out (95% interval {lo}% to {hi}%; {s_lo}% to {s_hi}% in the sensitivity checks: "
            f"`docs/sensitivity_single_report_counties.csv` in the data repository)")
    printed = re.fullmatch(r"about ([\d.]+)% of sites out \(95% interval ([\d.]+)% to ([\d.]+)%; ([\d.]+)% to "
                           r"([\d.]+)% in the sensitivity checks: .+\)", text)
    if printed is None or printed.groups() != (f1(vals["published"]), lo, hi, s_lo, s_hi) or point != printed[1]:
        raise ValueError("chapter 7's printed range does not match docs/sensitivity_single_report_counties.csv and the "
                         "published results")
    return text


def chapter8_claim(c8: dict) -> str:
    """Chapter 8's claim (Tim's wording, 2026-11-27, with every number from results.json); no "rule out" or
    "delay". The plan's all-flags display, whose lower end is much lower, is named beside it."""
    h = c8["headlines"]["hazard_ratios"][Q4]
    lows = ch8_lower_ends(c8)
    fl = c8["sensitivity"]["without_flagged_reports"]
    allf = fl["hazard_ratios"][Q4]
    raw = c8["headlines"]["raw_by_quartile"]
    first = c8["page_text"]["headline"].split(". ")[0] + "."
    if not first.startswith("Under the main model, counties"):  # Tim's wording (2026-11-27), stored since 2026-11-28
        raise ValueError("chapter 8's stored headline changed; check the page's first sentence")
    return (f"{first} The most vulnerable quartile's hazard ratio is {f1(h['value'], 2)} "
            f"({ci(h, 2)}), consistent with no difference. A ratio above 1 means faster recovery than the least "
            f"vulnerable quartile, and below 1 means slower. Under the plan's censoring and serious-flag sensitivities the "
            f"lower end falls to {lows}, so a modest slowdown can't be excluded; without any flagged report (plan "
            f"item 5, a much smaller sample: {len(fl['storms_in_model'])} storms, {n0(fl['n_counties'])} counties) "
            f"the ratio is {f1(allf['value'], 2)} ({ci(allf, 2)}). The raw curves suggest a slower "
            f"start in the first three days: {100 * raw['Q4 (most)']['share_below_5pct_by_day_3']['value']:.0f}% of the "
            f"most vulnerable quartile's storm-counties were below 5% by day 3, against "
            f"{min(100 * v['share_below_5pct_by_day_3']['value'] for q, v in raw.items() if q != 'Q4 (most)'):.0f}% to "
            f"{max(100 * v['share_below_5pct_by_day_3']['value'] for q, v in raw.items() if q != 'Q4 (most)'):.0f}% in "
            f"the other quartiles.")


def chapter8_sensitivity_table(c8: dict) -> str:
    """Every sensitivity display already in results.json for the most vulnerable quartile (3.2.1: shown on the page)."""
    s = c8["sensitivity"]
    rows = [("Main model", f"{f1(c8['headlines']['hazard_ratios'][Q4]['value'], 2)} "
                           f"({ci(c8['headlines']['hazard_ratios'][Q4], 2)})")]
    for key, label in CH8_SENSITIVITY_LABELS:
        h = s[key]["hazard_ratios"][Q4]
        rows.append((label, f"{f1(h['value'], 2)} ({ci(h, 2)})"))
    for key, label in (("original", "Original day 0 (first landfall)"),
                       ("landfall_or_closest_approach", "First corrected day 0 (landfall or closest approach)")):
        h = s["earlier_time_origins"][key]["hazard_ratios"][Q4]
        rows.append((label, f"{f1(h['value'], 2)} ({ci(h, 2)})"))
    drops = [v[Q4] for v in s["drop_one_storm_svi_hazard_ratios"].values()]
    rows.append(("Dropping one storm at a time (plan item 1)", f"{f1(min(drops), 2)} to {f1(max(drops), 2)} (points)"))
    return ("Sensitivity displays for the most vulnerable quartile's hazard ratio (above 1 = reaches below 5% "
            "sooner; 95% interval):\n\n" + table(["Display", "Hazard ratio, most vulnerable quartile"], rows))


def lead_finding(r: dict) -> str:
    """'In the median storm, half the sites out at the peak report were back by the second daily report after it;
    the largest storms took about three days.' (Tim's wording, 2026-11-27), numbers from results.json: the median
    time to 50% restored, and the times of the three storms with the most sites out at their peak."""
    t50 = r["chapter_4"]["headlines"]["median_time_to_50pct_restored"]["value"]
    peaks = {s["storm_key"]: s["peak_sites_out"] for s in r["chapter_3"]["storms"]}
    times = {s["storm_key"]: s["time_to_50pct_restored"]["value"] for s in r["chapter_4"]["storms"]
             if s["time_to_50pct_restored"]["value"] is not None}
    # the five storms with the most sites out at their peak (round 2, 2026-11-28: over three, all took 3 days)
    largest = sorted(times, key=lambda k: -(peaks[k]["value"] if isinstance(peaks[k], dict) else peaks[k]))[:5]
    lo, hi = round(min(times[k] for k in largest)), round(max(times[k] for k in largest))
    took = (f"about {NUMBER_WORD[lo]} days" if lo == hi else f"{NUMBER_WORD[lo]} to {NUMBER_WORD[hi]} days")
    return (f"In the median storm, half the sites out at the peak report were back by the {ORDINAL[round(t50)]} daily "
            f"report after it; the largest storms took {took}.")


def causes_finding(r: dict) -> str:
    c5 = r["chapter_5"]["headlines"]
    n = c5["n_storms_with_causes"]["value"]
    first = min(int(s["storm_key"][4:8]) for s in r["chapter_5"]["storms"])
    d = c5["pooled_all_storms"]["damage"]
    return (f"In the {n} storms whose reports print causes ({first} on), lost power and lost network connections, not "
            f"damage to the sites themselves ({f1(d['value'])}% of sites out, 95% interval {f1(d['ci_low'])} to "
            f"{f1(d['ci_high'])}), account for most reported site outages (site-reports, pooled), and county-reports "
            f"where a larger share of electricity customers had no power tend to have a larger share of cell sites out.")


def ch8_lower_ends(c8: dict) -> str:
    """Round 2 (2026-11-28): the censoring and serious-flag displays' lower ends, each as the table rounds it."""
    cw = c8["sensitivity"]["censored_worst_case"]["hazard_ratios"][Q4]["ci_low"]
    sf = c8["sensitivity"]["without_serious_flag_reports"]["hazard_ratios"][Q4]["ci_low"]
    return f"{f1(cw, 2)} (censoring) and {f1(sf, 2)} (without serious-flag reports)"


def researcher_svi_bounds(r: dict) -> str:
    """M13 (2026-11-28): the sensitivity lower ends for the researchers' bullet, from results.json."""
    c8 = r["chapter_8"]
    fl = c8["sensitivity"]["without_flagged_reports"]
    return (f"to {ch8_lower_ends(c8)}, and to "
            f"{f1(fl['hazard_ratios'][Q4]['ci_low'], 2)} without any flagged report ({len(fl['storms_in_model'])} "
            f"storms), so neither a modest nor a large slowdown can be excluded")


def distance_sentence(c7: dict) -> str:
    """M25 (2026-11-28): chapter 7's distance and intensity intervals, main fit and the serious-flag display."""
    o = c7["headlines"]["odds_ratios"]
    s = c7["sensitivity"]["without_serious_flag_reports"]["odds_ratios"]["log1p_dist_km"]
    def has_one(x):
        return x["ci_low"] <= 1 <= x["ci_high"]
    if not (has_one(o["log1p_dist_km"]) and has_one(o["wind_per_10kt"])) or has_one(s):
        raise ValueError("chapter 7's distance or intensity intervals changed: reword its What it means")
    return ("With wind zone in the model, the intervals for distance and for the storm's intensity include 1 (no "
            "association) in the main fit (model in the methods). Without seriously flagged reports, distance's odds "
            f"ratio is {f1(s['value'], 2)} ({ci(s, 2)}), so a distance gradient within wind zones can't be ruled out.")


def served_drop_sentence() -> str:
    """Should-fix (2026-11-28): a fall in sites served can look like recovery. Michael's counties listed in every one
    of its reports, from the panel: sites served and sites out between its reports of 2018-10-23 and 2018-10-24."""
    p = pd.read_parquet(PROCESSED / "panel.parquet", columns=["storm", "doc_id", "fips", "report_date", "sites_served",
                                                              "sites_out"])
    m = p[p.storm == "Michael"]
    n = m.groupby("fips").doc_id.nunique()
    always = n[n == m.doc_id.nunique()].index
    a = m[m.fips.isin(always)].groupby(m.report_date.astype(str))[["sites_served", "sites_out"]].sum()
    s0, s1 = a.loc["2018-10-23"], a.loc["2018-10-24"]
    fall = 100 * (1 - s1.sites_served / s0.sites_served)
    if not fall >= 5:
        raise ValueError("Michael's sites served no longer fall on 2018-10-24: reword chapter 4's What it means")
    return (f"A change in reporting can look like recovery: in Michael's {len(always)} counties listed in every one of "
            f"its reports, sites served fell from {n0(s0.sites_served)} to {n0(s1.sites_served)} ({fall:.0f}%) between "
            f"the reports of 2018-10-23 and 2018-10-24, the same day sites out fell from {n0(s0.sites_out)} to "
            f"{n0(s1.sites_out)}.")


def single_report_sentence() -> str:
    """Round 2 (2026-11-28): the single-report display's headline effect and the Virginia displays, from
    docs/sensitivity_single_report_counties.csv (step 22)."""
    s = pd.read_csv(SENSITIVITY_SINGLE_REPORT, dtype=str, keep_default_na=False)
    m = s[s.measure == "chapter 3: median storm peak % out (headline)"].set_index("panel")
    pub, one = m.loc["published"], m.loc["without storm-counties in a single report"]
    va = [m.loc[k] for k in m.index if "Virginia" in k]
    n_pub, n_one = int(pub["sample"].split()[0]), int(one["sample"].split()[0])
    if n_pub - n_one != 1 or any(v.value != pub.value for v in va):
        raise ValueError("docs/sensitivity_single_report_counties.csv changed: reword the single-report sentence")
    return (f"Without the storm-counties listed in only one report of their storm, the median storm peak is "
            f"{float(one.value):.1f}% (published {float(pub.value):.1f}%; {n_one} storms, as Nate, which has a single "
            f"report, drops out); without the 102 Virginia counties new in 4.0.0, or without all 131 Virginia "
            f"rows of the restored Laura report, it stays {float(pub.value):.1f}% "
            "(`docs/sensitivity_single_report_counties.csv`).")


def overlap_sentence() -> str:
    """M12 (2026-11-28): the plan's Helene-Milton overlap display, run late, from data/derived (step 20)."""
    s = pd.read_csv(why_text._derived("sensitivity_helene_milton_overlap.csv"), dtype=str, keep_default_na=False)
    pub, alt = (s[s.panel == "published"].set_index("measure").value,
                s[s.panel != "published"].set_index("measure").value)
    name = s[s.panel != "published"].panel.iloc[0]
    m = re.fullmatch(r"without the (\d+) Helene-Milton overlap counties \(of Milton's (\d+)\)", name)
    if m is None:
        raise ValueError("data/derived/sensitivity_helene_milton_overlap.csv: unexpected panel name")
    k3, k4 = "chapter 3: median storm peak % out (headline)", "chapter 4: median time to 50% restored (days since peak)"
    k7, k8 = "chapter 7: odds ratio zone_inside 64 kt", "chapter 8: hazard ratio svi_Q4 (most) (main model)"
    km, kh = "chapter 3: peak % out, Milton", "chapter 3: peak % out, Helene"

    def one(x, d=1):
        return f"{float(x):.{d}f}"
    return (f"The plan's display without the Helene-Milton overlap counties was missed and run late (2026-11-28; "
            f"`DEVIATIONS.md`): without the {m[1]} counties listed in both storms' reports (of Milton's {m[2]}), the "
            f"median storm peak is {one(alt[k3])}% (published {one(pub[k3])}%): Milton's own peak falls from "
            f"{one(pub[km])}% to {one(alt[km])}% on its {s[(s.panel != 'published') & (s.measure == km)].iloc[0]['sample'].split()[0]} "
            f"remaining counties, and Helene's rises from {one(pub[kh])}% to {one(alt[kh])}%; the median time to 50% restored "
            f"{one(alt[k4])} days (published {one(pub[k4])}), the odds ratio inside 64-knot winds {one(alt[k7])} "
            f"(published {one(pub[k7])}), and the most vulnerable quartile's hazard ratio {alt[k8]} (published "
            f"{pub[k8]}); every value is in `data/derived/sensitivity_helene_milton_overlap.csv`.")


def svi_finding(r: dict) -> str:
    """The overview's social-vulnerability bullet (M13, 2026-11-28), every number from results.json."""
    c8 = r["chapter_8"]
    h = c8["headlines"]["hazard_ratios"][Q4]
    fl = c8["sensitivity"]["without_flagged_reports"]["hazard_ratios"][Q4]
    raw = c8["headlines"]["raw_by_quartile"]
    q4 = raw["Q4 (most)"]["share_below_5pct_by_day_3"]["value"]
    others = [v["share_below_5pct_by_day_3"]["value"] for q, v in raw.items() if q != "Q4 (most)"]
    if not q4 < min(others):
        raise ValueError("the most vulnerable quartile no longer starts more slowly: reword the overview's SVI bullet")
    return ("Under the main model, counties with higher social vulnerability did not take measurably longer for cell "
            f"outages to fall below 5% of sites (hazard ratio {f1(h['value'], 2)}, {ci(h, 2)}), but the data cannot "
            f"rule out a delay: in the plan's smallest sensitivity sample the ratio is {f1(fl['value'], 2)} "
            f"({ci(fl, 2)}), and the most vulnerable counties started more slowly in the first three days.")


def peak_is_last(r: dict) -> list:
    """Storms whose last report is also their peak report (so 'still out at the last report' is the peak itself)."""
    last = {s["storm_key"]: s["last_report"] for s in r["chapter_1"]["storms"]}
    return [s["storm"] for s in r["chapter_3"]["storms"] if s["peak_report_date"] == last.get(s["storm_key"])]


def peak_is_last_note(r: dict) -> str:
    names = peak_is_last(r)
    if not names:
        return ""
    who = names[0] if len(names) == 1 else " and ".join([", ".join(names[:-1]), names[-1]])
    return f" For {who}, the last report is also the peak."


def opening_numbers(r: dict) -> dict:
    """Every number in the opening, from results.json."""
    h1, h4 = r["chapter_1"]["headlines"], r["chapter_4"]["headlines"]
    t90 = h4["n_storms_reaching_90pct_restored"]
    return {"n_reports": h1["n_reports_used"]["value"], "n_storms": h1["n_storms"]["value"],
            "n_in_scope": h1["n_reports_in_scope"]["value"],
            "first_year": h1["first_report"][:4], "last_year": h1["last_report"][:4],
            "median_t50": f1(h4["median_time_to_50pct_restored"]["value"], 0),
            "n90_low": t90["min"], "n90_high": t90["max"], "n_storms_recovery": t90["n"]}


def storm_counties(text: str) -> str:
    """M14 (2026-11-28): chapter 12's counts are storm-county pairs; results.json's stored sentences say "counties"."""
    out = re.sub(r"\bcounties\b", "storm-counties", text)
    if out.count("storm-counties") == 0:
        raise ValueError("chapter 12's stored sentence has no county count: check the storm-county wording")
    return out


def worst_case_order(o: dict) -> str:
    """Should-fix (2026-11-28): the count of cell-first against power-first if every undetermined storm-county had
    been power-first."""
    c, p, u = (o["orders"][k]["count"] for k in ("cell_first", "power_first", "undetermined"))
    lead = "lead" if p + u > c else "trail"
    return (f"If every undetermined storm-county had been power-first, power outages would {lead} {p + u} to {c}, so "
            "the order is not settled by this data.")


def backup_sentence(text: str) -> str:
    """M18 (2026-11-28): Laura's backup-power column is printed in two reports, one of them the combined Marco-Laura
    report; results.json's stored sentence says one."""
    old = "and in one report each for Laura and Delta."
    if old not in text:
        raise ValueError("chapter 6's stored sentence changed: check the Laura wording (M18)")
    return text.replace(old, "in two reports for Laura (one of them the combined Marco–Laura report of 2020-08-25) and "
                             "in one for Delta.")


def backup_footnote(text: str) -> str:
    old = "Laura: its one report with backup power prints it for"
    return text.replace(old, "Laura: apart from the combined Marco–Laura report, its one report with backup power "
                             "prints it for") if text.startswith(old) else text


def multiplicity_sentence(n: dict) -> str:
    """Should-fix (2026-11-28): the chapter's exploratory comparisons, counted from results.json: every provider-measure
    hazard ratio (not the SVI ones) in the main model and its sensitivity displays."""
    est = []

    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("hazard_ratios"), dict):
                est.extend(v for k, v in o["hazard_ratios"].items() if not k.startswith("svi_"))
            for x in o.values():
                walk(x)
    walk({"model": n["model"], "sensitivity": n["sensitivity"]})
    excl = [x for x in est if x["ci_low"] > 1 or x["ci_high"] < 1]
    slower = sum(x["ci_high"] < 1 for x in excl)
    return (f"The main model and its sensitivity displays give {len(est)} exploratory provider-measure estimates, with "
            f"no adjustment for multiplicity; {len(excl)} of their intervals exclude 1, {slower} of them in the slower "
            "direction.")


def pct1(x) -> str:
    return f"{100 * x:.1f}%"


V2_LABEL = "Exploratory: added after version 1 of this page was published."


def v2_opening(r: dict) -> list:
    """The opening's version 2 findings (V2-7), every number from results.json."""
    if "v2_1_public_record_misses" not in r:
        return []
    a, b = r["v2_1_public_record_misses"], r["v2_2_backup_power"]
    t, n = r["v2_3_power_cell_timing"], r["v2_5_network_redundancy"]
    h = a["headlines"]
    left = set(b["page_text"]["left_out_of_comparisons"])
    top = max(({"storm": x["storm"], **x["most_sites_on_backup"]} for x in b["storms"] if x["storm"] not in left),
              key=lambda x: x["value"])
    o = t["headlines"]
    det = o["n"] - o["orders"]["undetermined"]["count"]
    return [  # one findings list since 2026-11-25: these follow the first four, each marked exploratory
        f"- {a['page_text']['headline']} The median share of a storm's peak still out at its last report is "
        f"{pct1(h['median_share_of_peak_still_out']['value'])} ({h['n_storms_in_median']} storms).",
        f"- The FCC printed sites operating on backup power for {len(b['headlines']['storms_collected'])} of "
        f"{len(b['headlines']['storms_collected']) + len(b['headlines']['storms_not_collected'])} storms; the most in one "
        f"report was {n0(top['value'])} sites, in {top['storm']}.",
        f"- Where the order could be determined ({det} of {o['n']} storm-counties), cell outages fell below 5% of sites "
        f"first in {o['orders']['cell_first']['count']} storm-counties and power outages fell below 5% of customers first in "
        f"{o['orders']['power_first']['count']}; in {o['orders']['same_report']['count']} both fell below 5% in the same "
        f"report. The two are measured on different scales (cell sites served, electricity meters), so this is not the "
        f"order in which people got service back.",
        f"- {n['page_text']['finding'].split('. ')[0]}.\n",
    ]


def opening_section(r: dict) -> list:
    """'Why this page exists' (Tim's text, 2026-11-23), with every number generated."""
    n = opening_numbers(r)
    return [
        "## Why this page exists\n",
        "When a hurricane reaches the Gulf Coast, a working phone is often what people need most, and one of the "
        "first things they lose.\n{: .page-lede}\n",
        "During major storms the FCC tracks cell-site outages and publishes a daily report. But it publishes them one "
        "PDF at a time, storm by storm, in formats that change from year to year, so nobody can easily see the whole "
        "picture.\n",
        f"I put them side by side: {n['n_reports']} of the {n['n_in_scope']} FCC reports in scope, from {n['n_storms']} "
        f"hurricanes, {n['first_year']}–{n['last_year']}, linked to power-outage, storm-track and social-vulnerability "
        "data. Every county row was checked by script against a second, separately coded extraction of the original "
        "reports, and against the reports' printed totals. This work has not been peer reviewed (Validation, in the "
        "Data & methods tab). The page asks four questions: How much of the network goes dark? "
        "How fast does it come back? What takes it down? Who waits longest?\n",
        "### What I found\n",
        '<div id="what-version-2-adds"></div>\n',  # the old "What version 2 adds" anchor, now part of this list
        f"- {lead_finding(r)}",
        f"- {causes_finding(r)}",
        f"- {svi_finding(r)}",
        f"- The FCC's reporting often ended before recovery could be confirmed: only {n['n90_low']} to {n['n90_high']} "
        f"of {n['n_storms_recovery']} storms reached 90% restored within the reports.",
        *[x.replace("- ", "- *Exploratory.* ", 1) + (peak_is_last_note(r) if "last public report" in x else "")
          for x in v2_opening(r)],
        f"\nThese count cell sites as the FCC's reports do: {FCC_CAVEAT_SHORT}. Each finding's uncertainty and limits "
        "are given in its chapter.\n",
        "### How to read it\n",
        "Everything here is descriptive: it shows what happened together, not what caused what. The analysis plan "
        "was written and committed before any recovery result was computed, but after some figures had been seen while "
        "the parser was built and checked (the plan lists them). Every later change, including two changes to how days "
        f"are counted, is logged with its date. {FCC_CAVEAT_SENTENCE} Every number is generated by code, and each "
        "chapter states its limits. "
        f"{EXPLORATORY_NOTE} {BOOTSTRAP_READING} The data and code are public and archived on Zenodo; how to cite "
        "them is in the Data & methods tab. It's written for emergency managers, utilities, carriers, regulators, "
        "and anyone who has lost signal in a storm.\n",
    ]


# Chapter 12 (results.json chapter_9) covers the 2024, 2025 and 2026 rule changes (config.REGIMES), so the rules are
# named for all three (Tim's instruction, 2026-11-25). results.json keeps its stored sentence until the next data
# release (3.1.1 changes no file under data/); the page, the takeaways and DATASHEET.md render the new wording.
RULES_OLD, RULES_NEW = "the FCC's 2024–2025 rules", "the FCC's 2024–2026 rule changes"


def rules_wording(text: str) -> str:
    if RULES_OLD not in text and RULES_NEW not in text:
        raise ValueError(f"chapter 12's sentence no longer names the rules as expected: {text[:80]}")
    return text.replace(RULES_OLD, RULES_NEW)


def chapter_blocks(r: dict) -> dict:
    """Chapters 1 to 9 as they were written, one list of lines per chapter (keyed by its results.json chapter
    number), without headings: page_body() places and numbers them. Chapter 1's coverage heatmap and its table are
    their own block ("1_heatmap"), shown with the reports' coverage (2026-11-25 restructure)."""
    c1, c2, c3, c4, c5, c6, c7, c8, c9 = (r[f"chapter_{i}"] for i in range(1, 10))
    h1, h3, h4 = c1["headlines"], c3["headlines"], c4["headlines"]
    S = {}

    # 1
    L = S[1] = []
    add = L.append
    none = c1["reports_without_study_state_rows"]
    shared = c1["reports_shared_by_two_storms"]
    add(f"**Claim.** The FCC's Disaster Information Reporting System (DIRS) publishes, for each activated storm, a "
        f"daily county table of cell sites served and out. Of {h1['n_reports_in_scope']['value']} reports in scope, "
        + (f"{h1['n_reports_excluded']['value']} are excluded (they fail validation; listed in the methods) and "
           if h1['n_reports_excluded']['value'] else "none is excluded (every one passes validation) and ")
        + f"{len(none)} have county rows only outside the ten study states ({', '.join(sorted({x['storm'] for x in none}))}, "
        f"{none[0]['report_date']} to {none[-1]['report_date']}: Puerto Rico and the U.S. Virgin Islands), leaving "
        f"{h1['n_reports_used']['value']} reports for {h1['n_storms']['value']} storms: "
        f"{n0(h1['n_county_days']['value'])} county-report rows in {n0(h1['n_counties']['value'])} counties of ten Gulf "
        f"and Southeast states.\n")
    rc = r["v2_1_1_report_card"]["all_reports"]
    no_head = pd.read_csv(OUTPUT / "validation_dirs.csv", dtype=str, keep_default_na=False).query("stated_pct_out == ''")
    if len(no_head) != rc["headline_not_printed"]["count"]:
        raise ValueError("validation_dirs.csv and the report card disagree on reports with no headline")
    add(f"Note on counts. The page counts {h1['n_reports_in_scope']['value']} reports in scope. "
        f"{h1['n_reports_used']['value']} of them have county rows in the study states; "
        f"{rc['headline_mismatch']['of']} print a headline percent of sites out ("
        + ", ".join(f"{x.storm}'s {x.doc_id}" for x in no_head.itertuples())
        + " prints none), the base of the headline checks; and the per-storm table below sums to "
        f"{h1['n_reports_used']['value'] + shared['n']} because {shared['n']} reports are shared by Ida and Nicholas.\n")
    rows = [(s["storm"], s.get("rule_period") or "–", s["dirs_activation_date"], s.get("n_reports", 0),
             s.get("n_counties", 0), f"{s.get('first_report', '–')} to {s.get('last_report', '–')}" if s.get("in_panel") else "–",
             len(re.findall(r"\(\d{4}-\d\d-\d\d\)", s["excluded_reports"])))
            for s in c1["storms"]]
    L = S["1_heatmap"] = []
    add = L.append
    add("**Exhibit.**\n\n[figure:fig-coverage]\n")
    add(table(["Storm", "Rule period", "DIRS activation", "Reports used", "Counties", "Report dates", "Reports excluded"], rows))
    add(f"\n{', '.join(shared['storms'])} share {shared['n']} reports, so the \"Reports used\" column counts those "
        f"reports for both storms.\n")
    L = S[1]
    add = L.append
    add("**What it means.** The tables combine all providers, so no single company's network is visible. Coverage "
        "changes during a storm: counties join and leave the reporting area, and the FCC narrows the area as outages "
        "fall. Reporting was voluntary before February 20, 2025 and mandatory after; from June 30, 2026, FCC 26-34 "
        "exempts providers that do not own or operate their own facilities or infrastructure in the activation area "
        "(DIRS stays mandatory for those that do). So who "
        "reports can change between storms. FCC 26-34 also ended the DIRS final report, a filing that, like every "
        "DIRS filing, is presumptively confidential (FCC 26-34, citing 47 CFR 0.457(d)(1)(vi) and 4.2); the public "
        "reports never included it, so ending it does not change what this page can see. "
        "MDRI is the FCC's Mandatory Disaster Response Initiative (FCC 22-50). The page groups storms by these rule "
        "periods, using each storm's DIRS activation date:\n")
    for code, label in PERIOD_LABELS.items():
        add(f"- **{code}:** {label}")
    add("")

    # 2
    L = S[2] = []
    add = L.append
    a = c2["area_by_report"]
    e = c2["exposure"]
    add(f"**Claim.** Isaias's first report counted {n0(a[0]['sites_out'])} of {n0(a[0]['sites_served'])} cell sites out "
        f"({f1(a[0]['pct_out'])}%) across its reporting area; by its last report, {n0(a[-1]['sites_out'])} "
        f"({f1(a[-1]['pct_out'])}%) were out.\n")
    add("**Exhibit.**\n\n[figure:fig-isaias-map]\n\n[figure:fig-isaias]\n")
    srows = [(x["state"], x["report_date"], n0(x["sites_out"]), n0(x["sites_served"]), f1(x["pct_out"]))
             for x in c2["state_by_report"]]
    add(table(["State", "Report", "Sites out", "Sites served", "% out"], srows))
    top5 = c2["county_peaks"][:5]
    where = "in the Florida Panhandle" if all(x["state"] == "Florida" for x in top5) else "near the track"
    add(f"\n**What it means.** The five worst-hit counties ({_and([x['county'] for x in top5])}) are all {where}, "
        f"near the track, on the coast and inland. "
        f"{e['counties_inside_34kt']} of Isaias's {e['n_counties']} counties fell inside its 34-knot winds and "
        f"{e['counties_inside_64kt']} inside its 64-knot winds; its strongest wind at the point of the track nearest a "
        f"county was {f1(e['max_wind_kt_at_nearest_track_point'], 0)} knots. {c2['notes'][1]} {c2['notes'][0]}\n")

    # 3
    L = S[3] = []
    add = L.append
    lc, mp = h3["largest_peak_sites_out"], h3["median_peak_pct_out"]
    note_mark, note = peak_headline_footnote(r)
    add(f"**Claim.** At their peaks, between {f1(mp['min'])}% and {f1(mp['max'])}% of the cell sites in storms' "
        f"reporting areas were out; the median across {mp['n']} storms is {f1(mp['value'])}% (95% interval {ci(mp)}). "
        f"{lc['storm']} had the most sites out, {n0(lc['value'])}.{note_mark}\n")
    if note:
        add(note + "\n")
    add("**Exhibit.**\n\n[figure:fig-peaks]\n")
    prow = []
    for s in c3["storms"]:
        c = s["cable_wireline_subs_out_at_peak"]
        prow.append((s["storm"], s["rule_period"], s["peak_report_date"], f1(s["peak_days_since_landfall"]["value"]),
                     f"{n0(s['peak_sites_out']['value'])} ({n0(s['peak_sites_out']['ci_low'])} to {n0(s['peak_sites_out']['ci_high'])})",
                     f"{f1(s['peak_pct_out']['value'])}", n0(s["sites_served_at_peak"]["value"]),
                     (n0(c["value"]) + (SUM_MARK if s["cable_peak_basis"] == "sum of printed states" else ""))
                     if c["value"] is not None else "not printed"))
    add(table(["Storm", "Period", "Peak report", "Days since 34-kt winds arrived", "Sites out (95% county-resampling range)", "% out", "Sites served",
               "Cable and wireline subscribers out (report area)"], prow))
    add(f"\n{origin_sentence(r)}")
    tf = time_flag_notes(r)
    notes = [v + (" " + tf[k] if k in tf else "") for k, v in c3["page_notes"].items()]
    notes += [v for k, v in tf.items() if k not in c3["page_notes"]]
    mich = next(s for s in c3["storms"] if s["storm"] == "Michael")
    jf = mich["jefferson_fl_flag"]
    notes.append(f"Michael's reports print {n0(jf['sites_served_this_storm']['value'])} sites served in Jefferson County, "
                 f"Florida, against a median of {n0(jf['sites_served_other_storms']['value'])} in later storms' reports: an "
                 f"apparent FCC denominator error, kept as printed. Without it, Michael's peak is "
                 f"{f1(mich['without_jefferson_fl']['peak_pct_out']['value'])}%.")
    add("\n**What it means.** Peaks are shares of each storm's own reporting area, which ranges from a few counties to "
        "hundreds, so a small share can hide a large count and the reverse. " + " ".join(notes) +
        " Cable and wireline subscribers out are printed for the whole report area or by state, never by county. "
        + (f"{SUM_MARK} The peak report prints the figure by state only; the table gives the sum of the state figures "
           "it prints. " if any(s["cable_peak_basis"] == "sum of printed states" for s in c3["storms"]) else "")
        + "Each storm's largest printed figure is on the Explore page.\n")

    # 4
    L = S[4] = []
    add = L.append
    t50, t90 = h4["median_time_to_50pct_restored"], h4["n_storms_reaching_90pct_restored"]
    sd = h4["median_site_days_lost"]
    add(f"**Claim.** Half of the sites out at a storm's peak were back within a median of {f1(t50['value'], 0)} days "
        f"(95% interval {ci(t50, 0)}, with the {'one' if t50['n_censored'] == 1 else t50['n_censored']} censored "
        f"storm{'s' if t50['n_censored'] != 1 else ''} "
        f"placed above every observed time; {t50['n_censored']} of {t50['n']} storms never reached half while their "
        f"reports ran). Only {t90['value']} of {t90['n']} storms reached 90% restored before their reports ended: {t90['min']} if "
        f"counties that leave the reports are counted as still out, {t90['max']} if they are counted as restored. "
        f"{t90['note']}\n")
    add("**Exhibit.**\n\n[figure:fig-curves]\n\n[figure:fig-restored]\n")
    rrow = []
    left = c4["headlines"]["storms_left_out_of_time_summaries"]
    for s in c4["storms"]:
        a5, a9 = s["time_to_50pct_restored"], s["time_to_90pct_restored"]
        if s["n_reports_after_peak"] == 0:
            rrow.append((f"{s['storm']} (note)", n0(s["affected_sites"]["value"]), "–", "–", "–", "–"))
            continue
        rrow.append((s["storm"], n0(s["affected_sites"]["value"]), days(a5["value"], a5["censored"], a5["censored_at"]),
                     days(a9["value"], a9["censored"], a9["censored_at"]),
                     days(a9["best_case"], a9["best_case_censored"], a9["censored_at"]),
                     n0(s["site_days_lost"]["value"])))
    add(table(["Storm", "Sites out at peak", "Days to 50%", "Days to 90% (leaving counties still out)",
               "Days to 90% (leaving counties restored)", "Site-days lost, peak to last report"], rrow))
    for x in left:
        add(f"\nNote. {x['note']}")
    seen50 = [s["time_to_50pct_restored"]["value"] for s in c4["storms"] if not s["time_to_50pct_restored"]["censored"]]
    add(f"\n**What it means.** Where it is seen, recovery to half takes from {f1(min(seen50), 0)} to "
        f"{f1(max(seen50), 0)} days. The last stretch to 90% is "
        f"not observed in {t90['n'] - t90['min']} of {t90['n']} storms if leaving counties are counted as still out, or "
        f"{t90['n'] - t90['max']} if they are counted as restored, because the reports stop. "
        f"A time is the first report "
        f"from which the share restored stays "
        f"past the threshold in every later report; the true time falls after the report before. Site-days lost "
        f"(median {n0(sd['value'])}, range {n0(sd['min'])} to {n0(sd['max'])}, {sd['n']} storms) count only to each "
        f"storm's last report. {served_drop_sentence()} These medians, ranges and counts leave out "
        f"{_and([x['storm'] for x in left])} (note "
        f"above).\n")
    add(why_text.recovery_box(r))

    # 5
    L = S[5] = []
    add = L.append
    p = c5["headlines"]["pooled_all_storms"]
    nc = [x["storm"] for x in c5["headlines"]["not_collected"]]
    ext = c5["external_check"]
    add(f"**Claim.** Counting each site once for every report in which it is out, sites out for power (no power at "
        f"the site; the reports do not say whether grid or backup failed) account for {f1(p['power']['value'])}% of "
        f"cell sites out in the FCC's cause columns (95% interval {ci(p['power'])}), loss of transport (backhaul) "
        f"{f1(p['transport']['value'])}%, and damage to the site {f1(p['damage']['value'])}% (95% interval "
        f"{ci(p['damage'])}), pooled over the {p['power']['n']} storms whose reports print causes "
        f"({min(int(s['storm_key'][4:8]) for s in c5['storms'])} on). {f1(p['unattributed']['value'])}% have no cause given, and "
        f"causes exceed sites out by {f1(p['overattributed']['value'])}%, consistent with some sites counted under more "
        f"than one cause.\n")
    add(why_text.cause_sensitivity_line(r))
    add("**Exhibit.**\n\n[figure:fig-causes]\n")
    crow = [(s["storm"], *(f1(s["pooled_over_reports"][k]["value"]) for k in ("power", "transport", "damage", "unattributed",
                                                                            "overattributed")))
            for s in c5["storms"]]
    add(table(["Storm", "Power %", "Transport %", "Damage %", "No cause given %", "Over-attributed %"], crow))
    add(f"\n**What it means.** Every share is a share of all sites out, not only of those with a cause. "
        f"{c5['notes'][2]} Reports for Idalia (2023) and Beryl (2024) say so: \"{c5['fcc_multiple_causes_note_text']}\" "
        f"For other reports that reading is an inference. {', '.join(nc[:-1])} and {nc[-1]} print no cause columns; "
        f"they are left out, not counted as zero. As a check, converted to the attributed-only base of Olukola et al. "
        f"(2026), who use 23 days of cause data from 24 reports where this page uses {ext['n_reports_ours']}, this "
        f"page's Helene shares are damage {f1(ext['ours_converted']['damage'])}%, power "
        f"{f1(ext['ours_converted']['power'])}% and transport {f1(ext['ours_converted']['transport'])}%, against their "
        f"{f1(ext['paper']['damage'])}%, {f1(ext['paper']['power'])}% and {f1(ext['paper']['transport'])}%.\n")
    add(why_text.causes_box(r))

    # 6
    L = S[6] = []
    add = L.append
    rho = c6["headlines"]["comovement_at_as_of_time"]
    add(f"**Claim.** Within a storm, county-reports with a higher share of electricity customers without power tend to "
        f"have a higher share of cell sites out: the median rank correlation across {rho['n']} storms is "
        f"{f1(rho['value'], 2)} (95% interval "
        f"{ci(rho, 2)}). {c6['page_text']['lag_pattern']}\n")
    add(f"{c6['page_text']['main_text_caveat']}\n")
    add("**Exhibit.**\n\n[figure:fig-power-overlay]\n\n[figure:fig-power]\n")
    by = c6["by_lag"]["lag_0h"]["pct_sites_out"]["by_storm"]
    order = [s["storm"] for s in c3["storms"] if s["storm"] in by]  # date order
    orow = [(k, f"{f1(by[k]['value'], 2)} ({ci(by[k], 2)})" if by[k]["value"] is not None else "–", n0(by[k]["n"]),
             ", ".join(f"{kk.replace('_', ' ')} {n0(vv)}" for kk, vv in by[k]["coverage_counts"].items()))
            for k in order]
    add(table(["Storm", "Rank correlation (95% interval)", "County-reports", "EAGLE-I coverage flags"], orow))
    in_corr = {t["doc_id"] for v in c6["overlay"].values() for t in v}  # reports matched to EAGLE-I
    for x in r["chapter_1"].get("time_flagged_reports", []):
        if x["doc_id"] in in_corr and x["storm"] in by:
            add("\n" + CORRELATION_FLAG_TEXT[x["flag"]].format(storm=x["storm"], date=x["report_date"]))
    add(f"\n**What it means.** {c6['notes'][0]} {c6['notes'][1]} Coverage is flagged on every result: \"low coverage\" "
        f"means the state's EAGLE-I covered share was below 0.75 that year, and 2017, 2023 and 2024 have no published "
        f"coverage.\n")

    # 7
    L = S[7] = []
    add = L.append
    z = c7["by_wind_zone"]
    add(f"**Claim.** Counties inside a storm's 64-knot winds (within the NHC's 64-knot wind radius for the county's "
        f"quadrant at some point on the track) had a peak of {f1(z['inside 64 kt']['value'])}% of cell sites "
        f"out (95% interval {ci(z['inside 64 kt'])}); outside its 34-knot winds, {outside_34kt_text(z['outside 34 kt'])}.\n")
    add("**Exhibit.**\n\n[figure:fig-zone]\n\n[figure:fig-distance]\n")
    add(f"**What it means.** {distance_sentence(c7)} {c7['page_text']['storm_misses']}\n")
    add(why_text.exposure_box(r))

    # 8
    L = S[8] = []
    add = L.append
    pt = c8["page_text"]
    add(f"**Claim.** {chapter8_claim(c8)}\n")
    add("**Exhibit.**\n\n[figure:fig-svi]\n")
    raw = c8["headlines"]["raw_by_quartile"]
    wrow = [(q, n0(v["median_days_since_landfall"]["n"]), f"{f1(v['svi_range'][0], 3)} to {f1(v['svi_range'][1], 3)}",
             f"{f1(v['median_days_since_landfall']['value'])} ({ci(v['median_days_since_landfall'])})",
             n0(v["median_days_since_landfall"]["n_censored"]),
             " / ".join(f"{100 * v[f'share_below_5pct_by_day_{d}']['value']:.0f}%" for d in (3, 7, 14)))
            for q, v in raw.items()]
    add(table(["SVI quartile", "Storm-counties", "SVI range", "Median days (95% interval)", "Censored",
               "Below 5% by day 3 / 7 / 14"], wrow))
    hr = c8["headlines"]["hazard_ratios"]
    add(f"\nHolding wind zone, distance, track intensity and the storm fixed, the hazard ratios for reaching below 5% "
        f"(above 1 is sooner) are {f1(hr['svi_Q2']['value'], 2)} ({ci(hr['svi_Q2'], 2)}) for the second quartile, "
        f"{f1(hr['svi_Q3']['value'], 2)} ({ci(hr['svi_Q3'], 2)}) for the third and {f1(hr['svi_Q4 (most)']['value'], 2)} "
        f"({ci(hr['svi_Q4 (most)'], 2)}) for the most vulnerable.\n")
    line = earlier_origins_line(c8)
    if line:
        add(line + "\n")
    add("\n" + chapter8_sensitivity_table(c8) + "\n")
    add(f"**What it means.** {pt['wording']} What these data cannot separate:\n")
    for x in pt["cannot_rule_out"]:
        add(f"- {x}")
    add(f"\n{pt['best_case_sensitivity']}\n")

    # 9
    L = S[9] = []
    add = L.append
    add(f"**Claim.** {rules_wording(c9['page_text']['headline'])}\n")
    add("**Exhibit.**\n")
    st9 = [(s["storm"], s["rule_period"], f1(s["peak_pct_out"]), days(s["t50"], s["t50_censored"], s["censored_at"]),
            days(s["t90"], s["t90_censored"], s["censored_at"]), days(s["t90_best"], s["t90_best_censored"], s["censored_at"]),
            n0(s["site_days_lost"]), f1(s["max_wind_kt"], 0), s["counties_inside_64kt"]) if s["recovery_observed"] else
           (f"{s['storm']} (note)", s["rule_period"], f1(s["peak_pct_out"]), "–", "–", "–", "–", f1(s["max_wind_kt"], 0),
            s["counties_inside_64kt"]) for s in c9["storms"]]
    add(table(["Storm", "Period", "Peak % out", "Days to 50%", "Days to 90% (still out)", "Days to 90% (restored)",
               "Site-days lost", "Strongest wind at nearest track point (kt)", "Counties inside 64 kt"], st9))
    per = c9["periods"]
    bp = c9["by_period"]

    fmt = {"peak_pct_out": f1, "site_days_lost": n0, "max_wind_kt": lambda x: f1(x, 0)}

    def cell(m, code):
        v = bp[m][code]
        g = fmt.get(m, fdays)
        if not v["n_storms"]:
            return "no storm"
        if v["n_storms"] == 1:
            return f"{g(v['median'])} ({v['storm']})" if v["median"] is not None else f"not reached ({v['storm']})"
        med = g(v["median"]) if v["median"] is not None else "no median (censored)"
        rng = f"{g(v['min'])} to {g(v['max'])}" if v["min"] is not None else "none observed"
        cens = f"; {v['n_censored']} censored" if v.get("n_censored") else ""
        return f"{med} ({rng}{cens})"
    prow = [(f"{code}: {PERIOD_LABELS[code]}", bp["peak_pct_out"][code]["n_storms"],
             *(cell(m, code) for m in ("peak_pct_out", "time_to_50pct_restored",
                                       "time_to_90pct_restored_counties_leaving_stay_out",
                                       "time_to_90pct_restored_counties_leaving_restored", "site_days_lost", "max_wind_kt")))
            for code in per]
    add("\n" + table(["Rule period", "Storms", "Peak % out", "Days to 50%", "Days to 90% (still out)",
                      "Days to 90% (restored)", "Site-days lost", "Strongest wind (kt)"], prow))
    for x in c9["storms_left_out_of_time_summaries"]:
        add(f"\nNote. {x['note']} It is counted in the peak and wind columns only.")
    add("\nMedians, with the range of observed values in parentheses; censored storms are counted separately, and a "
        "median is given only when censoring cannot change it.\n\nThe plan's red flags (any one rules out the plan's \"coincided with\" "
        "wording for the rule periods):\n")
    for k, v in c9["red_flags"].items():
        label = RED_FLAG_LABELS[k]
        add(f"- **{label}: {'triggered' if v['triggered'] else 'not triggered'}.**"
            + (f" {cap(readable(v['reason']))}." if v["reason"] else ""))
    add(f"\n**What it means.** {c9['wording']['note']} {c9['notes'][1]} {c9['notes'][3]}\n")
    return S


# ---------------------------------------------------------------- v2-4: county lookup --

def lookup_data(r: dict, panel: pd.DataFrame) -> dict:
    """The county lookup's data, from the published panel (dirs_county_day.csv) and each storm's day 0 in results.json.
    Time-flagged reports are left off the storm's timeline (decision 2026-11-23)."""
    st = {s["storm_key"]: s for s in r["chapter_3"]["storms"]}
    p = panel[(panel.time_flag.fillna("") == "") & panel.storm_key.isin(st) & (panel.sites_served > 0)].copy()
    day0 = p.storm_key.map({k: pd.Timestamp(v["landfall_utc"]) for k, v in st.items()})
    p["day"] = ((pd.to_datetime(p.as_of_utc, utc=True) - day0).dt.total_seconds() / 86400).round(2)
    p["pct"] = (100 * p.sites_out / p.sites_served).round(1)
    storms = [{"key": k, "name": v["storm"], "period": v["rule_period"],
               "report_days": sorted(p[p.storm_key == k].drop_duplicates("doc_id").day.tolist())}
              for k, v in st.items()]
    counties = []
    for fips, g in p.sort_values(["state", "county", "day"]).groupby("fips", sort=False):
        series = {k: [[float(x.day), float(x.pct), int(x.sites_out), int(x.sites_served), str(x.report_date)]
                      for x in h.sort_values("day").itertuples()] for k, h in g.groupby("storm_key", sort=False)}
        counties.append({"fips": fips, "county": str(g.county.iloc[0]).title(), "state": g.state.iloc[0],
                         "abbr": abbr(g.state.iloc[0]), "series": series})
    flagged = [x for x in r["chapter_1"].get("time_flagged_reports", [])]
    return {"storms": storms, "counties": counties,
            "note": " ".join(f"{x['storm']}'s report of {x['report_date']} (the combined Marco–Laura report) is left "
                             f"off {x['storm']}'s line." for x in flagged),
            "source": f"/static/data/{PANEL_PUBLIC.name}"}


def write_lookup(data: dict, path: Path = LOOKUP_JSON) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")


def verify_lookup(r: dict, panel: pd.DataFrame, path: Path = LOOKUP_JSON) -> bool:
    """Re-read the written file and compare every value with a fresh derivation from the panel."""
    return json.loads(path.read_text(encoding="utf-8")) == json.loads(json.dumps(lookup_data(r, panel), ensure_ascii=False))


# ---------------------------------------------------------------- v2-6: interactive map --

def _encode_ring(coords, x0, y0, kx, ky) -> list:
    q = [(int(round((x - x0) / kx)), int(round((y - y0) / ky))) for x, y in coords]
    out, px, py = [], 0, 0
    for i, (x, y) in enumerate(q):
        if i and (x, y) == (px, py):
            continue
        out.append([x - px, y - py])
        px, py = x, y
    return out


def map_topology() -> dict:
    """TopoJSON (one arc per ring, quantized, delta-encoded) of the study states' counties and their state outlines,
    from the Census 2022 cartographic boundary file, simplified as a coverage so shared borders stay identical."""
    import geopandas as gpd
    import shapely
    g = gpd.read_file(f"zip://{BOUNDARIES.as_posix()}")
    g = g[g.STATEFP.isin(STUDY_FIPS)].sort_values("GEOID").reset_index(drop=True)
    simp = shapely.coverage_simplify(g.geometry.values, MAP_TOLERANCE_DEG)
    states = gpd.GeoDataFrame({"STATEFP": g.STATEFP}, geometry=simp, crs=g.crs).dissolve("STATEFP")
    # d3-geo reads polygons on the sphere: exterior rings clockwise, holes counter-clockwise (the reverse of GeoJSON's
    # right-hand rule), or a county becomes "the whole globe minus the county"
    simp = shapely.orient_polygons(simp, exterior_cw=True)
    states = states.assign(geometry=shapely.orient_polygons(states.geometry.values, exterior_cw=True))
    x0, y0, x1, y1 = g.total_bounds
    kx, ky = (x1 - x0) / (TOPO_QUANT - 1), (y1 - y0) / (TOPO_QUANT - 1)
    arcs = []

    def polys(geom):
        return [geom] if geom.geom_type == "Polygon" else list(geom.geoms)

    def encode(geom):
        out = []
        for pl in polys(geom):
            rings = []
            for ring in [pl.exterior, *pl.interiors]:
                arcs.append(_encode_ring(ring.coords, x0, y0, kx, ky))
                rings.append([len(arcs) - 1])
            out.append(rings)
        return {"type": "MultiPolygon", "arcs": out}
    counties = [{**encode(geom), "id": r.GEOID, "properties": {"name": r.NAME, "state": r.STUSPS}}
                for r, geom in zip(g.itertuples(), simp)]
    st = [{**encode(geom), "id": fp} for fp, geom in zip(states.index, states.geometry)]
    return {"type": "Topology", "transform": {"scale": [kx, ky], "translate": [x0, y0]}, "arcs": arcs,
            "objects": {"counties": {"type": "GeometryCollection", "geometries": counties},
                        "states": {"type": "GeometryCollection", "geometries": st}}}


def decode_arc(arc, transform) -> list:
    """Inverse of _encode_ring (for the round-trip test)."""
    (kx, ky), (x0, y0) = transform["scale"], transform["translate"]
    x = y = 0
    out = []
    for dx, dy in arc:
        x, y = x + dx, y + dy
        out.append((x0 + x * kx, y0 + y * ky))
    return out


def map_data(r: dict, panel: pd.DataFrame) -> dict:
    """Every storm's used reports (time-flagged reports left off the timeline) with each listed county's % of sites
    out, sites out and served, and cause shares of sites out where the report prints causes."""
    st = {s["storm_key"]: s for s in r["chapter_3"]["storms"]}
    p = panel[(panel.time_flag.fillna("") == "") & panel.storm_key.isin(st) & (panel.sites_served > 0)].copy()
    day0 = p.storm_key.map({k: pd.Timestamp(v["landfall_utc"]) for k, v in st.items()})
    p["day"] = ((pd.to_datetime(p.as_of_utc, utc=True) - day0).dt.total_seconds() / 86400).round(2)
    storms = []
    for k, v in st.items():
        q = p[p.storm_key == k]
        reports = []
        for doc, h in sorted(q.groupby("doc_id"), key=lambda kv: (kv[1].day.iloc[0], kv[0])):
            cty = {}
            for x in h.itertuples():
                causes = None
                if x.sites_out > 0 and not any(pd.isna(getattr(x, c)) for c in ("out_damage", "out_transport", "out_power")):
                    causes = [round(100 * float(getattr(x, c)) / float(x.sites_out), 1)
                              for c in ("out_damage", "out_transport", "out_power")]
                cty[x.fips] = [round(100 * float(x.sites_out) / float(x.sites_served), 1), int(x.sites_out),
                               int(x.sites_served), causes]
            reports.append({"doc_id": doc, "date": str(h.report_date.iloc[0]), "day": float(h.day.iloc[0]),
                            "counties": cty})
        storms.append({"key": k, "name": v["storm"], "period": v["rule_period"], "reports": reports})
    vals = [c[0] for s in storms for rep in s["reports"] for c in rep["counties"].values()]
    vmax = max(vals)
    dist = {"n_county_reports": len(vals), "share_zero": sum(v == 0 for v in vals) / len(vals),
            "share_50_or_more": sum(v >= 50 for v in vals) / len(vals)}
    flagged = r["chapter_1"].get("time_flagged_reports", [])
    return {"storms": storms, "value_max": vmax, "distribution": dist,
            "note": " ".join(f"{x['storm']}'s report of {x['report_date']} (the combined Marco–Laura report) is not a "
                             f"step on {x['storm']}'s slider." for x in flagged)}


def write_json(data: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")


def verify_map(r: dict, panel: pd.DataFrame, path: Path = MAP_JSON) -> bool:
    return json.loads(path.read_text(encoding="utf-8")) == json.loads(json.dumps(map_data(r, panel), ensure_ascii=False))


def map_section(data: dict) -> str:
    n_s = len(data["storms"])
    return f"""## Map: where cell sites were out, report by report

Choose a storm and move through its FCC reports to see each county's share of cell sites out. Counties shaded darker had
a larger share out ({MAP_SCALE_TEXT[MAP_SCALE]}); hatched light-grey counties were not in that day's report (not
reported, not zero), and counties in the report with no sites out have a faint tint. Hover over or tap a county
for its numbers, and the cause shares where the report gives them. The table under the map lists the same numbers for
the chosen report. Drawn in your browser from the published data for all {n_s} storms, with county shapes from the
Census Bureau; the map's code, shapes and data are all served from this site. {data['note']}

Across the map's {n0(data['distribution']['n_county_reports'])} county-reports (all but the combined Marco–Laura report), {100 * data['distribution']['share_zero']:.1f}%
show 0% of sites out and {100 * data['distribution']['share_50_or_more']:.1f}% show 50% or more.

<div class="storm-map" data-src="/static/data/{MAP_JSON.name}" data-topo="/static/data/{MAP_TOPO.name}" data-scale="{MAP_SCALE}">
<div class="storm-map-controls">
<div><label for="storm-map-storm">Storm</label>
<select id="storm-map-storm" disabled><option>Loading…</option></select></div>
<div class="storm-map-slider"><label for="storm-map-day">Report</label>
<input id="storm-map-day" type="range" min="0" max="0" step="1" value="0" disabled></div>
<button type="button" class="storm-map-play" aria-pressed="false" disabled>Play</button>
</div>
<p class="storm-map-status" role="status" aria-live="polite"></p>
<figure class="storm-map-figure"><div class="storm-map-svg"></div>
<div class="storm-map-tip" aria-hidden="true" hidden></div></figure>
<details class="fig-data"><summary>View data table for this report</summary><div class="table-scroll storm-map-table" tabindex="0" role="region" aria-label="Data table: the chosen report's counties"></div></details>
<noscript><p>The map needs JavaScript. The same data is in the <a href="/static/data/{PANEL_PUBLIC.name}">county-report
panel (CSV)</a>.</p></noscript>
</div>
<script src="/static/js/vendor/d3-7.9.0.min.js" defer></script>
<script src="/static/js/vendor/topojson-client-3.1.0.min.js" defer></script>
<script src="/static/js/hurricane-map.js" defer></script>
"""


def v2_blocks(r: dict) -> dict:
    """Chapters 10 to 13 (V2-1, V2-2, V2-3, V2-5) and 14 (V2.1-1) as they were written, one list of lines each, without
    headings or the exploratory tag: page_body() places, numbers and tags them."""
    S = {}
    # 10. V2-1
    L = S[10] = []
    add = L.append
    a = r["v2_1_public_record_misses"]
    pt = a["page_text"]
    add(f"**Claim.** {pt['headline']}\n")
    add(f"{pt['lead']}\n")
    add("**Exhibit.**\n")
    rows = [(x["storm"], x["last_report"]["report_date"], n0(x["sites_out_at_last_report"]["value"]),
             n0(x["peak_sites_out"]), pct1(x["share_of_peak"]["value"]),
             f"{len(x['counties_still_out'])} of {x['n_counties_in_last_report']}",
             f"{n0(x['carried_forward']['sites_out']['value'])} ({pct1(x['carried_forward']['share_of_peak']['value'])})")
            for x in a["storms"]]
    add(table(["Storm", "Last report", "Sites still out", "Peak sites out", "Share of peak still out",
               "Counties still out, of those listed",
               "Upper bound: if every county that left the reports while still out had stayed out (share of peak)"], rows))
    for fn in pt["footnotes"]:
        add(f"\nNote. {fn}")
    sens = a["sensitivity"]["without_serious_flag_reports"]
    base = {x["storm"]: x["last_report"]["report_date"] for x in a["storms"]}
    moved = [x for x in sens if "note" not in x and x["last_report_date"] != base[x["storm"]]]
    none = [x["storm"] for x in sens if "note" in x]
    parts = [f"{x['storm']}'s last report without a serious flag is {x['last_report_date']}, with "
             f"{n0(x['sites_out_at_last_report'])} sites out ({pct1(x['share_of_peak'])} of its peak)" for x in moved]
    lead = "\n**Sensitivity.** Without reports carrying a serious validation flag: "
    cannot = f"{_and(none)} cannot be shown, because every one of their reports carries a serious flag"
    if parts:  # 2026-11-24: worded for each case (the sentence had kept a bare ': .' when no storm moved)
        text = "; ".join(parts) + "." + (f" {cannot}." if none else "") + " Every other storm is unchanged."
    elif none:
        text = f"{cannot}; every other storm's last report is unchanged."
    else:
        text = "every storm's last report is unchanged."
    add(lead + text + "\n")
    add("**What it means.** \"Still out in the FCC's last report\" counts sites at the moment the public reporting "
        "stopped; it does not say how long they stayed out afterwards. The upper bound assumes every county that left the "
        "reports while still out stayed out, which the reports cannot confirm.\n")

    # 11. V2-2
    L = S[11] = []
    add = L.append
    b = r["v2_2_backup_power"]
    pb = b["page_text"]
    add(f"**Claim.** {backup_sentence(pb['collected_sentence'])}\n")
    add("**Exhibit.**\n")
    left = set(pb["left_out_of_comparisons"])
    rows = [(x["storm"], f"{x['n_reports_collected']} of {x['n_reports']}", n0(x["most_sites_on_backup"]["value"]),
             f"{x['most_sites_on_backup']['report_date']} (day {f1(x['most_sites_on_backup']['days_since_day0'])})",
             n0(next(rr["sites_served_printed"] for rr in x["by_report"]
                     if rr.get("report_date") == x["most_sites_on_backup"]["report_date"] and rr["collected"])),
             pct1(x["most_sites_on_backup"]["share_of_sites_served"]))
            for x in b["storms"] if x["storm"] not in left]
    add(table(["Storm", "Reports with backup power", "Most sites on backup power in one report", "Report (days since "
               "34-kt winds arrived)", "Sites served in the counties reporting it", "Share of those sites served"], rows))
    for fn in pb["footnotes"]:
        add(f"\nNote. {backup_footnote(fn)}")
    partial = [x for x in b["storms"] if x["any_partial_report"]]
    if partial:
        add("\n**Sensitivity.** With every county in the report as the denominator (printed value or not): " + "; ".join(
            f"{x['storm']} {pct1(next(rr['share_of_all_sites_served'] for rr in x['by_report'] if rr['collected']))}"
            for x in partial) + ". Every other storm prints the column for all its counties, so its share is unchanged.")
    add("\n**What it means.** These are sites operating on backup power as the FCC reports them; they say nothing about "
        "how long backup lasts or what followed. Counts come first: a share can rise when the reporting area narrows "
        "even as the count falls. The column was printed only for the storms named above, so the storms are not "
        "compared across rule periods.\n")

    # 12. V2-3
    L = S[12] = []
    add = L.append
    t = r["v2_3_power_cell_timing"]
    p3 = t["page_text"]
    o = t["headlines"]
    add(f"**Claim.** {storm_counties(p3['finding'])} {storm_counties(p3['undetermined'])} {worst_case_order(o)}\n")
    add(f"{p3['scale_caution']}\n")
    add("**Exhibit.**\n")
    lab = {"power_first": "Power fell below 5% first", "same_report": "Same report",
           "cell_first": "Cell fell below 5% first", "undetermined": "Undetermined (censoring)"}
    add(table(["Order", "Storm-counties", "Share (95% storm-bootstrap interval)"],
              [(lab[k], v["count"], f"{pct1(v['share'])} ({pct1(v['ci_low'])} to {pct1(v['ci_high'])})")
               for k, v in o["orders"].items()]))
    sens = t["sensitivity"]
    names = {"threshold_10pct": "Both thresholds at 10%", "first_crossing": "First crossing instead of staying below",
             "without_low_or_unknown_coverage": "Without low- and unknown-coverage EAGLE-I counties",
             "without_serious_flag_reports": "Without reports with a serious flag"}
    add("\n" + table(["Sensitivity display", "Storm-counties (storms)", "Power first", "Same report", "Cell first",
                       "Undetermined"],
                      [(names[k], f"{v['n']} ({v['n_storms']})", *(pct1(v["orders"][x]["share"]) for x in lab))
                       for k, v in sens.items() if k in names]))
    add("\nBy rule period, shown and not compared: " + "; ".join(storm_counties(x) for x in
                                                                p3["rule_periods_shown_not_compared"]) + ".\n")
    add(f"**What it means.** {p3['not_measured']} Storms without EAGLE-I data "
        f"({_and(t['storms_without_power_data'])}) are not included"
        + (f", and {_and(t['storms_without_counties_at_risk'])} "
           f"{'has' if len(t['storms_without_counties_at_risk']) == 1 else 'have'} no county at or above 5% of sites out"
           if t.get("storms_without_counties_at_risk") else "") + ". \"Same report\" means within one report "
        "interval, not at the same moment.\n")

    # 13. V2-5
    L = S[13] = []
    add = L.append
    n = r["v2_5_network_redundancy"]
    p5 = n["page_text"]
    G = n["groups"]
    add(f"**Claim.** {p5['finding']}\n")
    add(f"{p5['limits']} {multiplicity_sentence(n)}\n")
    add("**Exhibit.**\n")
    hr = n["model"].get("hazard_ratios", {})
    rows = []
    for i, lab5 in enumerate(G["labels"]):
        v = n["raw_by_group"][lab5]["median_days"]
        h = hr.get(f"group_{lab5}")
        rows.append((lab5, n0(G["sizes"][lab5]), n0(n["at_risk_by_group"][lab5]),
                     f"{fdays(v['value'])} ({ci(v, 1, 'days')})", n0(v["n_censored"]),
                     "reference" if i == 0 else (f"{f1(h['value'], 2)} ({ci(h, 2)})" if h else "–")))
    add(table(["Mobile providers covering at least half the county's area", "Storm-counties (all)",
               "Storm-counties at risk", "Median days to stay below 5% (95% interval)", "Censored",
               "Hazard ratio (95% interval; above 1 = sooner)"], rows))
    se = n["sensitivity"]

    def model_txt(m, key_prefix):
        if "error" in m:
            return "not estimable"
        def name(k):
            return "per provider" if k.startswith("per_provider_") else f"{k[len('group_'):]} providers"
        return "; ".join(f"{name(k)}: {f1(v['value'], 2)} ({ci(v, 2)})" for k, v in m["hazard_ratios"].items()
                         if k.startswith(("group_", "per_provider_")))
    sens_rows = [
        ("Provider count as a number", model_txt(se["provider_count_as_number"], "")),
        ("Mobile, any coverage, count as a number", model_txt(se["mobile_any_coverage_count_as_number"], "")),
        ("Including storms before 2022 (network data from after the storm)",
         model_txt(se["including_storms_before_2022_network_data_from_after_the_storm"]["model"], "group_")),
        ("Without reports with a serious flag", model_txt(se["without_serious_flag_reports"]["model"], "group_")),
    ]
    fx = se["fixed_broadband_secondary"]
    for k, lab_ in (("fixed_any_excl_near_universal", "Fixed, any service, near-universal providers excluded"),
                    ("fixed_any", "Fixed, any service"), ("fixed_half", "Fixed, at least half of locations")):
        sens_rows.append((lab_, model_txt(fx[k]["model"], "group_")))
    sens_rows.append(("Fixed, at least half of locations, near-universal providers excluded, count as a number",
                      model_txt(fx["fixed_half_excl_near_universal_count_as_number"], "")))
    add("\n" + table(["Sensitivity display", "Hazard ratios (95% interval)"], sens_rows))
    m = n["model"]
    add(f"\nGroups were fixed from the counts alone, before any recovery data was joined: whole values as close to "
        f"thirds as ties allow, no group under 20% of storm-counties. Fixed broadband is shown only as sensitivity "
        f"displays; rows marked \"near-universal providers excluded\" leave out {p5['near_universal']}. The hazard "
        f"model covers {len(m['storms_in_model'])} of the {len(n['storms_main'])} storms ({n0(m['n_counties'])} "
        f"counties); a storm whose effect cannot be estimated stays in the raw table. "
        f"{n['sensitivity']['release_within_12_months']['note'].capitalize()}.\n")
    add("**What it means.** Association only: these counts describe reported coverage before the storm, not which "
        "networks were out or how they were restored.\n")
    S[14] = [report_card_section(r)]
    return S


def report_card_section(r: dict) -> str:
    """Chapter 14 (V2.1-1): how complete the FCC's public reports are, from the validation outputs."""
    rc = r["v2_1_1_report_card"]
    t = rc["all_reports"]
    L = []
    add = L.append

    def frac(c):
        return f"{c['count']} of {c['of']}" if c["of"] else "n/a"

    def frac_pct(c):  # whole percent from the count itself (halves up), never from the rounded share
        return f"{c['count']} of {c['of']} ({(200 * c['count'] + c['of']) // (2 * c['of'])}%)" if c["of"] else "n/a"

    add(f"**Claim.** Across {t['n_reports']} reports for {t['n_storms']} storms, the FCC printed cause columns in "
        f"{frac_pct(t['cause_columns'])} reports with county rows. Where it did, the causes fell short of sites out "
        f"in at least one county in {frac_pct(t['causes_short'])}, and exceeded sites out in "
        f"{frac_pct(t['causes_above'])}. The "
        f"printed headline % out differed from the report's own county rows by more than "
        f"{f1(rc['headline_tolerance_points'])} points in {frac(t['headline_mismatch'])} reports with a headline; "
        f"{t['headline_not_printed']['count']} printed no headline. {frac(t['missing_state_total'])} reports "
        f"{_verb(t['missing_state_total'], 'lacks', 'lack')} a state total, {frac(t['not_in_list'])} "
        f"{_verb(t['not_in_list'], 'lists', 'list')} a county in the table but not in the report's own county list, "
        f"and {frac(t['out_of_area'])} {_verb(t['out_of_area'], 'includes', 'include')} counties outside the storm's notice area. The backup-power column is "
        f"printed in {frac(t['backup_printed'])} reports in the panel, and {frac(t['excluded'])} reports were "
        f"excluded from the analysis.\n")
    add("**Exhibit.** By year (the storm's DIRS activation year). Each cell is reports with the feature, of the "
        "reports it applies to, and the share.\n")
    cols = [("cause_columns", "Cause columns"), ("causes_short", "Causes short"), ("causes_above", "Causes above"),
            ("headline_mismatch", "Headline mismatch"), ("missing_state_total", "State total missing"),
            ("not_in_list", "Not in county list"), ("out_of_area", "Outside notice area"),
            ("backup_printed", "Backup column"), ("excluded", "Excluded")]
    add(table(["Year", "Storms", "Reports", *[c[1] for c in cols]],
              [(y["year"], y["n_storms"], y["n_reports"], *[frac_pct(y[k]) for k, _ in cols]) for y in rc["by_year"]]))
    add("")
    for y in rc["by_year"]:
        add(f"- {y['summary']}")
    add("\nBy storm (counts; the shares are in `results.json`):\n")
    add(table(["Storm", "Year", "Reports", *[c[1] for c in cols]],
              [(s["storm"], s["year"], s["n_reports"], *[frac(s[k]) for k, _ in cols]) for s in rc["by_storm"]]))
    excl = [f"{s['storm']} {x['report_date']} ({x['doc_id']}): {x['reason']}" for s in rc["by_storm"]
            for x in s["excluded_reports"]]
    if excl:
        add("\nExcluded reports: " + "; ".join(excl) + ".\n")
    notes = []
    if rc["shared_reports"]:
        notes.append(f"{len(rc['shared_reports'])} reports are shared by two storms and count for both")
    if rc["no_study_state_rows"]:
        k = len(rc["no_study_state_rows"])
        notes.append(f"{k} report{'s' if k != 1 else ''} with county rows only outside the ten study states "
                     f"{'are' if k != 1 else 'is'} counted in every check except the backup column, which covers "
                     f"reports in the panel")
    add("**What it means.** These are properties of the reports as the FCC published them, not of the networks or of "
        "the providers that filed. A shortfall in causes means some sites out have no cause given. An excess is "
        "consistent with sites counted under more than one cause; the FCC says this can happen in some of its other "
        "reports, but none of the reports with an excess says so. Each check is the "
        "one described in the methods (validation); the counts come from its outputs, with no new data."
        + (f" {'; '.join(notes).capitalize()}." if notes else "") + "\n")
    return "\n".join(L)


def lookup_section(data: dict) -> str:
    n_c = len(data["counties"])
    return f"""## Look up a county

Choose any of the {n_c} counties in the FCC's reports to see each storm's share of the county's cell sites out, report
by report, by days since the storm's 34-knot winds first reached a study-state county. Points are the FCC's reports;
lines join only consecutive reports of that storm at most 1.5 days apart, so a gap means the FCC published no report in between. Built in the browser from the published data, with its code and data
served from this site. {data['note']}

<div class="county-lookup" data-src="/static/data/{LOOKUP_JSON.name}">
<label for="county-lookup-select">County</label>
<select id="county-lookup-select" disabled><option value="">Loading counties…</option></select>
<p class="county-lookup-status" role="status" aria-live="polite"></p>
<div class="county-lookup-panels"></div>
<details class="fig-data"><summary>View data table</summary><div class="table-scroll county-lookup-table" tabindex="0" role="region" aria-label="Data table: the chosen county's reports"></div></details>
<noscript><p>The lookup needs JavaScript. The same data is in the <a href="{data['source']}">county-report panel
(CSV)</a>.</p></noscript>
</div>
<script src="/static/js/hurricane-county-lookup.js" defer></script>
"""


def external_counts() -> tuple:
    """The external check's table and counts (step 15, v3.1.0): (table, summary, agree, comparable)."""
    ext = importlib.import_module("15_external_validation")
    t = pd.read_csv(ext.OUT_CSV, dtype=str, keep_default_na=False)
    ev = ext.summary(t)
    compared = ev["n"] - ev["no panel field"]
    agree = ev["match"] + ev["match after truncation"] + ev["consistent"]
    if agree + ev["differs"] != compared:
        raise ValueError("external check: statuses do not add up")
    return t, ev, agree, compared


def external_check_paragraph() -> str:
    """The short summary in chapter 11. Wording: Tim's instruction, 2026-11-25 (counts from the table; the
    differences are not called FCC errors); the details are in the methods."""
    _, ev, agree, compared = external_counts()
    return (f"**External check.** Checked against the FCC's own 2017 Atlantic Hurricane Season Impact on "
            f"Communications report: {agree} of {compared} comparable figures agree. In the other {ev['differs']}, "
            f"the season report differs from the FCC's daily reports themselves (details in the "
            f"[methods](#external-check) and the data repository).\n")


def external_check_details() -> str:
    """The external check in the methods: every difference, with the figure the daily report prints."""
    t, ev, agree, compared = external_counts()
    rows = [(x.id, f"{x.where}: {x.fcc_text}", x.report_date or "all", x.fcc_value, x.ours, x.explanation)
            for x in t[t.status == "differs"].itertuples()]
    return (f'<span id="external-check"></span>**External check against the FCC\'s 2017 season report.** The FCC\'s '
            f"2017 Atlantic Hurricane Season Impact on Communications report (DOC-353805A1, August 2018) gives "
            f"{ev['n']} county or state figures for Harvey and Irma; {compared} can be set against the daily reports. "
            f"{agree} agree, {ev['match after truncation']} of them once the season report's dropped decimals are "
            f"allowed for. In the other {ev['differs']}, the season report differs from the daily reports themselves "
            f"(\"Ours\" is computed from the daily report's county rows); no data were changed because of the check. "
            f"Every figure, with its page: [`docs/external_validation.md`]({DATA_REPO}/blob/v{DATA_VERSION}/docs/"
            f"external_validation.md).\n\n"
            + table(["#", "Season report figure", "Report", "Season report", "Ours", "Explanation"], rows) + "\n\n"
            + more_external_checks())


def more_external_checks() -> str:
    """The two checks added in 3.2.0 (step 15b; addendum 4.x-1, exploratory): counts from their tables."""
    m = pd.read_csv(OUTPUT / "external_validation_fcc_michael.csv", dtype=str, keep_default_na=False)
    o = pd.read_csv(OUTPUT / "external_validation_olukola.csv", dtype=str, keep_default_na=False)
    scored = m[m.status != "shown, not scored"]
    ok = int(scored.status.isin(["match", "consistent"]).sum())
    differs = scored[scored.status == "differs"]
    rows = [(x.id, f"{x.where}: {x.fcc_text}", x.report_date, x.fcc_value, x.ours_detail, x.explanation)
            for x in differs.itertuples()]
    peak, served = (o.set_index("id").loc[k] for k in ("O1", "O2"))
    return (f"*Exploratory.* **External checks added later: Michael, Helene, Irma and Ida.** The FCC's report on "
            f"Hurricane Michael (DOC-357387A1, May 2019) gives {len(m)} figures in its text. {len(scored)} can be "
            f"tested against the daily reports: {ok} match or are consistent, and {len(differs)} "
            f"differ{'s' if len(differs) == 1 else ''}. The other {len(m) - len(scored)} are statements with no number "
            "to test (\"little change\", \"within 48 hours\"), shown beside our series. Olukola et al. (2026) "
            f"extracted Helene from the same reports independently: their peak ({int(peak.theirs):,} sites out, "
            f"28 September 2024) and the sites in the reporting area ({int(served.theirs.split()[0]):,}, "
            f"{served.theirs.split()[1].strip('()')} out) match ours exactly. " + extra_checks_sentence() + " Every "
            f"figure: [`docs/external_validation.md`]({DATA_REPO}/blob/v{DATA_VERSION}/docs/external_validation.md)."
            "\n\n" + (table(["#", "Michael report figure", "Report", "Michael report", "Ours", "Explanation"], rows)
                       + "\n" if rows else ""))


def extra_checks_sentence() -> str:
    """Irma (Olukola et al.) and FCC 21-99 (Ida), from their tables (v3.2.0)."""
    o = pd.read_csv(OUTPUT / "external_validation_olukola.csv", dtype=str, keep_default_na=False).set_index("id")
    f = pd.read_csv(OUTPUT / "external_validation_fcc_21_99.csv", dtype=str, keep_default_na=False).set_index("id")
    if not (o.loc["O5", "status"] == "match" and (f.status == "match").all()):
        raise SystemExit("an Irma or FCC 21-99 check no longer matches: rewrite this sentence")
    return (f"Their Irma peak ({int(o.loc['O5', 'theirs']):,} sites out, 11 September 2017) matches our report's rows, "
            "counting Puerto Rico and the U.S. Virgin Islands, which are outside the panel. FCC 21-99 cites Ida's report "
            f"of August 31, 2021 for {int(f.loc['F1', 'fcc_value']):,} sites out for power against "
            f"{int(f.loc['F2', 'fcc_value']):,} for damage and transport: those are the report's Louisiana totals, and "
            "our county rows sum to the same.")


# ------------------------------------------------------------------ page order (2026-11-25 restructure) --
CITE_MARKER = "<!-- how-to-cite -->"  # the template puts How to cite here (front matter cite_inline)
EXPLORATORY_TAG = '<p class="tag-exploratory">Exploratory</p>\n'
EXPLORATORY_NOTE = ("Chapters tagged Exploratory were added after the first results were published, under a written "
                    "addendum to the plan set before any of their numbers were computed.")
# old chapter (results.json chapter_N) -> number on the page; "1" is the unnumbered "The data", 12 a subsection of 5
PAGE_NUMBER = {2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 11: 6, 7: 7, 8: 8, 13: 9, 10: 10, 14: 11, 9: 12}
AUDIT_TRAIL_LEAD = (
    "Every deviation from the analysis plan, every decision on the exhibits, every correction, and what was seen "
    "before the plan was committed, dated and in full. The entries use the chapter numbers the page had when each was "
    "written: chapter 1 is now The data (its heatmap is in chapter 10); 2 to 6 are now 1 to 5; 7 and 8 are "
    "unchanged; 9 is now 12; 10 is still 10; 11 is now 6; 12 is now part of 5; 13 is now 9; 14 is now 11.")
# reader-facing chapter references outside the dated logs, renumbered (each must be used; the logs keep theirs)
PAGE_CHAPTER_REFS = [
    ("chapters 3 to 6 within each storm; chapters 8 and 13 across storm-counties",
     "chapters 2 to 5 within each storm; chapters 8 and 9 across storm-counties"),
    ("chapter 7's zone shares, chapter 12)", "chapter 7's zone shares, chapter 5's power-or-cell order)"),
    ("models in chapters 7, 8 and 13", "models in chapters 7, 8 and 9"),
    ("single-report peak in chapter 3", "single-report peak in chapter 2"),
    ("**Mobile and fixed providers (chapter 13).**", "**Mobile and fixed providers (chapter 9).**"),
]
PARTS = [  # (part heading, [(page number, title, block, old anchor id, exploratory)])
    ("Part I: What happens when the network goes dark", [
        (1, "Anatomy of a storm: Isaias, October 2026", 2, "2-anatomy-of-a-storm-isaias-october-2026", False),
        (2, "How much goes dark", 3, "3-how-much-goes-dark", False),
        (3, "How fast it comes back", 4, "4-how-fast-it-comes-back", False)]),
    ("Part II: Why it goes dark", [
        (4, "Why sites go dark", 5, "5-why-sites-go-dark", False),
        (5, "The power coupling", 6, "6-the-power-coupling", False),
        (6, "Running on backup power", 11, "11-sites-on-backup-power", True)]),
    ("Part III: Who waits longest", [
        (7, "Exposure", 7, "7-exposure", False),
        (8, "Social vulnerability", 8, "8-who-waits-longest", False),
        (9, "Mobile providers", 13, "13-do-counties-with-more-mobile-providers-recover-differently", True)]),
    ("Part IV: What the public record can and can't tell us", [
        (10, "Where the reports stop", 10, "10-what-the-public-record-misses", True),
        (11, "How complete the reports are", 14, "14-how-complete-are-the-fccs-public-reports", True),
        (12, "Did the rules help?", 9, "9-did-the-rules-help", False)]),
]
SUBSECTION_12 = ("Which falls below 5% first: cell-site outages or power outages?", "12-which-comes-back-first-power-or-cell-service")


def renumber(text: str, refs=PAGE_CHAPTER_REFS) -> str:
    for old, new in refs:
        if old not in text:
            raise ValueError(f"chapter reference not found (update PAGE_CHAPTER_REFS): {old}")
        text = text.replace(old, new)
    return text


def takeaways(r: dict) -> list:
    """'What it adds up to' (wording approved by Tim, 2026-11-25): (audience, text, the blocks its numbers come from).
    Every number is generated from results.json or the external check's table; a test checks that each appears in the
    chapter it comes from."""
    h4, c7, c5 = r["chapter_4"]["headlines"], r["chapter_7"], r["chapter_5"]["headlines"]["pooled_all_storms"]
    t50, t90 = h4["median_time_to_50pct_restored"], h4["n_storms_reaching_90pct_restored"]
    z = c7["by_wind_zone"]
    rho = r["chapter_6"]["headlines"]["comovement_at_as_of_time"]
    rc = r["v2_1_1_report_card"]["all_reports"]
    bk = r["v2_2_backup_power"]["headlines"]
    n_bk = len(bk["storms_collected"])
    _, ev, agree, compared = external_counts()
    rules = rules_wording(r["chapter_9"]["page_text"]["headline"]).split(":")[0]
    rules = rules.replace("The public reports can't yet show", "The reports can't yet show").replace("the FCC's ", "the ")
    hq = r["chapter_8"]["headlines"]["hazard_ratios"][Q4]
    n_causes = r["chapter_5"]["headlines"]["n_storms_with_causes"]["value"]
    first_cause = min(int(s["storm_key"][4:8]) for s in r["chapter_5"]["storms"])
    lr = r["v2_1_public_record_misses"]["headlines"]
    n_out, n_lr = lr["n_storms_with_sites_out_at_last_report"], lr["n_storms"]
    still = (f"In all {n_lr} storms" if n_out == n_lr else f"In {n_out} of {n_lr} storms") + (
        f", the last report still showed sites out ({lr['sites_out_at_last_reports_headline']['value']:,.0f} in total)")
    return [
        ("emergency managers",
         f"The first half of recovery is fast, and the last stretch is often not visible. Half of the cell sites out at "
         f"a storm's peak were back within a median of {f1(t50['value'], 0)} days, but only {t90['value']} of "
         f"{t90['n']} storms reached 90% restored before the FCC's reports ended. {still}.{peak_is_last_note(r)} "
         f"Exposure is "
         f"associated with much larger outages: counties inside a storm's 64-knot winds peaked at "
         f"{f1(z['inside 64 kt']['value'])}% of sites out, against {f1(z['outside 34 kt']['value'])}% outside its "
         f"34-knot winds.", [4, 10, 7]),
        ("carriers",
         f"In the {n_causes} storms whose reports print causes ({first_cause} on), most sites out are attributed to lost "
         f"power and lost backhaul, not damage to the site itself: power accounts for "
         f"{f1(c5['power']['value'])}% of reported site outages (site-reports, pooled), transport (backhaul) for {f1(c5['transport']['value'])}%, and site "
         f"damage for {f1(c5['damage']['value'])}% (95% interval {f1(c5['damage']['ci_low'])} to "
         f"{f1(c5['damage']['ci_high'])}). Within a storm, county-reports where a larger share of electricity customers "
         f"had no power tend to have a larger share of cell sites out (median rank correlation {f1(rho['value'], 2)}). These describe what the "
         f"reports record together; they do not show which measure would have kept sites up.", [5, 6]),
        ("regulators",
         f"The public record often ends before recovery is complete, and what it prints varies. Cause columns appear in "
         f"{rc['cause_columns']['count']} of {rc['cause_columns']['of']} reports, and backup-power counts for {n_bk} of "
         f"{n_bk + len(bk['storms_not_collected'])} storms. The FCC's own 2017 season summary differs from its daily "
         f"reports in {ev['differs']} of {compared} comparable figures. {rules}.", [14, 11, "external", 9]),
        ("researchers",
         f"The panel supports descriptive work, within known limits. Its counts agree with the FCC's own 2017 season "
         f"report in {agree} of {compared} comparable figures. Under the main model the most vulnerable SVI quartile's "
         f"hazard ratio is {f1(hq['value'], 2)} ({ci(hq, 2)}), consistent with no difference; the plan's sensitivity "
         f"displays bring the lower end down, {researcher_svi_bounds(r)}. Mobile-provider counts show no "
         f"consistent difference. Counties "
         f"leaving the reports are censored, not recovered, and the county bootstrap treats counties within a storm as "
         f"independent, so some intervals may be narrow.", ["external", 8, 13]),
    ]


def takeaways_section(r: dict) -> list:
    return ["## What it adds up to\n",
            *[f"- **For {who}:** {text}" for who, text, _ in takeaways(r)],
            "\nAssociations, not causes: each point repeats a finding stated, with its uncertainty, in its chapter.\n"]


def page_body(r: dict, mdata: dict, lookup: dict, methods: str) -> str:
    """The page in its 2026-11-25 order. Every block is the chapter's own text; only headings, numbers, the
    Exploratory tags, the takeaways and the external-check summary are placed here."""
    v1, v2 = chapter_blocks(r), v2_blocks(r)
    blocks = {**v1, **v2, "external": [external_check_paragraph()]}
    L = [*opening_section(r), map_section(mdata), "## The data {#1-the-question-and-the-data}\n", *v1[1]]
    for part, chapters in PARTS:
        L.append(f"## {part}\n")
        for num, title, key, anchor, exploratory in chapters:
            L.append(f"### {num}. {title} {{#{anchor}}}\n")
            if key == 10:  # the coverage heatmap first, then the reports' last day
                L += [*v1["1_heatmap"], EXPLORATORY_TAG, *v2[10]]
                continue
            if exploratory:
                L.append(EXPLORATORY_TAG)
            L += blocks[key]
            if key == 6:
                L += [f"#### {SUBSECTION_12[0]} {{#{SUBSECTION_12[1]}}}\n", EXPLORATORY_TAG, *v2[12]]
                L.append(why_text.power_box(r))
            if key == 8:
                L.append(why_text.svi_box(r))
            if key == 13:
                L.append(why_text.providers_box(r))
            if key == 11:
                L += why_text.backup_section(r)
            if key == 14:
                L.append(external_check_paragraph())
    L += takeaways_section(r)
    L.append(lookup_section(lookup))
    L.append(wireline_section())
    cut = methods.index("### Audit trail")
    c5 = r["chapter_5"]
    first = min(c5["storms"], key=lambda s: s["storm_key"][4:8] + s["storm_key"])
    L.append(methods[:cut].rstrip("\n") + "\n\n" + why_text.cause_field_limitations(
        r, first["storm"], int(first["storm_key"][4:8]), c5["fcc_multiple_causes_note_text"]) + "\n" + why_text.GAP_AUDIT
        + "\n")
    body = mark_shared_rows("\n".join(L), shared_storms(r))
    reader = renumber(body + "\n" + MARK + "\n" + tail_sections())  # the dated logs keep their numbers
    head, tail = reader.split(MARK)
    i = head.index("## Methods {#methods-data-and-licenses}")  # collapsed after renumbering (it reads the bold leads)
    head = head[:i] + collapse_methods(head[i:])
    return head + methods[cut:] + tail


MARK = "<!-- audit trail -->"

# 5.0.0 (Tim's decision, 2026-12-13): a storm whose figures all come from reports it shares with another storm
# (Nicholas, in the FCC's combined Ida and Nicholas reports) is marked in every table row, with this note under the
# table; separate from the dagger of a sum of state figures
SHARED_MARK = "\u2021"
SHARED_NOTE = (f"{SHARED_MARK} From FCC reports shared by Ida and Nicholas. Counties named only in Nicholas's notice are "
               "counted for Nicholas; counties named for both stay with Ida; no figure is split.")


def shared_storms(r: dict) -> set:
    """Storms whose peak figures carry report_shared_by_storms (results.json chapter_3; Nicholas)."""
    return {s["storm"] for s in r["chapter_3"]["storms"] if s["peak_sites_out"].get("report_shared_by_storms")}


def mark_shared_rows(text: str, storms: set) -> str:
    """Every markdown table row whose first cell is one of these storms gets the mark, and every table with such a row
    is followed by the note."""
    out, marked = [], False
    for ln in text.split("\n"):
        if ln.startswith("|"):
            first = ln[1:].split("|", 1)[0].strip()
            if first in storms:
                ln = ln.replace(f"| {first} |", f"| {first}{SHARED_MARK} |", 1)
                marked = True
        elif marked:
            out += ["", SHARED_NOTE]
            marked = False
        out.append(ln)
    if marked:
        out += ["", SHARED_NOTE]
    return "\n".join(out)

# Page usability (2026-11-25, no content change): the detailed methods, the external checks, the context tables,
# Related work and Sources sit in <details>, closed by default like the Audit trail. A method paragraph's bold lead
# moves into its <summary>, so the words and their order are unchanged once opened; the short methods notes below stay
# open. Anchors inside a closed section are opened by /static/js/page-sections.js (and every section opens for print).
METHODS_OPEN = ("Analysis plan.", "Data and licenses.", "Reproduce it.", "Datasheet.", "Disclosure.",
                "Also in the dataset.")
METHOD_LEAD = re.compile(r'^(?P<span>(?:<span id="[^"]+"></span>)?)(?P<tag>(?:\*Exploratory\.\* )?)\*\*(?P<lead>[^*]+?)\*\*'
                         r'[ ]?(?P<rest>.*)\Z', re.S)
EXCLUDED_LEAD = "Each report's flags and reasons are in the snapshot's"
EXCLUDED_SUMMARY = "Excluded reports"


def details(summary: str, body: str, cls: str) -> str:
    return f'<details class="{cls}" markdown="1">\n<summary>{summary}</summary>\n\n{body.strip()}\n\n</details>'


def collapse_methods(md: str) -> str:
    """The Methods block, each detailed paragraph group in a closed <details> headed by its own bold lead."""
    head, body = md.split("\n", 1)
    groups = []  # [lead match or None, [paragraphs]]
    for para in re.split(r"\n[ \t]*(?:\n[ \t]*)+", body.strip("\n")):  # any run of blank lines
        m = METHOD_LEAD.match(para)
        if m or para.startswith(EXCLUDED_LEAD) or not groups:
            groups.append([m, [para], para.startswith(EXCLUDED_LEAD)])
        else:
            groups[-1][1].append(para)
    out = [head, ""]
    for m, paras, excluded in groups:
        text = "\n\n".join(paras)
        if excluded:
            out.append(details(EXCLUDED_SUMMARY, text, "method-detail"))
        elif m is None or m["lead"] in METHODS_OPEN:
            out.append(text)
        else:
            tag = "<em>Exploratory.</em> " if m["tag"] else ""
            rest = "\n\n".join([m["rest"], *paras[1:]])
            out.append(details(f'{m["span"]}{tag}{m["lead"]}', rest, "method-detail"))
        out.append("")
    return "\n".join(out) + "\n"



def methods_section(r: dict, decisions: str, plan: str, validation: pd.DataFrame, excluded: pd.DataFrame) -> str:
    c7, c8 = r["chapter_7"], r["chapter_8"]
    bd = boundary_download()
    L = []
    add = L.append
    add("## Methods {#methods-data-and-licenses}\n")
    add(f"**Analysis plan.** The plan was committed on {PLAN_COMMIT['date']}, in the project's private "
        f"version-controlled repository (commit {PLAN_COMMIT['hash']}), before any recovery result was computed, and "
        f"after some figures had been seen while building and checking the parser (listed in "
        f"[`docs/analysis_plan.md`]({DATA_REPO}/blob/v{DATA_VERSION}/docs/analysis_plan.md)). The plan "
        f"file as committed is published in the data repository "
        f"(`docs/analysis_plan_as_committed_{PLAN_COMMIT['hash']}.md`), SHA-256 "
        f"`{PLAN_SHA256}`, so it can be checked against later changes.\n")
    add("**Reading the reports.** Each FCC report is read from its text file or, when that is incomplete, its PDF, and "
        "every county row is checked against a second reading of the PDF. County rows must sum to the report's printed "
        "totals; a report that fails after one round of parser fixes is excluded with its reason. Counties are mapped to "
        "FIPS codes with a checked exception list. The storm key is the NHC ID plus the DIRS activation date.\n")
    add("**Times and censoring.** A county or storm reaches a threshold at the first report from which it stays past it "
        "in every later report that includes it; the true time lies after the report before. A county that leaves the "
        f"reports while still out is censored, not recovered. {origin_sentence(r)}"
        + (f" {before_day0_sentence(r)}" if before_day0_sentence(r) else "") + "\n")
    o = c7["headlines"]["odds_ratios"]
    cal = c7["headlines"]["calibration_held_out"]
    add(f"**Exposure model (chapter 7), checked for calibration.** A binomial model of each county's peak share of "
        f"sites out on wind zone, "
        f"distance to the track and the storm's intensity at the nearest track point, with storm-clustered intervals. "
        f"Odds ratios: inside 64-knot winds {f1(o['zone_inside 64 kt']['value'])} ({ci(o['zone_inside 64 kt'])}), "
        f"50-64 knots {f1(o['zone_50-64 kt']['value'])} ({ci(o['zone_50-64 kt'])}), 34-50 knots "
        f"{f1(o['zone_34-50 kt']['value'])} ({ci(o['zone_34-50 kt'])}), log distance {f1(o['log1p_dist_km']['value'], 2)} "
        f"({ci(o['log1p_dist_km'], 2)}), per 10 knots {f1(o['wind_per_10kt']['value'], 2)} ({ci(o['wind_per_10kt'], 2)}). "
        f"Calibration on storms held out of the fit one at a time: slope {f1(cal['slope']['value'], 2)} "
        f"({ci(cal['slope'], 2)}; 1 is ideal), calibration-in-the-large {f1(cal['in_the_large']['value'], 2)} "
        f"({ci(cal['in_the_large'], 2)}; 0 is ideal), mean absolute error {f1(cal['mean_absolute_error_pct_points']['value'])} "
        f"percentage points.\n")
    add(table(["Decile of predicted share", "Storm-counties", "Mean predicted %", "Observed %"],
              [(d["bin"], d["n"], f1(d["mean_predicted_pct"]), f1(d["observed_pct"])) for d in cal["deciles"]]))
    add("\n[figure:fig-calibration]\n")
    m = c8["headlines"]["model"]
    add(f"\n**Waiting-time model (chapter 8).** A discrete-time hazard with a complementary log-log link over the "
        f"intervals between a county's reports (interval censoring), with exposure, storm fixed effects and "
        f"county-clustered intervals: {n0(m['n_intervals'])} intervals, {n0(m['n_events'])} events, "
        f"{n0(m['n_counties'])} counties, {len(m['storms_in_model'])} storms (two storms whose fixed effect cannot be "
        f"estimated stay in the raw tables). {optimizer_note(c8)}SVI quartiles are of the at-risk storm-counties' "
        f"national percentiles; on "
        f"the national cut points only "
        f"{c8['sensitivity']['national_svi_cut_points']['counts']['Q1 (least)']} storm-counties fall in the lowest "
        f"quartile.\n")
    add("**Sensitivity displays.** Each chapter's results in `results.json` include the plan's sensitivity displays: "
        "dropping one storm at a time; holding each county's sites served at its peak value; best and worst cases for "
        "censored counties; with and without low-coverage EAGLE-I counties; with and without flagged reports, and "
        "without reports with a serious flag; without the report kept by the state_total_missing rule; and EAGLE-I with "
        f"a missing record treated as zero. {overlap_sentence()} {single_report_sentence()}\n")
    add(f"**Intervals.** {BOOTSTRAP_METHODS}\n")
    add(f"**What the FCC's numbers measure.** {FCC_CAVEAT_SENTENCE} So the counts here describe the network, not how "
        f"many people lost service.\n")
    add(f"**EAGLE-I denominators.** {r['chapter_6']['page_text']['methods_denominator_note']}\n")
    add(f"**Mobile and fixed providers (chapter 13).** {bdc_methods_line()}\n")

    val = r["chapter_1"]["validation"]
    add("**Validation.** Every in-scope report was checked against its own printed totals: " +
        ", ".join(f"{n0(v)} {_status_label(k, v)}" for k, v in val["status_counts"].items()) +
        f". This work has not been peer reviewed; a hand-keyed validation sample is planned. Flags on the reports "
        f"used ({r['chapter_1']['headlines']['n_reports_used']['value']} reports in the panel; the chapter on how "
        f"complete the reports are counts all {r['chapter_1']['headlines']['n_reports_in_scope']['value']}), by type "
        f"(a report can carry several):\n")
    add(table(["Flag", "Kind", "Reports"], [(f["flag"], f["class"], f["n_reports"]) for f in val["flag_types_in_reports_used"]]))
    known = val["known_fcc_inconsistencies"]
    if known:
        add(f"\nThe known FCC inconsistenc{'y' if len(known) == 1 else 'ies'}, each checked against the PDF:")
    for k in known:
        head = re.search(r"headline ([\d.]+)% vs ([\d.]+)%", k["detail"])
        total = re.search(r"(\w[\w ]*?) (sites_served|sites_out|out_damage|out_transport|out_power|on_backup_power): "
                          r"printed total ([\d,]+) vs ([\d,]+) from its rows", k["detail"])
        if head:
            add(f"\n- {k['storm']}, {k['report_date']} ({k['doc_id']}): the headline states {head.group(1)}% of sites "
                f"out against {head.group(2)}% computed from its own totals; the computed share is used.")
        elif total:
            add(f"\n- {k['storm']}, {k['report_date']} ({k['doc_id']}): the printed {total.group(1)} total of "
                f"{TOTAL_COLUMN_WORDS[total.group(2)]} is {total.group(3)}, while its county rows, each confirmed in "
                f"the PDF, add up to {total.group(4)}; the rows are used.")
        else:
            raise ValueError(f"known FCC inconsistency with no page wording: {k['detail']}")
    add("\n" + external_check_details())
    add(f"\nEach report's flags and reasons are in the snapshot's "
        f"[`data/analysis/validation/validation_dirs.csv`]({DATA_REPO}/blob/v{DATA_VERSION}/data/analysis/validation/"
        f"validation_dirs.csv). Excluded reports:\n")
    if excluded.empty:  # 4.0.0: every report in scope passes
        add("None: every report in scope passes validation.\n")
    else:
        add(table(["Report", "Storm", "Date", "Reason"],
                  [(e.doc_id, e.storm_name, e.report_date, e.reason) for e in excluded.itertuples()]))
    add(f"\n**Data and licenses.** The cleaned county-report panel (DIRS fields only, with `out_unattributed` and "
        f"`out_overattributed` kept apart) is published under CC BY 4.0: "
        f"[download the CSV](/static/data/{PANEL_PUBLIC.name}). The code is MIT-licensed. FCC DIRS reports and NHC "
        f"tracks are public. EAGLE-I is CC BY 4.0 ({doi(EAGLEI_DOIS[0])}; dataset {doi(EAGLEI_DOIS[1])}; 2025 release "
        f"{doi(EAGLEI_DOIS[2])}); its \"customers\" are electricity meters. CDC/ATSDR SVI 2022, Census ACS 2022 and the "
        f"Census 2022 cartographic boundary file (map only; [{bd['url']}]({bd['url']}), downloaded {bd['when']}) are "
        f"public with attribution. FEMA OpenFEMA Disaster Declarations Summaries v2 "
        f"(https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries), accessed {fema_access()}: {OPENFEMA_DISCLAIMER} "
        f"The published panel keeps a column for whether a county had a FEMA declaration for that storm, as context for "
        f"reuse; no result on this page uses it. poweroutage.us is not used. The Olukola et al. (2026) dataset is used "
        f"only as a check and is not redistributed. FCC Broadband Data Collection public data (National Broadband Map, "
        f"[https://broadbandmap.fcc.gov/data-download](https://broadbandmap.fcc.gov/data-download)) were obtained through "
        f"the FCC's Public Data API under the FCC API terms of service accepted for the account, and are used for "
        f"provider counts only; no provider is named and the files are not redistributed. The map is drawn with D3 and topojson-client (ISC licence), served from this site. {CODE_LINE}\n")
    add(reproduce_line())
    add(context_tables_line())
    add(also_in_dataset_line())
    add(f"**Datasheet.** What the data can and cannot be used for, its known limitations and how it is maintained: "
        f"[`DATASHEET.md`]({DATA_REPO}/blob/v{DATA_VERSION}/DATASHEET.md) in the data repository.\n")
    add(f"**Disclosure.** {DISCLOSURE}\n")
    add("### Audit trail {#audit-trail}\n")  # the heading and its id stay, so links to the audit trail still work
    add(f"{PLAN_STATEMENT} {plan_seen_sentence()}\n")
    add(f"{DECISION_LOG_LINE}\n")
    return "\n".join(L)


WIRELINE = MODULES / "wireline_psap"
WIRELINE_INVENTORY = DOCS / "wireline_psap_inventory.csv"
AGGREGATE = "Subscribers out as reported in aggregate; not attributable to any provider."


def also_in_dataset_line() -> str:
    """Methods, About the data (5.0.0): what the cable/wireline figure is, its wording regimes, the 911 and context
    tables, with links. One number on the page uses the cable table (the peaks table's marked figures)."""
    inv = pd.read_csv(WIRELINE_INVENTORY, dtype=str, keep_default_na=False)
    fig = inv[inv.cable_printed == "y"]
    reg = inv.cable_wording.value_counts()
    return (f"**Also in the dataset.** From version {DATA_VERSION} the data repository also holds two things the same "
            f"reports print, read as printed and checked against each report's own figures. **Cable and wireline "
            f"subscribers out of service**: the number of subscribers whose telephone, television and/or internet "
            f"service from cable and wireline companies is out, all providers combined ({len(fig)} of the {len(inv)} "
            f"reports print a figure, for {fig.storm.nunique()} of {inv.storm.nunique()} storms). It is printed for "
            f"the whole reporting area or by state, never by county, and filing was voluntary before February 20, "
            f"2025. The reports define it three ways: \"users who get service from cable system or wireline providers\" "
            f"(2017; {reg.get('R1', 0)} reports), \"may include the loss of telephone, television, and/or Internet "
            f"services\" ({reg.get('R2', 0)}) and \"This includes the loss of ...\" ({reg.get('R3', 0)}); "
            f"{reg.get('none', 0)} reports print no definition. **911 call centres (PSAPs)**: their status, which all "
            f"{len(inv)} reports print. {AGGREGATE} Only one number on this page uses them: where a storm's peak "
            f"report prints the cable and wireline figure by state only, the peaks table gives the sum of those state "
            f"figures (marked {SUM_MARK}). The largest figure each storm's reports print, and an exploratory comparison "
            f"with power outages, are on the Explore page. "
            f"[`data/modules/wireline_psap/`]({DATA_REPO}/tree/v{DATA_VERSION}/data/modules/wireline_psap) · what each "
            f"report prints: [`docs/wireline_psap_inventory.csv`]({DATA_REPO}/blob/v{DATA_VERSION}/docs/"
            f"wireline_psap_inventory.csv) · the context tables: "
            f"[`data/analysis/context/`]({DATA_REPO}/tree/v{DATA_VERSION}/data/analysis/context).\n")


def lag_lines() -> str:
    """The lag's result as pre-registered, and the labelled sensitivity (Tim's decision, 2026-12-13), from results.json."""
    r = json.loads((OUTPUT / "results.json").read_text(encoding="utf-8"))["v5_0_cable_power_lag"]
    m, s = r["lag_t50_days"], r["sensitivity_zero_cable_series_excluded"]

    def signed(x):
        return f"{x:g}".replace("-", "\u2212")
    excl = _and([x.replace(" (", ", ").rstrip(")") for x in s["excluded"]])
    return (f"**Result** (as pre-registered): the median lag from each series' peak to its first report at or below "
            f"half of it, cable and wireline minus power, is {m['median']:.2f} days over the {m['n']} of "
            f"{r['n_series']} series where both reach half (from {signed(m['min'])} to {signed(m['max'])} days; positive: cable and "
            f"wireline came back later).\n\n"
            f"**Sensitivity.** Excluding series whose cable figure is zero in every report ({excl}): median "
            f"{s['lag_t50_days']['median']:.2f} days, {s['lag_t50_days']['n']} series; fixed-footprint median "
            f"{s['fixed_footprint_lag_t50_days']['median']:.2f}.")


def wireline_peaks() -> list[tuple]:
    """Each storm's largest cable/wireline figure as printed: (storm, year, figure, geography, report date, reports
    with a figure). Figures printed for different geographies are never added together."""
    c = pd.read_csv(WIRELINE / "cable_wireline.csv", dtype=str, keep_default_na=False)
    inv = pd.read_csv(WIRELINE_INVENTORY, dtype=str, keep_default_na=False)
    out = []
    # 5.0.0: a storm whose figures come only from reports it shares (Nicholas's Texas figures) has rows in the module
    # table but no inventory row of its own (the inventory keys each report to the manifest's storm)
    dates = pd.concat([inv[["storm", "report_date"]], c[["storm", "report_date"]]])
    for storm, g in dates.groupby("storm", sort=False):
        rows = c[(c.storm == storm) & (c.subscribers_out != "")]
        year = g.report_date.min()[:4]
        if rows.empty:
            out.append((storm, year, "not printed", "", "", "0"))
            continue
        top = rows.loc[rows.subscribers_out.astype(int).idxmax()]
        geo = ("whole area" if top.geography == "disaster area" else
               {v: k for k, v in STATE_ABBR.items()}.get(top.geography, top.geography))
        out.append((storm, year, ("at least " if top.at_least == "y" else "") + n0(int(top.subscribers_out)), geo,
                    top.report_date, str(rows.doc_id.nunique())))
    return sorted(out, key=lambda x: (x[1], x[4] or "9"))


def wireline_section() -> str:
    """Explore (5.0.0, Part B4): a per-storm table of the cable/wireline figures the reports print, with its source.
    No finding, no badge."""
    rows = wireline_peaks()
    return ("## Cable and wireline subscribers out, by storm {#cable-and-wireline-by-storm}\n\n"
            "The largest number of cable and wireline subscribers out of service that each storm's reports print. A "
            "report prints one figure for its whole reporting area or one per state; figures for different areas are "
            "not added together, so a state figure is the largest single state printed. "
            f"{AGGREGATE} Not a count of people, and not comparable with the cell-site figures.\n\n"
            + table(["Storm", "Largest figure printed", "Printed for", "Report", "Reports printing one"],
                    [(r[0], r[2], r[3], r[4], r[5]) for r in rows])
            + ("\n\nIrma's largest figure comes from a report the FCC later corrected: its report of September 15, "
               "2017 says \"one or more providers had previously filed multiple entries, resulting in double/triple "
               "counting number of subscribers\", and those entries were removed from that day on. The earlier figures "
               "are kept as printed. 'At least' figures (2017) are lower bounds, as printed."
               if any(r[0] == "Irma" for r in rows) else "")
            + f"\n\n{EXPLORATORY_TAG}\nEach storm's cable and wireline figure against power outages over the same "
            "reports and counties, each as a percent of its own peak (pre-registered 2026-12-13; `results.json` "
            "`v5_0_cable_power_lag`). It shows when each came back, not why.\n\n[figure:fig-cable-power]"
            + "\n\n" + lag_lines()
            + f"\n\nSource: FCC DIRS Communications Status Reports, \"Cable Systems and Wireline (Combined)\", as "
            f"printed; [`data/modules/wireline_psap/cable_wireline.csv`]({DATA_REPO}/blob/v{DATA_VERSION}/data/modules/"
            f"wireline_psap/cable_wireline.csv).\n")


# 5.0.0 (Tim's decision, 2026-12-13): the peaks table marks a cable figure that is the sum of a report's printed state
# figures (results.json cable_peak_basis "sum of printed states"); the note under the table says so
SUM_MARK = "†"


def context_tables_line() -> str:
    """Methods (3.2.0): what the context tables are, with no finding drawn from them (addendum 4.x-1)."""
    c = pd.read_csv(PROCESSED / "dirs_cable_wireline.csv", dtype=str, keep_default_na=False)
    f = pd.read_csv(PROCESSED / "fema_ia_county_storm.csv", dtype=str, keep_default_na=False)
    return (f"*Exploratory.* **Context tables.** The data repository (from version {CONTEXT_VERSION}) adds three "
            "descriptive tables under a written addendum committed before their sources were downloaded: cable and "
            f"wireline subscribers out as each report prints them ({c.doc_id.nunique()} reports, by area or state, "
            "with each printed previous-day figure checked against the previous report); FEMA Individual Assistance "
            f"by storm and county ({int((f.ia_declared == 'True').sum())} storm-counties with assistance declared; "
            f"OpenFEMA, used under its terms: {OPENFEMA_DISCLAIMER}); and NOAA NCEI Storm Events surge, flood and wind "
            "flags and damage by storm and county (the NCEI files themselves are not redistributed). None has been set "
            "against the cell-site outages. Since version 5.0.0 the cable and wireline table is built from the module "
            "described next, and it gives the peaks table's marked figures (the sum of a peak report's state figures). "
            f"[`data/analysis/context/` at version {CONTEXT_VERSION}, the version that added the context tables]"
            f"({DATA_REPO}/tree/v{CONTEXT_VERSION}/data/analysis/context).\n")


COVERAGE_ID = "storm-coverage-and-known-gaps"


def coverage_section() -> str:
    """The Coverage & gaps tab's summary (review should-fix, 2026-11-28): counts from docs/storm_inventory.csv and the
    gap audit's own headings, so the tab is readable without opening the files."""
    inv = pd.read_csv(DOCS / "storm_inventory.csv", dtype=str, keep_default_na=False)
    n = inv.status.value_counts()
    audit = (DOCS / "gap_audit_2026-11-28.md").read_text(encoding="utf-8")
    gaps = re.findall(r"^## \d+\. (.+)$", audit, re.M)

    # 4.0.1 (Tim, 2026-12-01): the Pacific-basin activations are out of scope for region, not other hazards
    pacific_reason = importlib.import_module("23_storm_inventory").PACIFIC_REASON
    pac = inv.reason.str.startswith(pacific_reason)
    inv = inv.assign(status=inv.status.where(~pac, "pacific"))
    n = inv.status.value_counts()

    def named(status):
        return [f"{e.event} ({e.year})" for e in inv[inv.status == status].itertuples()]
    words = {"included": "are in this dataset", "out of scope": "are other hazards, out of scope here",
             "pacific": "are in the Pacific basin, out of scope for region (outside the Gulf/Southeast study region)",
             "pending manual download": "are pending: their FCC pages or reports have not been read",
             "candidate module": "are candidate modules", "not retrievable": "cannot be obtained"}
    if set(n.index) - set(words):
        raise ValueError(f"docs/storm_inventory.csv has a status the page does not describe: {set(n.index) - set(words)}")
    parts = "; ".join(f"{n[k]} {words[k]}" for k in words if k in n)
    gone = "; ".join(f"{e.event} ({e.year}): {re.sub(r' \(Tim[^)]*\)', '', e.reason[0].lower() + e.reason[1:])}"
                     for e in inv[inv.status == "not retrievable"].itertuples())

    def pacific_item(e):
        note = e.reason[len(pacific_reason):].lstrip("; ")
        note = re.sub(r" \(Tim[^)]*\)", "", note)
        return f"{e.event} ({e.year})" + (f", whose {note}" if note else "")
    pacific_items = [pacific_item(e) for e in inv[inv.status == "pacific"].itertuples()]
    return (f"## Storm coverage and known gaps {{#{COVERAGE_ID}}}\n\n"
            f"The FCC's listing and the stored files give {len(inv)} events. Of these, {parts}.\n\n"
            f"- **Candidate modules:** {_and(named('candidate module'))}. Each would be added beside the existing "
            f"files, so no published value would change.\n"
            f"- **Pending (all Atlantic):** {_and(named('pending manual download'))}.\n"
            + (f"- **Pacific basin, out of scope for region:** {_and(pacific_items)}.\n" if pacific_items else "")
            + f"- **Cannot be obtained:** {gone}.\n\n"
            f"The gap audit records, for each of {len(gaps)} gaps, what was searched, what was found and not found, and "
            f"what has not been searched yet: {_and(gaps)}.\n")


def tail_sections() -> str:
    """Related work, Sources (with the former Method and Data sources boxes merged in), the How to cite marker,
    Download the data, and If this were your data (2026-11-25 restructure)."""
    L = []
    add = L.append
    add(coverage_section())
    add("## Related work\n")
    add(details("Show related work", "\n".join(f"- {c} {d}" for c, d in related_work_items()), "section-collapse"))
    add("")
    add("## Sources\n")
    add(details("Show sources", "\n".join(f"- {line}" for line in sources_list()), "section-collapse"))
    add("")
    add("## References\n")  # the works cited in "Why this happens", the backup-power section and the cause limitations
    add(details("Show references", "\n".join(f"- {line}" for line in why_text.REFERENCES), "section-collapse"))
    add("")
    add(CITE_MARKER)
    add("## Download the data\n")
    add(f"[Download the underlying data (CSV)](/static/data/{PANEL_PUBLIC.name}): the cleaned county-report panel, "
        f"CC BY 4.0. Every input, the code and the analysis-ready panel are in the data repository "
        f"([ts2427/when-the-network-goes-dark-data]({DATA_REPO})).\n")
    add("## If this were your data\n\nThe same approach turns scattered public status reports into a checked panel and "
        "answers how much went dark, how fast it came back, and what moved with it, with the uncertainty and the limits "
        "stated next to each number.\n")
    return "\n".join(L)


def link(url: str) -> str:
    return f"[{url}]({url})"


EAGLEI_AUTHORS_19 = ("Brelsford, C., Tennille, S., Myers, A., Chinthavali, S., Tansakul, V., Denman, M., Coletti, M., "
                     "Grant, J., Lee, S., Allen, K., Johnson, E., Huihui, J., Hamaker, A., Newby, S., Medlen, K., "
                     "Maguire, D., Dunivan Stahl, C., Moehl, J.,")  # APA 7: the first 19 authors, then ". . ." and the last


def sources_list() -> list:
    """Sources in APA 7 (3.2.1), each checked against its DOI or official page; the FCC's two storm reports moved here
    from Related work; CDC's suggested SVI citation, with its URL (one SVI URL everywhere) and the download date; the
    Census Data API notice."""
    return [
        f"{EAGLEI_AUTHORS_19} Redmon, D., . . . Bhaduri, B. (2024). A dataset of recorded electricity outages by United "
        f"States county 2014–2022. *Scientific Data, 11*, 271. {link('https://doi.org/' + EAGLEI_DOIS[0])}",
        f"{EAGLEI_AUTHORS_19} Redmond, D. P., . . . Bhaduri, B. (2026). *The Environment for Analysis of Geo-Located "
        "Energy Information's recorded electricity outages 2014-2025* (Version 4) [Data set]. figshare. "
        f"{link('https://doi.org/' + EAGLEI_DOIS[1] + '.v4')}",
        "Olukola, O., Addeh, O. D., Konan, E. A., & Rahimi, N. (2026). *The towers were standing: A cause decomposition "
        f"of cellular outages during Hurricane Helene* [Preprint]. arXiv. {link('https://doi.org/10.48550/arXiv.2609.10944')}",
        "Federal Communications Commission. (2017–2026). *Communications status reports for areas impacted by* [each "
        "storm] [Data set]. Disaster Information Reporting System. "
        f"{link('https://www.fcc.gov/disaster-information-reporting-system-dirs-0')}",
        "Federal Communications Commission, Public Safety and Homeland Security Bureau. (2018). *2017 Atlantic hurricane "
        "season impact on communications: Report and recommendations* (DOC-353805A1). "
        f"{link('https://docs.fcc.gov/public/attachments/DOC-353805A1.pdf')}",
        "Federal Communications Commission, Public Safety and Homeland Security Bureau. (2019). *October 2018 Hurricane "
        "Michael's impact on communications: Preparation, effect, and recovery* (PS Docket No. 18-339; DOC-357387A1). "
        f"{link('https://docs.fcc.gov/public/attachments/DOC-357387A1.pdf')}",
        "Federal Communications Commission. (2022). *Resilient networks; Mandatory Disaster Response Initiative* (Report "
        f"and order, FCC 22-50), adopted June 27, 2022. {link('https://docs.fcc.gov/public/attachments/FCC-22-50A1.pdf')} "
        "Compliance from May 1, 2024, per the FCC's MDRI page (https://www.fcc.gov/node/254876, accessed November 23, "
        "2026). Mandatory DIRS (FCC 24-5 and DA 25-74) from February 20, 2025 (Federal Register 2025-00495); FCC 26-34 "
        "adopted May 20, 2026 (Federal Register 2026-13155, 91 FR 39516, June 30, 2026).",
        "National Hurricane Center. (2026). *HURDAT2: Atlantic hurricane database, 1851–2025*, and GIS best track for "
        f"AL092026 [Data sets]. {link('https://www.nhc.noaa.gov/data/')}",
        "Federal Communications Commission. (2022–2026). *Broadband Data Collection: Provider summary by geography type* "
        "(releases of June 30, 2022, 2023, 2024 and 2026; provider counts, chapter 9) [Data set]. "
        f"{link('https://broadbandmap.fcc.gov/data-download')} Public Data API specification, revision 1.7 (June 8, "
        "2026).",
        # CDC's suggested citation, in CDC's own form, with its URL (one SVI URL everywhere, 3.2.1) and the download date
        "Centers for Disease Control and Prevention/Agency for Toxic Substances and Disease Registry/Geospatial "
        "Research, Analysis, and Services Program. CDC/ATSDR Social Vulnerability Index 2022 Database U.S. "
        f"{link(SVI_URL)} Accessed on {svi_access()}.",
        "U.S. Census Bureau. (2023). *American Community Survey 5-year estimates, 2018–2022*, and *2020 county "
        f"Gazetteer* [Data sets]. {link('https://api.census.gov')} {CENSUS_API_NOTICE}",
        "U.S. Census Bureau. (2023). *2022 cartographic boundary file, counties, 1:500,000* (Isaias map) [Data set]. "
        f"{link(boundary_download()['url'])}",
        "Federal Emergency Management Agency. (2026). *OpenFEMA Disaster Declarations Summaries v2* [Data set]. "
        f"{link('https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries')} Context tables: *Registration Intake "
        f"and Individuals Household Program v2*, {link('https://www.fema.gov/api/open/v2/RegistrationIntakeIndividualsHouseholdPrograms')}, "
        f"and *Housing Assistance Program Data - Renters v2*, {link('https://www.fema.gov/api/open/v2/HousingAssistanceRenters')}.",
        "NOAA National Centers for Environmental Information. (2026). *Storm Events Database: Bulk details files, "
        f"2017–2026* (context tables) [Data set]. {link('https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/')} "
        f"National Weather Service. *Zone-county correlation file* (bp16ap26). {link('https://www.weather.gov/gis/ZoneCounty')}",
    ]


def meta_description(r: dict) -> str:
    """The page's meta description (about 160 characters, 3.2.1), with the FCC's caveat in short."""
    n = r["chapter_1"]["headlines"]["n_storms"]["value"]
    t50 = r["chapter_4"]["headlines"]["median_time_to_50pct_restored"]["value"]
    text = (f"FCC reports on cell sites out in {n} Gulf hurricanes, 2017–2026: half back within {f1(t50, 0)} days of "
            f"the peak. Sites out are not people without service.")
    if not 120 <= len(text) <= 165:
        raise ValueError(f"meta description is {len(text)} characters; keep it near 160")
    return text


def work_summary(r: dict) -> str:
    h4 = r["chapter_4"]["headlines"]
    t50, t90 = h4["median_time_to_50pct_restored"], h4["n_storms_reaching_90pct_restored"]
    return (f"Cell-site outages and recovery in {r['chapter_1']['headlines']['n_storms']['value']} Gulf and Southeast "
            f"hurricanes, 2017–2026: half the sites out at the peak were back within a median of {f1(t50['value'], 0)} "
            f"days, only {t90['value']} of {t90['n']} storms with a report after their peak reach 90% before the FCC's "
            f"reports end, {'' if last_report_clause(r) else 'and '}county-reports with more electricity customers "
            f"without power tend to have more cell sites out{last_report_clause(r)}.")


def last_report_clause(r: dict) -> str:
    """The Work page's last clause (version-free since 3.0.0), generated from results.json."""
    if "v2_1_public_record_misses" not in r:
        return ""
    h = r["v2_1_public_record_misses"]["headlines"]
    n_out, n = h["n_storms_with_sites_out_at_last_report"], h["n_storms"]
    where = f"in all {n} storms" if n_out == n else f"in {n_out} of {n} storms"
    return (f", and {where} the FCC's last public report still showed cell sites out: "
            f"{h['sites_out_at_last_reports_headline']['value']:,.0f} in total")


def work_what(r: dict) -> str:
    """The Work card's "what it is" line (wording: Tim, 2026-11-25), numbers from results.json."""
    h1 = r["chapter_1"]["headlines"]
    return (f"Full study and open dataset: {h1['n_storms']['value']} storms and {h1['n_reports_used']['value']} FCC "
            f"reports, checked against a second extraction and their printed totals, released with a DOI.")


def update_work_entry(r: dict, path: Path = WORK_YAML) -> None:
    """Regenerate this page's summary and "what it is" lines in the site's Work list (numbers from results.json,
    never typed)."""
    lines = path.read_text(encoding="utf-8").split("\n")
    at = [i for i, ln in enumerate(lines) if ln.strip() == f'url: "{WORK_URL}"']
    if len(at) != 1:
        raise SystemExit(f"work.yaml: expected one entry with url {WORK_URL}, found {len(at)}")
    for key, value in (("summary", work_summary(r)), ("what", work_what(r))):
        j = next((i for i in range(at[0], min(at[0] + 8, len(lines))) if lines[i].lstrip().startswith(f"{key}:")),
                 None)
        if j is None:
            raise SystemExit(f"work.yaml: the {WORK_URL} entry has no {key} line")
        indent = lines[j][:len(lines[j]) - len(lines[j].lstrip())]
        lines[j] = f"{indent}{key}: {json.dumps(value, ensure_ascii=False)}"
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def _yaml(meta: dict) -> str:
    """Front matter as YAML with JSON-quoted scalars (YAML reads JSON strings); no YAML library needed."""
    def scalar(v):
        return json.dumps(v, ensure_ascii=False)
    out = []
    for k, v in meta.items():
        if isinstance(v, list):
            out.append(f"{k}:")
            for item in v:
                for i, (kk, vv) in enumerate(item.items()):
                    out.append(f"  {'- ' if i == 0 else '  '}{kk}: {scalar(vv)}")  # lists and dicts as JSON flow
        else:
            out.append(f"{k}: {scalar(v)}")
    return "\n".join(out) + "\n"


def front_matter(r: dict, figs: list) -> str:
    meta = {
        "draft": DRAFT, "title": "When the Network Goes Dark", "date": DATE, "updated": UPDATED,
        "summary": meta_description(r),
        # 2026-11-25: the Method, Data sources and Data boxes are merged into the page (Sources, Download the data);
        # the template puts How to cite at the page's marker
        "cite_inline": True,
        "toc": True,  # the site builds the "On this page" navigation from the headings (2026-11-25)
        "dataset": dataset_meta(r),
        "figures": figs,
        # the link preview (3.2.1)
        "og_image": f"/static/img/og/{SLUG}.png", "og_image_alt": og_alt(r),
        "og_image_width": OG_SIZE[0], "og_image_height": OG_SIZE[1],
    }
    return "---\n" + _yaml(meta) + "---\n"


# ---------------------------------------------------------------- snapshot --

def reproduce_line() -> str:
    return (f"**Reproduce it.** The inputs, code and outputs are in the data repository "
            f"[ts2427/when-the-network-goes-dark-data]({DATA_REPO}), archived on Zenodo. Version {DATA_VERSION} "
            f"produced every number on this page ([files at tag v{DATA_VERSION}]({REPO_URL})); cite it as "
            f"[doi:{CONCEPT_DOI}](https://doi.org/{CONCEPT_DOI}), version {DATA_VERSION} (the concept DOI, which "
            f"resolves to the latest version).{VERSION_DOI_TOKEN} `python run_all.py` rebuilds the panel and `results.json` from the archived "
            f"inputs, and a test checks the rebuilt files against the published ones byte for byte.\n")


def dataset_citations() -> dict:
    who = "Spivey, T. D. (2026)."
    return {"general": f"{who} {DATASET_TITLE} [Data set]. Zenodo. https://doi.org/{CONCEPT_DOI}",
            "version": f"{who} {DATASET_TITLE} (Version {DATA_VERSION}) [Data set]. Zenodo. "
                       f"https://doi.org/{VERSION_DOI or CONCEPT_DOI}"}


def dataset_meta(r: dict) -> dict:
    """Front-matter block for the How to cite box and the schema.org Dataset node. Every value from results.json,
    the published panel, the data package's field list or the Zenodo record checked on 2026-11-23."""
    step14 = importlib.import_module("14_data_repo")
    panel = pd.read_csv(PROCESSED / "dirs_county_day.csv", usecols=["report_date", "state"], dtype=str)
    n_storms = r["chapter_1"]["headlines"]["n_storms"]["value"]
    return {
        "name": DATASET_TITLE,
        "description": (f"County-by-report panel of FCC Disaster Information Reporting System (DIRS) cell-site outages "
                        f"for {n_storms} Atlantic storms in ten Gulf and Southeast states, "
                        f"{panel.report_date.min()[:4]}-{panel.report_date.max()[:4]}, each report checked against its "
                        f"printed totals, with the public inputs and the code that rebuild the panel and every number "
                        f"on the page. Cell sites as reported to the FCC; not a count of people without service."),
        "keywords": list(step14.KEYWORDS),  # the archive's keywords (CITATION.cff, .zenodo.json), 2026-11-25
        # 5.0.0 (FAIR): the archive's Library of Congress Subject Headings (manifest/subjects.csv, each checked on
        # id.loc.gov), written by the site build as schema.org DefinedTerms in about and keywords
        "subjects": [{"name": x["term"], "url": x["identifier"]} for x in step14.subjects()],
        "version": DATA_VERSION, "concept_doi": CONCEPT_DOI, "version_doi": VERSION_DOI, "repository": DATA_REPO,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "temporal_coverage": f"{panel.report_date.min()}/{panel.report_date.max()}",
        "spatial_coverage": sorted(panel.state.unique()),
        "variables": [{"name": n, "description": d, "unit": u} for n, _, d, u, _ in step14.PANEL_FIELDS],
        **({"distribution": {"url": ZENODO_FILE["url"], "bytes": ZENODO_FILE["bytes"], "format": "application/zip"}}
           if ZENODO_FILE else {}),
        # the page's own CSV of the panel (DIRS fields), a direct download for dataset search (2026-11-25)
        "panel_csv": {"path": "/static/data/" + PANEL_PUBLIC.name, "bytes": PANEL_PUBLIC.stat().st_size,
                      "format": "text/csv", "name": "County-report panel, DIRS fields only (CSV)"},
        "citations": dataset_citations(),
    }


POINTER_README = f"""# When the Network Goes Dark: moved

The code and data for *When the Network Goes Dark*
(https://thresholddatasciences.com/analysis/when-the-network-goes-dark/) now live in their own repository:

**{DATA_REPO}**

It holds every input (with source, URL, retrieval time and SHA-256), the pipeline, the published panel and
`results.json`, and a one-command rebuild that is tested against the published files. It is archived on Zenodo:

- Version {DATA_VERSION}, which produced the numbers on the page: https://doi.org/{VERSION_DOI or CONCEPT_DOI}
- All versions (resolves to the latest): https://doi.org/{CONCEPT_DOI}

The earlier snapshot that was here is in this repository's git history.
"""


def write_pointer(snapshot: Path = SNAPSHOT) -> Path:
    """Replace the old code snapshot with a README pointing to the data repository (publishing still stops if any
    report failed validation)."""
    if (pd.read_csv(OUTPUT / "validation_dirs.csv").status == "fail").any():
        raise ValueError("a report failed validation: not publishing")
    if snapshot.exists():
        shutil.rmtree(snapshot)
    snapshot.mkdir(parents=True)
    dest = snapshot / "README.md"
    dest.write_text(POINTER_README, encoding="utf-8", newline="\n")
    return dest


OG_IMAGE = SITE / "static" / "img" / "og" / f"{SLUG}.png"
OG_SIZE = (1200, 630)


def og_strapline(r: dict) -> str:
    h = {k: (v["value"] if isinstance(v, dict) else v) for k, v in r["chapter_1"]["headlines"].items()}
    return (f"{h['n_storms']} hurricanes · {h['n_reports_used']} FCC reports · "
            f"{str(h['first_report'])[:4]}–{str(h['last_report'])[:4]}")


def og_alt(r: dict) -> str:
    return (f"When the Network Goes Dark: {og_strapline(r).replace(' · ', ', ')}. A heatmap of the share of cell "
            "sites out in each storm's FCC reports, by day.")


def write_og_image(r: dict) -> None:
    """The page's link preview (3.2.1): 1200 x 630, the title, the strapline from results.json, and the coverage
    heatmap drawn from its verified figure CSV. Written without a timestamp, so a rebuild gives the same bytes."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    heat = pd.read_csv(FIG_DIR / "hurricane-coverage-heatmap.csv")
    order = list(dict.fromkeys(heat.storm))
    grid = heat.pivot_table(index="storm", columns="day", values="pct_out", aggfunc="max").reindex(order)
    ink, field, signal = "#0F2338", "#F2F4F6", "#C7621B"
    cmap = LinearSegmentedColormap.from_list("site", ["#FFFFFF", "#9FB6CC", "#2E5A88", ink])
    cmap.set_bad(field)
    w, h = OG_SIZE
    fig = plt.figure(figsize=(w / 100, h / 100), dpi=100, facecolor=field)
    fig.text(0.05, 0.86, "When the Network Goes Dark", fontsize=40, fontweight="bold", color=ink, va="top")
    fig.text(0.05, 0.72, og_strapline(r), fontsize=22, color=signal, va="top")
    fig.text(0.05, 0.08, "Share of cell sites out in each storm's FCC reports, by day · thresholddatasciences.com",
             fontsize=13, color="#51626F")
    ax = fig.add_axes([0.05, 0.16, 0.90, 0.46])
    ax.imshow(grid.to_numpy(dtype=float), aspect="auto", cmap=cmap, vmin=0, vmax=25, interpolation="nearest")  # 25%: readable at thumbnail size
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    OG_IMAGE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OG_IMAGE, dpi=100, facecolor=field, metadata={"Software": None})
    plt.close(fig)
    from PIL import Image
    if Image.open(OG_IMAGE).size != OG_SIZE:
        raise SystemExit(f"link preview is {Image.open(OG_IMAGE).size}, not {OG_SIZE}")


RELEASE_RECORD = FIG_DIR / "hurricane-release.json"


def _sha256(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


STORY_JSON = FIG_DIR / "hurricane-story.json"  # 4.0.1: the story page's text and values (src/story.py)
STORY_CSV_DIR = SITE / "static" / "data"
CITE_BIB = SITE / "static" / "data" / "hurricane-citation.bib"
CITE_RIS = SITE / "static" / "data" / "hurricane-citation.ris"
STORY_CHARTS = ("causes", "zones", "recovery", "timing", "peaks")
NL = chr(10)  # the newline written to generated files


def story_csv(name: str) -> Path:
    return STORY_CSV_DIR / f"hurricane-story-{name}.csv"


def write_story(r: dict) -> dict:
    """4.0.1 (Tim's redesign prompts): the story page's text, its values with their sources, and its charts' data."""
    story = importlib.import_module("story").build(r, DATA_VERSION, RELEASE_DATE_4_0_0, UPDATED)
    guard_page(json.dumps(story, ensure_ascii=False))
    for name in STORY_CHARTS:
        rows = story["charts"][name]
        with open(story_csv(name), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, list(rows[0]), lineterminator=NL)
            w.writeheader()
            w.writerows(rows)
    STORY_JSON.write_text(json.dumps(story, indent=1, ensure_ascii=False) + NL, encoding="utf-8", newline=NL)
    return story


def write_citations() -> None:
    """BibTeX and RIS for the data, from the same fields step 14 writes into CITATION.cff (title, author, version,
    concept DOI, year). The version DOI, set only in the site, is added by the site build."""
    year = RELEASE_DATE_4_0_0[:4]
    bib = ["@misc{spivey_network_goes_dark,", "  author    = {Spivey, Timothy D.},",
           f"  title     = {{{DATASET_TITLE}}},", f"  year      = {{{year}}},", f"  version   = {{{DATA_VERSION}}},",
           "  publisher = {Zenodo},", f"  doi       = {{{CONCEPT_DOI}}},",
           f"  url       = {{https://doi.org/{CONCEPT_DOI}}}", "}", ""]
    CITE_BIB.write_text(NL.join(bib), encoding="utf-8", newline=NL)
    ris = ["TY  - DATA", "AU  - Spivey, Timothy D.", f"TI  - {DATASET_TITLE}", f"PY  - {year}", f"ET  - {DATA_VERSION}",
           "PB  - Zenodo", f"DO  - {CONCEPT_DOI}", f"UR  - https://doi.org/{CONCEPT_DOI}", "ER  - ", ""]
    CITE_RIS.write_text(NL.join(ris), encoding="utf-8", newline=NL)


def write_release_record(figure_csvs: list) -> None:
    """content/data/hurricane-release.json (4.0.0, Tim's instruction, 2026-11-28): the data release this page is built
    from, the SHA-256 of the results.json the charts were made from and of the download, the download's row count,
    and the SHA-256 of every chart data file. The site's tools/check_release_data.py checks it, on a fresh clone of the
    site branch, against the data release's datapackage.json."""
    version = re.search(r'^VERSION = "([^"]+)"', (ROOT / "src" / "14_data_repo.py").read_text(encoding="utf-8"),
                        re.M).group(1)
    charts = sorted(figure_csvs)
    files = {f"content/data/{n}": _sha256(FIG_DIR / n) for n in charts}
    for path in (LOOKUP_JSON, MAP_JSON, STORY_JSON, *(story_csv(n) for n in STORY_CHARTS)):
        files[path.relative_to(SITE).as_posix()] = _sha256(path)
    with open(PANEL_PUBLIC, encoding="utf-8", newline="") as f:
        rows = sum(1 for _ in f) - 1
    record = {"data_release": version, "data_repository": DATA_REPO,
              "results_json_sha256": _sha256(OUTPUT / "results.json"),
              "download": {"path": PANEL_PUBLIC.relative_to(SITE).as_posix(),
                           "release_path": "data/analysis/dirs_county_day.csv", "rows": rows,
                           "sha256": _sha256(PANEL_PUBLIC)},
              "chart_data_sha256": files}
    RELEASE_RECORD.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8", newline="\n")


GUARD_TERMS = ["AI", "artificial intelligence", "assistant", "LLM", "language model", "Claude", "Anthropic", "ChatGPT",
               "employer", "cable operator", "works for"]


def guard_page(page: str) -> None:
    """The AI and employer terms (the site's page_guard.py also checks provider names in the built HTML)."""
    for no, line in enumerate(page.splitlines(), 1):
        for t in GUARD_TERMS:
            if re.search(rf"(?<![\w&-]){re.escape(t)}(?![\w&-])", line, re.I):
                raise SystemExit(f"page line {no} contains {t!r}; reword the source")


def main():
    r = json.loads((OUTPUT / "results.json").read_text(encoding="utf-8"))
    for i in range(1, 10):
        if f"chapter_{i}" not in r:
            raise SystemExit(f"results.json has no chapter_{i}: run step 10 first")
    rows = figure_rows(r)
    write_figure_csvs(rows)
    verified = verify_figure_csvs(rows)
    figs = figures_front_matter(verified, r)
    write_og_image(r)
    decisions = (ROOT / "docs" / "decisions.md").read_text(encoding="utf-8")
    plan = (ROOT / "docs" / "analysis_plan.md").read_text(encoding="utf-8")
    panel_public = pd.read_csv(PROCESSED / "dirs_county_day.csv", dtype={"fips": str}, keep_default_na=False,
                               na_values=[""])
    panel_public["time_flag"] = panel_public.time_flag.fillna("")
    lookup = lookup_data(r, panel_public)
    write_lookup(lookup)
    if not verify_lookup(r, panel_public):
        raise SystemExit("county lookup data does not match the published panel")
    mdata = map_data(r, panel_public)
    write_json(mdata, MAP_JSON)
    if not verify_map(r, panel_public):
        raise SystemExit("map data does not match the published panel")
    if not MAP_TOPO.exists():  # geometry depends only on the boundary file; rebuilt when removed
        write_json(map_topology(), MAP_TOPO)
    methods = methods_section(r, decisions, plan, pd.read_csv(OUTPUT / "validation_dirs.csv"),
                              pd.read_csv(OUTPUT / "excluded_reports.csv", keep_default_na=False))
    body = page_body(r, mdata, lookup, methods)
    page = front_matter(r, figs) + "\n" + body + "\n"
    # The page mentions neither AI nor the author's employer (Tim, 2026-11-28); AI_ASSISTANCE.md in the data
    # repository carries the AI disclosure. A hit stops the build with its page line. The site build runs the same
    # guard on the built HTML (threshold-site/page_guard.py).
    guard_page(page)
    PAGE.write_text(page, encoding="utf-8", newline="\n")
    PANEL_PUBLIC.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PROCESSED / "dirs_county_day.csv", PANEL_PUBLIC)
    pointer = write_pointer()
    update_work_entry(r)
    write_story(r)
    write_citations()
    write_release_record(list(rows))
    print(f"page: {PAGE.relative_to(SITE)} (draft: {str(DRAFT).lower()}); work.yaml summary regenerated")
    print("figures verified:", verified)
    print("snapshot replaced by a pointer:", pointer.relative_to(SITE))


if __name__ == "__main__":
    main()
