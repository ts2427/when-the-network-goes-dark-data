"""The story page (4.0.1, Tim's redesign prompts of 2026-11-29 and 2026-12-01): its text, and every number in it.

Called by step 11, which writes the result to the site as content/data/hurricane-story.json. Every number the story
page shows is registered here with the value it was formatted from and its source: a path into results.json
("results.json:chapter_5.headlines...value"), a cell of a data/derived/ or docs/ table ("data/derived/x.csv:row=...:col"),
or an operation on such sources (a sum, or a count over per-storm results). The site's tests check that every number
on the page is one of these, and recompute each from its sources.

The why-lines reuse claims already verified in data/raw/why_citations_2026-11-28.csv (src/why_layer.py), word for
word where quoted, with their citations; nothing new is cited. Neutral report voice.
"""
import csv
from pathlib import Path

from config import DOCS
from why_layer import _derived  # data/derived/ beside src/ here, beside code/ in the data repository

# Confidence rubric (redesign prompt 8.4), with the thresholds written in (Tim, 2026-12-01: "write the thresholds you
# actually used"). "Nearly all" = at least 90% of storms with data; "most" = at least two thirds. A check "passes" when
# the pattern keeps its direction (and, where a size is stated, stays within the stated range) in that display.
NEARLY_ALL, MOST = 0.90, 2 / 3
RUBRIC = [
    ("High", "●●●●", "The pattern appears in nearly all storms with data (at least 90%) and survives every sensitivity "
     "check. Its direction matches published mechanisms. Known data limits are unlikely to change its direction or "
     "rough size."),
    ("Moderate", "●●●○", "It appears in most storms (at least two thirds) and most checks (at least two thirds). The "
     "direction is probably right, but the size could change materially with better data."),
    ("Low", "●●○○", "Seen in some storms only (fewer than two thirds), or dependent on one modelling choice or small "
     "numbers. A lead to investigate, not a conclusion."),
    ("Inconclusive", "○○○○", "The data can't tell a pattern from no pattern. Reported because the absence is "
     "informative."),
]
RUBRIC_NOTE = "The label rates confidence in the finding, not the size of the effect."


def rate(storms_with: int, storms_n: int, checks_passed: int, checks_n: int) -> str:
    s, c = storms_with / storms_n, checks_passed / checks_n
    if s >= NEARLY_ALL and checks_passed == checks_n:
        return "High"
    if s >= MOST and c >= MOST:
        return "Moderate"
    return "Low"


def get(r: dict, path: str):
    x = r
    for k in path.split("."):
        x = x[int(k)] if isinstance(x, list) else x[k]
    return x


def table(rel: str) -> list:
    path = _derived(Path(rel).name) if rel.startswith("data/derived/") else DOCS / Path(rel).name
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def table_value(rel: str, panel: str, measure: str = None, col: str = "value") -> str:
    for row in table(rel):
        if row.get("panel") == panel and (measure is None or row.get("measure") == measure):
            return row[col]
    raise KeyError(f"{rel}: no row {panel!r} / {measure!r}")


class Values:
    """Every number the story page shows: key -> {display, value, source, op}."""

    def __init__(self, r: dict):
        self.r, self.v = r, {}

    def add(self, key, value, display, source, op="value"):
        if key in self.v and self.v[key]["display"] != display:
            raise ValueError(f"story value {key} registered twice with different displays")
        self.v[key] = {"display": display, "value": value, "source": source, "op": op}
        return display

    def res(self, key, path, fmt):
        value = get(self.r, path)
        return self.add(key, value, fmt(value), f"results.json:{path}")


def pct(x, d=1):
    return f"{x:.{d}f}%"


def num(x):
    return f"{int(round(x)):,}"


def days(x):
    return f"{x:g}" if float(x).is_integer() else f"{x:.2f}"


def build(r: dict, data_version: str, published: str, updated: str) -> dict:
    V = Values(r)
    h1 = "chapter_1.headlines"
    n_storms = V.res("n_storms", f"{h1}.n_storms.value", num)
    y0 = V.add("year_first", int(r["chapter_1"]["headlines"]["first_report"][:4]),
               r["chapter_1"]["headlines"]["first_report"][:4], f"results.json:{h1}.first_report", op="year")
    y1 = V.add("year_last", int(r["chapter_1"]["headlines"]["last_report"][:4]),
               r["chapter_1"]["headlines"]["last_report"][:4], f"results.json:{h1}.last_report", op="year")
    n_rep = V.res("n_reports_in_scope", f"{h1}.n_reports_in_scope.value", num)
    n_used = V.res("n_reports_used", f"{h1}.n_reports_used.value", num)
    n_cty = V.res("n_counties", f"{h1}.n_counties.value", num)

    # --- causes (Finding 1, tile 1)
    c5 = "chapter_5.headlines.pooled_all_storms"
    pw = V.res("cause_power", f"{c5}.power.value", pct)
    tr = V.res("cause_transport", f"{c5}.transport.value", pct)
    dm = V.res("cause_damage", f"{c5}.damage.value", pct)
    un = V.res("cause_unattributed", f"{c5}.unattributed.value", pct)
    ov = V.res("cause_overattributed", f"{c5}.overattributed.value", pct)
    pt_value = get(r, f"{c5}.power.value") + get(r, f"{c5}.transport.value")
    pt = V.add("cause_power_plus_transport", pt_value, pct(pt_value),
               [f"results.json:{c5}.power.value", f"results.json:{c5}.transport.value"], op="sum")
    n_cause = V.res("n_storms_causes", f"{c5}.power.n", num)
    cause_storms = r["chapter_5"]["storms"]
    first_cause_year = min(int(s["storm_key"].split("_")[1][:4]) for s in cause_storms)
    yc = V.add("year_first_causes", first_cause_year, str(first_cause_year),
               "results.json:chapter_5.storms[*].storm_key", op="min_year")
    dz = table_value("data/derived/cause_shares_sensitivity.csv", "without Delta and Zeta", col="damage")
    dm_nodz = V.add("cause_damage_without_delta_zeta", float(dz), pct(float(dz)),
                    "data/derived/cause_shares_sensitivity.csv:panel=without Delta and Zeta:damage", op="csv")
    # confidence basis: storms where power + transport is the majority of sites out; checks where it stays above 85%
    f1_storms = sum(1 for s in cause_storms
                    if s["pooled_over_reports"]["power"]["value"] + s["pooled_over_reports"]["transport"]["value"] >= 50)
    pt_dz = (float(table_value("data/derived/cause_shares_sensitivity.csv", "without Delta and Zeta", col="power"))
             + float(table_value("data/derived/cause_shares_sensitivity.csv", "without Delta and Zeta", col="transport")))
    sens5 = r["chapter_5"]["sensitivity"]
    pt_checks = [pt_dz] + [sens5[k]["pooled_all_storms"]["power"] + sens5[k]["pooled_all_storms"]["transport"]
                           for k in ("without_flagged_reports", "without_serious_flag_reports",
                                     "without_state_total_missing_reports")]
    f1_pass = sum(1 for x in pt_checks if x > 85)
    f1 = dict(storms_with=f1_storms, storms_n=len(cause_storms), passed=f1_pass, n_checks=len(pt_checks))

    # --- wind zones (Finding 2, tile 2)
    wz = "chapter_7.by_wind_zone"
    z64 = V.res("zone_inside_64", f"{wz}.inside 64 kt.value", pct)
    z64lo = V.res("zone_inside_64_lo", f"{wz}.inside 64 kt.ci_low", pct)
    z64hi = V.res("zone_inside_64_hi", f"{wz}.inside 64 kt.ci_high", pct)
    z50 = V.res("zone_50_64", f"{wz}.50-64 kt.value", pct)
    z34 = V.res("zone_34_50", f"{wz}.34-50 kt.value", pct)
    zout = V.res("zone_outside_34", f"{wz}.outside 34 kt.value", pct)
    zoutlo = V.res("zone_outside_34_lo", f"{wz}.outside 34 kt.ci_low", pct)
    zouthi = V.res("zone_outside_34_hi", f"{wz}.outside 34 kt.ci_high", pct)
    outs = [get(r, f"{wz}.outside 34 kt.value")]
    for panel in ("without storm-counties in a single report", "without the 102 Virginia counties new in 4.0.0",
                  "without all 131 Virginia rows of DOC-366524A1"):
        outs.append(float(table_value("docs/sensitivity_single_report_counties.csv", panel,
                                      "chapter 7: peak share of sites out, outside 34 kt (%)")))
    out_lo = V.add("zone_outside_34_check_min", min(outs), pct(min(outs)),
                   ["results.json:chapter_7.by_wind_zone.outside 34 kt.value",
                    "docs/sensitivity_single_report_counties.csv:measure=chapter 7: peak share of sites out, outside 34 kt (%)"],
                   op="min")
    out_hi = V.add("zone_outside_34_check_max", max(outs), pct(max(outs)),
                   ["results.json:chapter_7.by_wind_zone.outside 34 kt.value",
                    "docs/sensitivity_single_report_counties.csv:measure=chapter 7: peak share of sites out, outside 34 kt (%)"],
                   op="max")
    drops = r["chapter_7"]["sensitivity"]["drop_one_storm_odds_ratios"]
    keys = ["zone_inside 64 kt", "zone_50-64 kt", "zone_34-50 kt"]
    ordered = sum(1 for d in drops.values() if d[keys[0]] > d[keys[1]] > d[keys[2]] > 1)
    alt_or = []
    for rel, panels in (("docs/sensitivity_single_report_counties.csv",
                         ["without storm-counties in a single report", "without the 102 Virginia counties new in 4.0.0",
                          "without all 131 Virginia rows of DOC-366524A1"]),
                        ("data/derived/sensitivity_helene_milton_overlap.csv",
                         ["without the 47 Helene-Milton overlap counties (of Milton's 52)"])):
        for panel in panels:
            o = [float(table_value(rel, panel, f"chapter 7: odds ratio {k}")) for k in keys]
            alt_or.append(o[0] > o[1] > o[2] > 1)
    f2 = dict(storms_with=ordered, storms_n=len(drops), passed=sum(alt_or), n_checks=len(alt_or))

    # --- recovery (Finding 3, tile 3)
    c4 = "chapter_4.headlines"
    t50 = V.res("t50", f"{c4}.median_time_to_50pct_restored.value", days)
    t50lo = V.res("t50_lo", f"{c4}.median_time_to_50pct_restored.ci_low", lambda x: f"{x:.2f}")
    t50hi = V.res("t50_hi", f"{c4}.median_time_to_50pct_restored.ci_high", lambda x: f"{x:.1f}")
    t50n = V.res("t50_n", f"{c4}.median_time_to_50pct_restored.n", num)
    r90lo = V.res("reach90_min", f"{c4}.n_storms_reaching_90pct_restored.min", num)
    r90hi = V.res("reach90_max", f"{c4}.n_storms_reaching_90pct_restored.max", num)
    lr = "v2_1_public_record_misses.headlines"
    last_n = V.res("storms_out_at_last_report", f"{lr}.n_storms_with_sites_out_at_last_report", num)
    last_sites = V.res("sites_out_at_last_reports", f"{lr}.sites_out_at_last_reports_all_storms.value", num)
    reach50 = get(r, f"{c4}.n_storms_reaching_50pct_restored.min")  # the lower of the two bounds
    drop50 = r["chapter_4"]["headlines"]["drop_one_storm_median_time_to_50pct_restored"]
    t50v = get(r, f"{c4}.median_time_to_50pct_restored.value")
    alt50 = [float(table_value("docs/sensitivity_single_report_counties.csv", p,
                               "chapter 4: median time to 50% restored (days since peak)"))
             for p in ("without storm-counties in a single report", "without the 102 Virginia counties new in 4.0.0",
                       "without all 131 Virginia rows of DOC-366524A1")]
    alt50.append(float(table_value("data/derived/sensitivity_helene_milton_overlap.csv",
                                   "without the 47 Helene-Milton overlap counties (of Milton's 52)",
                                   "chapter 4: median time to 50% restored (days since peak)")))
    alt50.append(min(drop50.values()))
    alt50.append(max(drop50.values()))
    f3 = dict(storms_with=reach50, storms_n=get(r, f"{c4}.median_time_to_50pct_restored.n"),
              passed=sum(1 for x in alt50 if x == t50v), n_checks=len(alt50))

    # --- power and cell timing (Finding 4)
    o = "v2_3_power_cell_timing.headlines.orders"
    cf = V.res("cell_first", f"{o}.cell_first.count", num)
    pf = V.res("power_first", f"{o}.power_first.count", num)
    same = V.res("same_report", f"{o}.same_report.count", num)
    und = V.res("undetermined", f"{o}.undetermined.count", num)
    n_sc = V.res("timing_n", "v2_3_power_cell_timing.headlines.n", num)
    n_ts = V.res("timing_n_storms", "v2_3_power_cell_timing.headlines.n_storms", num)
    worst_value = get(r, f"{o}.power_first.count") + get(r, f"{o}.undetermined.count")
    worst = V.add("power_first_if_all_undetermined", worst_value, num(worst_value),
                  [f"results.json:{o}.power_first.count", f"results.json:{o}.undetermined.count"], op="sum")
    by = r["v2_3_power_cell_timing"]["by_storm"]
    decided = [s for s in by.values() if s["cell_first"] + s["power_first"] > 0]
    f4_storms = sum(1 for s in decided if s["cell_first"] >= s["power_first"])
    ts = r["v2_3_power_cell_timing"]["sensitivity"]
    f4_checks = [ts[k]["orders"]["cell_first"]["count"] > ts[k]["orders"]["power_first"]["count"]
                 for k in ("threshold_10pct", "first_crossing", "without_low_or_unknown_coverage",
                           "without_serious_flag_reports")]
    f4_checks.append(get(r, f"{o}.cell_first.count") > worst_value)  # every undetermined storm-county power-first
    f4 = dict(storms_with=f4_storms, storms_n=len(decided), passed=sum(f4_checks), n_checks=len(f4_checks))

    # --- storm to storm (Finding 5)
    c3 = "chapter_3.headlines"
    med_peak = V.res("median_peak", f"{c3}.median_peak_pct_out.value", pct)
    min_peak = V.res("min_peak", f"{c3}.median_peak_pct_out.min", lambda x: pct(x, 2))
    max_peak = V.res("max_peak", f"{c3}.median_peak_pct_out.max", pct)
    max_storm = r["chapter_3"]["headlines"]["largest_peak_pct_out"]["storm"]
    max_storm_n = V.res("max_peak_counties", f"{c3}.largest_peak_pct_out.n", num)
    most_sites_storm = r["chapter_3"]["headlines"]["largest_peak_sites_out"]["storm"]
    most_sites = V.res("most_sites_out", f"{c3}.largest_peak_sites_out.value", num)
    alt_med = [float(table_value("docs/sensitivity_single_report_counties.csv", p,
                                 "chapter 3: median storm peak % out (headline)"))
               for p in ("without storm-counties in a single report", "without the 102 Virginia counties new in 4.0.0",
                         "without all 131 Virginia rows of DOC-366524A1")]
    alt_med.append(float(table_value("data/derived/sensitivity_helene_milton_overlap.csv",
                                     "without the 47 Helene-Milton overlap counties (of Milton's 52)",
                                     "chapter 3: median storm peak % out (headline)")))
    med_lo = V.add("median_peak_check_min", min(alt_med), pct(min(alt_med)),
                   ["docs/sensitivity_single_report_counties.csv:measure=chapter 3: median storm peak % out (headline)",
                    "data/derived/sensitivity_helene_milton_overlap.csv:measure=chapter 3: median storm peak % out (headline)"],
                   op="min")
    med_hi = V.add("median_peak_check_max", max(alt_med), pct(max(alt_med)),
                   ["docs/sensitivity_single_report_counties.csv:measure=chapter 3: median storm peak % out (headline)",
                    "data/derived/sensitivity_helene_milton_overlap.csv:measure=chapter 3: median storm peak % out (headline)"],
                   op="max")
    mv = get(r, f"{c3}.median_peak_pct_out.value")
    f5_checks = [abs(x - mv) / mv <= 0.10 for x in alt_med]  # "size could change materially": more than 10%

    # --- what didn't show up (Finding 6), with Question 5
    hr = "chapter_8.headlines.hazard_ratios.svi_Q4 (most)"
    hr_v = V.res("svi_hr", f"{hr}.value", lambda x: f"{x:.2f}")
    hr_lo = V.res("svi_hr_lo", f"{hr}.ci_low", lambda x: f"{x:.2f}")
    hr_hi = V.res("svi_hr_hi", f"{hr}.ci_high", lambda x: f"{x:.2f}")
    hf = "chapter_8.sensitivity.without_flagged_reports.hazard_ratios.svi_Q4 (most)"
    hf_v = V.res("svi_hr_unflagged", f"{hf}.value", lambda x: f"{x:.2f}")
    hf_lo = V.res("svi_hr_unflagged_lo", f"{hf}.ci_low", lambda x: f"{x:.2f}")
    hf_hi = V.res("svi_hr_unflagged_hi", f"{hf}.ci_high", lambda x: f"{x:.2f}")
    bp = "chapter_9.by_period.time_to_50pct_restored"
    periods = r["chapter_9"]["periods"]
    rule_items = []
    for p in ("P0", "P1", "P2", "P3"):
        d = r["chapter_9"]["by_period"]["time_to_50pct_restored"][p]
        n = V.res(f"rule_{p}_n", f"{bp}.{p}.n_storms", num)
        if d["n_storms"] == 0:
            rule_items.append((p, periods[p]["label"], n, None))
        else:
            rule_items.append((p, periods[p]["label"], n, V.res(f"rule_{p}_median", f"{bp}.{p}.median", days)))
    coincided = r["chapter_9"]["wording"]["coincided_wording_allowed"]

    # ------------------------------------------------------------------ text
    k = round(pt_value / 10)
    nine_in_ten = (f"Nearly {V.add('tile1_k', k, str(k), f'results.json:{c5}.power.value + transport', op='round_tenths')}"
                   f" in {V.add('ten', 10, '10', 'denominator of a k-in-10 share', op='constant')}") if pt_value < k * 10         else f"{k} in 10"
    z64_whole = V.add("tile2_inside_whole", int(get(r, f"{wz}.inside 64 kt.value")),
                      str(int(get(r, f"{wz}.inside 64 kt.value"))), f"results.json:{wz}.inside 64 kt.value", op="floor")
    if get(r, f"{wz}.outside 34 kt.value") >= 1:
        raise ValueError("tile 2 says outside the 34-kt radius stayed under 1%; it no longer does")
    under = V.add("tile2_under", 1, "1", f"results.json:{wz}.outside 34 kt.value", op="bound_above")
    rate1 = rate(f1["storms_with"], f1["storms_n"], f1["passed"], f1["n_checks"])
    rate2 = rate(f2["storms_with"], f2["storms_n"], f2["passed"], f2["n_checks"])
    rate3 = rate(f3["storms_with"], f3["storms_n"], f3["passed"], f3["n_checks"])
    rate4 = rate(f4["storms_with"], f4["storms_n"], f4["passed"], f4["n_checks"])
    # Finding 5 rates the median value: its checks are whether the median moves by 10% or less
    rate5 = "High" if all(f5_checks) else "Moderate"

    def basis(f, phrase):
        """Plain words (Tim, 2026-12-01): what holds, in how many storms, then the checks."""
        a = V.add(f"basis_{f['storms_n']}_{f['storms_with']}", f["storms_with"], str(f["storms_with"]),
                  "story.py: count over per-storm results (see confidence)", op="count")
        b = V.add(f"basis_n_{f['storms_n']}", f["storms_n"], str(f["storms_n"]),
                  "story.py: count over per-storm results (see confidence)", op="count")
        c = V.add(f"basis_checks_{f['n_checks']}_{f['passed']}", f["passed"], str(f["passed"]),
                  "story.py: count over sensitivity displays (see confidence)", op="count")
        d = V.add(f"basis_checks_n_{f['n_checks']}", f["n_checks"], str(f["n_checks"]),
                  "story.py: count over sensitivity displays (see confidence)", op="count")
        return f"{phrase} ({a} of {b}) · {c} of {d} checks"

    summary = (f"In {n_storms} Gulf and Southeast hurricanes from {y0} to {y1}, cell towers mostly stayed standing. "
               "They went quiet when they lost power or their link to the network. Outages were heaviest where the "
               f"strongest winds hit, and half had cleared within about {t50} days, though in every storm the FCC's "
               "reports ended before every site was back.")

    findings = [
        dict(n=1, short="Towers stand; they go quiet",
             headline="Most cell sites reported out had lost power or their network link, not their tower.",
             confidence=rate1, basis=basis(f1, "power or backhaul is most of the outages, by storm with cause data"),
             chart="causes",
             chart_title=f"Share of cell sites out by cause the provider reported, {n_cause} storms with cause data, "
                         f"{yc}–{y1}, % of site outages (site-reports pooled)",
             lead=(f"Power accounted for {pw} of reported site outages, transport (backhaul) for {tr} and damage to "
                   f"the site for {dm}; {un} were unattributed (no cause given), and {ov} were over-attributed "
                   "(more causes than sites, shown apart and never netted)."),
             mechanism=("Most cell sites have batteries that \"can power the cell sites for four to eight hours\", and "
                        "the use of fixed generators \"varies by company and by site\" (FCC, 2025a); after Hurricane "
                        "Michael, the FCC's report, citing one provider's comments, says \"aerial fiber was most susceptible to damage "
                        "during the hurricane\" (FCC, 2019)."),
             watch_out=(f"Causes are the providers' own codes; without Delta and Zeta, damage falls from {dm} to "
                        f"{dm_nodz}."),
             details="finding-1-details"),
        dict(n=2, short="The strongest winds do the damage",
             headline=("Inside a storm's hurricane-force winds, about a third of sites were out at peak; outside its "
                       f"storm-force winds, under {under}%."),
             confidence=rate2, basis=basis(f2, "holds with any one storm left out"),
             chart="zones",
             chart_title=(f"Peak share of cell sites out by wind zone, {n_storms} storms, {y0}–{y1}, % of sites "
                          "served, with 95% intervals"),
             lead=(f"At their peak report, {z64} of sites served were out inside the 64-knot radius ({z64lo} to "
                   f"{z64hi}), {z50} between 50 and 64 knots, {z34} between 34 and 50 knots, and {zout} outside the "
                   f"34-knot radius ({zoutlo} to {zouthi})."),
             mechanism=("After Hurricane Michael the FCC's report, citing one provider's comments, says \"aerial fiber "
                        "was most susceptible to damage "
                        "during the hurricane (e.g., wind damage, trees on wires)\" (FCC, 2019); after Katrina, \"the "
                        "duration of power outages far outlasted most generator fuel reserves\" (FCC, 2007). Wind is "
                        "not the only hazard: Helene \"drove more than 400 miles inland\" (Andrews, 2026)."),
             watch_out=(f"The wind radius is a storm's maximum extent in each quadrant, not a wind measured in each "
                        f"county; the outside share stays between {out_lo} and {out_hi} across the checks."),
             details="finding-2-details"),
        dict(n=3, short="A fast start and a long tail",
             headline=(f"Half of outages cleared in a median of {t50} days; the reports often ended before nine in ten "
                       "were back."),
             confidence=rate3, basis=basis(f3, "half back within the reports, by storm"),
             chart="recovery",
             chart_title=(f"Share of peak cell sites out that were back, by day since each storm's peak, {t50n} "
                          f"storms, {y0}–{y1}, %"),
             lead=(f"The median time for half of a storm's peak outages to clear was {t50} days (95% interval "
                   f"{t50lo} to {t50hi}, {t50n} storms). Only {r90lo} to {r90hi} of {t50n} storms reached nine in ten "
                   f"back before the reports ended, and in all {last_n} storms the "
                   f"FCC's last public report still showed sites out, {last_sites} in total."),
             mechanism=("In Bay County after Hurricane Michael, power-caused outages fell faster than backhaul-caused "
                        "ones, and backhaul outages \"began to increase in the days following the storm\" as recovery "
                        "crews cut fiber; the power company told the FCC it had cut newly installed fiber \"four (4) "
                        "times\" (FCC, 2019)."),
             watch_out="Reports end when the FCC deactivates the system, so the last sites coming back are not seen.",
             details="finding-3-details"),
        dict(n=4, short="Power and cell outages move together",
             headline=("Cell outages rose and fell with power outages; where the order could be told, cell outages "
                       "cleared first more often."),
             confidence=rate4, basis=basis(f4, "cell outages cleared first at least as often, by storm"),
             chart="timing",
             chart_title=(f"Which fell below 5% first, cell outages or power outages, {n_sc} storm-counties in "
                          f"{n_ts} storms, {y0}–{y1}, storm-counties"),
             lead=(f"Cell outages fell below 5% of sites first in {cf} storm-counties and power outages below 5% of "
                   f"customers first in {pf}; both fell in the same report in {same}, and the order could not be "
                   f"determined in {und}. The two are measured on different scales (sites, electricity meters), so "
                   "this is not the order in which people got service back."),
             mechanism=("Generators are \"easier to pre-deploy and activate\", the FCC's report says, citing one "
                        "provider's filing (FCC, 2019); providers also deploy "
                        "cells on wheels. No published evidence was found that utilities systematically put cell sites "
                        "at the front of the restoration queue."),
             watch_out=(f"If all {und} undetermined storm-counties were power-first, power-first would lead, {worst} "
                        f"to {cf}."),
             details="finding-4-details"),
        dict(n=5, short="Every storm is different",
             headline=("The typical storm peaked near one in ten sites out, but peaks ranged from almost none to "
                       "over a quarter."),
             confidence=rate5, basis=(f"{n_storms} storms · the median ranges from {med_lo} to {med_hi} across the "
                                      "checks; the spread itself is not in doubt"),
             chart="peaks",
             chart_title=f"Peak share of cell sites out, by storm, {y0}–{y1}, % of sites served (counties in the report)",
             lead=(f"The median storm peaked at {med_peak} of sites served out, from {min_peak} to {max_peak} "
                   f"({max_storm}, {max_storm_n} counties). {most_sites_storm} had the most sites out: {most_sites}."),
             mechanism=("Track, size, strength at landfall and the population in the path differ from storm to storm; "
                        "Milton fell mostly on counties Helene had just hit."),
             watch_out=(f"The median storm peak ranges from {med_lo} to {med_hi} across the checks (Helene–Milton "
                        "overlap; single-report counties)."),
             details="finding-5-details", added_after_plan=True),
        dict(n=6, short="What didn't show up",
             headline=("Recovery showed no consistent difference by a county's social vulnerability or by how many "
                       "mobile providers serve it."),
             confidence="Inconclusive", basis="No consistent pattern across storms or checks",
             chart=None,
             items=[
                 (f"Social vulnerability: under the main model the most vulnerable quartile's hazard ratio is {hr_v} "
                  f"({hr_lo} to {hr_hi}), and {hf_v} ({hf_lo} to {hf_hi}) without any flagged report."),
                 ("Mobile providers: in storms from 2022 on, counties served by more mobile providers did not show a "
                  "consistent difference in how long cell outages took to fall below 5% of sites."),
                 ("The FCC's rules: the public reports can't yet show whether the 2024–2025 rules coincided with any "
                  "change in recovery. Median days for half of peak outages to clear, by rule period: "
                  + "; ".join(f"{p}, {label}: " + (f"{n} {'storm' if n == '1' else 'storms'}, {m} days" if m
                                                     else "no storm")
                              for p, label, n, m in rule_items) + "."
                  + ("" if coincided else " The plan's red flags are triggered, so no statement of change is made.")
                  + " This comparison is descriptive; storms differ too much, and there are too few per period, to "
                    "attribute any difference to the rules."),
             ],
             mechanism=("Providers in a county often depend on the same towers, utility poles, fiber routes, electric "
                        "feeders and roads, so one cut can take several networks down at once (a common-mode failure; "
                        "a plausible explanation, not a finding). County data can't show which people lost service."),
             watch_out="No difference found is not the same as no difference: the data can't rule out a slowdown.",
             details="finding-6-details", added_after_plan=True),
    ]
    tiles = [
        dict(heading="Why sites went dark", figure=nine_in_ten,
             label=f"of site outages: power or backhaul, {yc}–{y1}", definition="glossary-cause",
             finding=1, value=pt),
        dict(heading="Where it hit hardest", figure=f"{z64_whole}% vs <{under}%",
             label="peak sites out, inside vs outside storm winds", definition="glossary-wind-radii",
             finding=2, value=f"{z64} vs {zout}"),
        dict(heading="How fast it came back", figure=f"{t50} days",
             label=f"median for half of outages to clear, {t50n} storms", definition="glossary-time-to-half",
             finding=3, value=t50),
    ]
    asks = dict(
        question=("How do cellular networks fail and recover when hurricanes hit the U.S. Gulf and Southeast, and what "
                  "does the FCC's public outage record show, and fail to show, about it?"),
        items=[  # the plan's five questions in plain words; the section stays within 70 words (Tim, 2026-12-01)
            ("How much goes dark, and for how long?", [3, 5]),
            ("Why do cell sites go dark?", [1]),
            ("Do cell and power outages move together?", [4]),
            ("Do wind and vulnerability relate to how long counties wait?", [2, 6]),
            ("Did the 2022–2025 rules coincide with faster recovery?", [6]),
        ])
    caveat = ("These are provider-reported counts of cell sites out, in the counties the FCC listed for each storm. A "
              "site out is not the same as people without service, and in every storm the FCC's reports ended before "
              "every site was back.")
    how_made = (f"The FCC's Disaster Information Reporting System status reports for {n_storms} hurricanes and "
                f"tropical storms, {y0}–{y1}, were compiled ({n_rep} reports in scope; {n_used} with county rows in "
                f"the study states; {n_cty} counties). The county outage tables were linked to power outages (DOE "
                "EAGLE-I), storm wind fields (NOAA HURDAT2) and social vulnerability (CDC SVI 2022). Every county row "
                "was checked by script against a second, separately coded extraction and against the reports' printed "
                "totals. This work has not been peer reviewed.")
    charts = chart_data(r, n_storms)
    return dict(version=data_version, published=published, updated=updated, summary=summary, asks=asks,
                sensitivity=sensitivity_table(r), plan_questions=plan_questions(),
                tiles=tiles, caveat=caveat, how_made=how_made, findings=findings, charts=charts,
                rubric=dict(levels=RUBRIC, note=RUBRIC_NOTE, nearly_all=NEARLY_ALL, most=MOST),
                confidence_basis=dict(f1=f1, f2=f2, f3=f3, f4=f4, f5=dict(checks_within_10pct=sum(f5_checks),
                                                                           n_checks=len(f5_checks))),
                values=V.v)


def chart_data(r: dict, n_storms: str) -> dict:
    """Rows for each story chart; step 11 writes each to static/data/hurricane-story-<name>.csv."""
    c5 = r["chapter_5"]["headlines"]["pooled_all_storms"]
    causes = [{"cause": k, "pct_of_sites_out": round(c5[k]["value"], 4)}
              for k in ("power", "transport", "damage", "unattributed")]
    causes.append({"cause": "overattributed (shown apart, never netted)",
                   "pct_of_sites_out": round(c5["overattributed"]["value"], 4)})
    wz = r["chapter_7"]["by_wind_zone"]
    zones = [{"wind_zone": k, "peak_pct_out": round(v["value"], 4), "ci95_low": round(v["ci_low"], 4),
              "ci95_high": round(v["ci_high"], 4), "storm_counties": v["n"]}
             for k, v in wz.items()]
    rec = []
    for s in r["chapter_4"]["storms"]:
        for p in s.get("curve", []):
            rec.append({"storm": s["storm"], "days_since_peak": p["days_since_peak"],
                        "restored_pct": round(100 * p["restored_share"], 4)})
    o = r["v2_3_power_cell_timing"]["headlines"]["orders"]
    timing = [{"order": k.replace("_", " "), "storm_counties": o[k]["count"]}
              for k in ("cell_first", "power_first", "same_report", "undetermined")]
    peaks = sorted(({"storm": s["storm"], "year": s["storm_key"].split("_")[1][:4],
                     "peak_pct_out": round(s["peak_pct_out"]["value"] if isinstance(s["peak_pct_out"], dict)
                                           else s["peak_pct_out"], 4),
                     "peak_sites_out": s["peak_sites_out"]["value"] if isinstance(s["peak_sites_out"], dict)
                     else s["peak_sites_out"], "counties": s["n_counties"]}
                    for s in r["chapter_3"]["storms"]), key=lambda x: -x["peak_pct_out"])
    t50 = r["chapter_4"]["headlines"]["median_time_to_50pct_restored"]["value"]
    return {"causes": causes, "zones": zones, "recovery": rec, "recovery_marker": {"days": t50, "restored_pct": 50},
            "timing": timing, "peaks": peaks}

def sensitivity_table(r: dict) -> list:
    """Every sensitivity display against the published value, for each headline it affects (Methods, section 6).
    Values are formatted from results.json and the data/derived/ and docs/ tables; nothing is typed."""
    rows = []

    def add(check, headline, published, alternative, source):
        rows.append({"check": check, "headline": headline, "published": published, "alternative": alternative,
                     "source": source})
    c5 = r["chapter_5"]["headlines"]["pooled_all_storms"]
    s5 = r["chapter_5"]["sensitivity"]
    dz = {k: float(table_value("data/derived/cause_shares_sensitivity.csv", "without Delta and Zeta", col=k))
          for k in ("power", "transport", "damage")}
    for k in ("power", "transport", "damage"):
        add("Without Delta and Zeta", f"Share of site outages coded {k}", pct(c5[k]["value"]), pct(dz[k]),
            "data/derived/cause_shares_sensitivity.csv")
    for key, label in (("without_flagged_reports", "Without flagged reports"),
                       ("without_serious_flag_reports", "Without seriously flagged reports")):
        for k in ("power", "transport", "damage"):
            add(label, f"Share of site outages coded {k}", pct(c5[k]["value"]),
                pct(s5[key]["pooled_all_storms"][k]), f"results.json:chapter_5.sensitivity.{key}")
    meas = [("chapter 3: median storm peak % out (headline)", "Median storm peak, % of sites out", pct),
            ("chapter 7: peak share of sites out, inside 64 kt (%)", "Peak share out, inside the 64-kt radius", pct),
            ("chapter 7: peak share of sites out, outside 34 kt (%)", "Peak share out, outside the 34-kt radius", pct),
            ("chapter 4: median time to 50% restored (days since peak)", "Median days to half restored", None),
            ("chapter 8: hazard ratio, most vulnerable quartile (main model)",
             "Hazard ratio, most vulnerable SVI quartile", None)]
    pub = {m: row["value"] for row in table("docs/sensitivity_single_report_counties.csv")
           if row["panel"] == "published" for m in [row["measure"]]}
    for rel, label in (("docs/sensitivity_single_report_counties.csv", None),
                       ("data/derived/sensitivity_helene_milton_overlap.csv", None)):
        for row in table(rel):
            if row["panel"] == "published":
                continue
            for m, name, fmt in meas:
                if row["measure"] == m:
                    v = row["value"]
                    add(row["panel"][0].upper() + row["panel"][1:], name,
                        fmt(float(pub[m])) if fmt else pub[m], fmt(float(v)) if fmt else v, rel)
    hr = r["chapter_8"]["headlines"]["hazard_ratios"]["svi_Q4 (most)"]
    main = f"{hr['value']:.2f} ({hr['ci_low']:.2f} to {hr['ci_high']:.2f})"
    for key, label in (("censored_best_case", "Censored counties, best case"),
                       ("censored_worst_case", "Censored counties, worst case"),
                       ("without_flagged_reports", "Without flagged reports"),
                       ("without_serious_flag_reports", "Without seriously flagged reports"),
                       ("hold_sites_served_at_peak", "Sites served held at the peak-day value")):
        h = r["chapter_8"]["sensitivity"][key]["hazard_ratios"]["svi_Q4 (most)"]
        add(label, "Hazard ratio, most vulnerable SVI quartile", main,
            f"{h['value']:.2f} ({h['ci_low']:.2f} to {h['ci_high']:.2f})", f"results.json:chapter_8.sensitivity.{key}")
    t = r["v2_3_power_cell_timing"]
    o = t["headlines"]["orders"]
    for key, label in (("threshold_10pct", "Threshold 10% instead of 5%"), ("first_crossing", "First crossing"),
                       ("without_low_or_unknown_coverage", "Without low or unknown EAGLE-I coverage"),
                       ("without_serious_flag_reports", "Without seriously flagged reports")):
        a = t["sensitivity"][key]["orders"]
        add(label, "Storm-counties: cell first vs power first",
            f"{o['cell_first']['count']:,} vs {o['power_first']['count']:,}",
            f"{a['cell_first']['count']:,} vs {a['power_first']['count']:,}",
            f"results.json:v2_3_power_cell_timing.sensitivity.{key}")
    add("Every undetermined storm-county power-first (worst case)", "Storm-counties: cell first vs power first",
        f"{o['cell_first']['count']:,} vs {o['power_first']['count']:,}",
        f"{o['cell_first']['count']:,} vs {o['power_first']['count'] + o['undetermined']['count']:,}",
        "results.json:v2_3_power_cell_timing.headlines.orders")
    return rows


PLAN_QUESTIONS_FILE = "analysis_plan_as_committed_9fc17a4.md"


def plan_questions() -> list:
    """The committed plan's five questions, verbatim (Methods, section 11)."""
    text = (DOCS / PLAN_QUESTIONS_FILE).read_text(encoding="utf-8") if (DOCS / PLAN_QUESTIONS_FILE).exists() else \
        (DOCS / "analysis_plan.md").read_text(encoding="utf-8")
    block = text.split("## Questions", 1)[1].split("\n## ", 1)[0]
    return [line.split(". ", 1)[1].strip() for line in block.strip().splitlines() if line[:1].isdigit()]

