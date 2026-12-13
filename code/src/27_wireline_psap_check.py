"""Step 27 (5.0.0, Part B): the wireline/PSAP module's checks. Run after steps 25 and 26.

  python src/27_wireline_psap_check.py

Writes, under config.MODULES / "wireline_psap":

  second_extraction_comparison.csv   step 25's rows against step 26's (coded separately, from the same spec, reading
                                     the PDFs with a different library), field by field: match, differs, or a row in
                                     one extraction only
  checks.csv                         every printed figure the module can be checked against: a cable figure's printed
                                     previous-day value against the previous report's figure for the same storm and
                                     geography; a printed PSAP total against the sum of its rows; a printed PSAP count
                                     against the number of PSAPs named for it; a total's printed previous-day value
                                     against the previous report's total
  fcc_inconsistencies.csv            every check that differs, with what was found on reading the report: an FCC
                                     inconsistency (logged, never corrected) or a sentence neither extraction reads

The first extraction (step 25) is the published one. Every difference between the two extractions, and every check
that differs, must have a reading in REVIEWED below, or the step stops: a difference nobody has read is not published.
"""
import re
import sys

import pandas as pd

from config import MODULES

OUT = MODULES / "wireline_psap"
SECOND = OUT / "second_extraction"
TABLES = {  # table -> (key columns, compared columns)
    "cable_wireline.csv": (["doc_id", "geography", "form"],
                           ["subscribers_out", "printed", "at_least", "states_named", "previous_day_printed"]),
    "psap_status.csv": (["doc_id", "geography", "status"], ["psaps", "count_basis", "psaps_named"]),
    "psap_printed_totals.csv": (["doc_id", "geography", "scope"], ["printed_total", "previous_day_printed"]),
}

# (table or check, doc_id, key) -> what reading the report found. Filled in from the reports themselves, 2026-12-02.
_VI = ("The 2 Virgin Islands PSAPs are in the printed total, but the sentence giving their status (\"are unable to "
       "retrieve Phase I and Phase II location information for wireless callers and ... ANI/ALI for VoIP callers\") "
       "fits no status category, so neither extraction reads it (unparsed.csv). Not an FCC inconsistency.")
REVIEWED: dict[tuple[str, str, str], str] = {
    # the two extractions: the one difference left, a reading of the report's own words
    **{("psap_status.csv", "DOC-346368A1", f"{g} | rerouted, location not stated"): (
        "Harvey, 2017-08-26: \"... have either been re-routed to administrative lines or re-routed to another PSAP\" "
        "says rerouted with no word on location; step 25 reads it so, step 26 leaves it unread. The next sentence "
        "(\"... have been re-routed with ALI, all other re-routes are without ALI\") changes it, and neither extraction "
        "reads that one (unparsed.csv); the rows keep the first sentence's wording, and the printed total of 9 "
        "equals the rows.") for g in ("LA", "TX")},
    # FCC inconsistencies, read in the reports themselves (logged, never corrected)
    ("cable previous day", "DOC-346478A1", "disaster area"): (
        "FCC inconsistency: Harvey 2017-09-03 prints \"down from at least 179,981 yesterday\"; the 2017-09-02 report "
        "(DOC-346477A1) printed \"at least 197,142\". The digits look transposed."),
    ("cable previous day", "DOC-406099A1", "disaster area"): (
        "FCC inconsistency: Helene 2024-10-02 prints \"654,220 (down from 750,761)\"; the 2024-10-01 report "
        "(DOC-406055A1) printed 796,999."),
    ("cable previous day", "DOC-354749A1", "FL"): (
        "FCC inconsistency: Michael 2018-10-24 prints \"down from 50,367 yesterday\"; the 2018-10-23 report "
        "(DOC-354719A1) printed 50,387."),
    ("PSAP total previous day", "DOC-346754A1", "FL | affected (any)"): (
        "FCC inconsistency: Irma 2017-09-15 prints \"6 (down from 20 yesterday) PSAPs affected in Florida\"; the "
        "2017-09-14 report (DOC-346732A1) printed 21."),
    **{("PSAP total against its rows", d, "VI | affected (any)"): _VI
       for d in ("DOC-346690A1", "DOC-346710A1", "DOC-346732A1", "DOC-346754A1", "DOC-346759A1", "DOC-346761A1",
                 "DOC-346768A1")},
}


def load(path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def names_key(s: str) -> str:
    """The names as a set, for comparing: curly and straight apostrophes, dashes and a leading "The" are typography
    (step 25 prints straight apostrophes and drops "The"; step 26 keeps the PDF's characters), not content."""
    s = s.translate(str.maketrans({"’": "'", "‘": "'", "–": "-", "—": "-"}))
    return "; ".join(sorted(re.sub(r"^the\s+", "", x.strip().lower()) for x in s.split(";") if x.strip()))


def compare() -> pd.DataFrame:
    rows = []
    for table, (keys, cols) in TABLES.items():
        a, b = load(OUT / table), load(SECOND / table)
        for d in (a, b):
            d["n"] = d.groupby(keys).cumcount().astype(str)  # a key printed twice in one report stays two rows
        m = a.merge(b, on=keys + ["n"], how="outer", suffixes=("_first", "_second"), indicator="side")
        for r in m.itertuples(index=False):
            r = r._asdict()
            key = " | ".join(str(r[k]) for k in keys[1:]) + (f" #{int(r['n']) + 1}" if r["n"] != "0" else "")
            base = {"table": table, "doc_id": r["doc_id"], "key": key}
            if r["side"] != "both":
                side = "first" if r["side"] == "left_only" else "second"
                rows.append({**base, "field": "(row)", "first": "row" if side == "first" else "",
                             "second": "row" if side == "second" else "", "result": f"{side} only"})
                continue
            for c in cols:
                x, y = r[f"{c}_first"], r[f"{c}_second"]
                same = names_key(x) == names_key(y) if c == "psaps_named" else x == y
                rows.append({**base, "field": c, "first": x, "second": y, "result": "match" if same else "differs"})
    return pd.DataFrame(rows, columns=["table", "doc_id", "key", "field", "first", "second", "result"])


def checks() -> pd.DataFrame:
    cable, psap, totals = (load(OUT / t) for t in TABLES)
    out = []
    # 1. cable: a printed previous-day figure against the previous report's figure for the same storm and geography
    c = cable[cable.subscribers_out != ""].sort_values(["storm", "report_date", "doc_id"], kind="stable")
    for r in c[c.previous_day_printed != ""].itertuples():
        before = c[(c.storm == r.storm) & (c.geography == r.geography) & (c.report_date < r.report_date)]
        found = before.iloc[-1].subscribers_out if len(before) else ""
        out.append({"check": "cable previous day", "doc_id": r.doc_id, "storm": r.storm, "report_date": r.report_date,
                    "key": r.geography, "printed": r.previous_day_printed, "found": found,
                    "result": "no earlier figure for this geography" if not found else
                    "match" if found == r.previous_day_printed else "differs"})
    # 2. a printed PSAP total against the sum of its rows
    p = psap.assign(n=psap.psaps.astype(int))
    for r in totals.itertuples():
        rows = p[p.doc_id == r.doc_id]
        if r.geography != "disaster area":
            rows = rows[rows.geography == r.geography]
        rows = (rows if r.scope == "affected (any)" else
                rows[rows.status.str.startswith("rerouted")] if r.scope == "rerouted (any)" else
                rows[rows.status == r.scope])
        found = str(int(rows.n.sum()))
        out.append({"check": "PSAP total against its rows", "doc_id": r.doc_id, "storm": r.storm,
                    "report_date": r.report_date, "key": f"{r.geography} | {r.scope}", "printed": r.printed_total,
                    "found": found, "result": "match" if found == r.printed_total else "differs"})
    # 3. a printed PSAP count against the number of PSAPs named for it
    for r in psap[(psap.count_basis == "printed") & (psap.psaps_named != "")].itertuples():
        found = str(len([x for x in r.psaps_named.split(";") if x.strip()]))
        out.append({"check": "PSAP count against the names", "doc_id": r.doc_id, "storm": r.storm,
                    "report_date": r.report_date, "key": f"{r.geography} | {r.status}", "printed": r.psaps,
                    "found": found, "result": "match" if found == r.psaps else "differs"})
    # 4. a total's printed previous-day figure against the previous report's total
    t = totals.sort_values(["storm", "report_date", "doc_id"], kind="stable")
    # against the previous report's total of the same scope, whatever geography it was printed for (Harvey's totals move
    # between "all from Texas" and "all but one from Texas"): the same geography if that report prints it, else its one
    # total of that scope; the key says when the geography changed
    for r in t[t.previous_day_printed != ""].itertuples():
        earlier = t[(t.storm == r.storm) & (t.scope == r.scope) & (t.report_date < r.report_date)]
        last = earlier[earlier.report_date == earlier.report_date.max()] if len(earlier) else earlier
        same = last[last.geography == r.geography]
        pick = same if len(same) else (last if len(last) == 1 else last.iloc[0:0])
        found = pick.iloc[-1].printed_total if len(pick) else ""
        if len(pick) and pick.iloc[-1].geography != r.geography:
            r = r._replace(geography=f"{r.geography} (previous report: {pick.iloc[-1].geography})")
        out.append({"check": "PSAP total previous day", "doc_id": r.doc_id, "storm": r.storm,
                    "report_date": r.report_date, "key": f"{r.geography} | {r.scope}",
                    "printed": r.previous_day_printed, "found": found,
                    "result": "no earlier total for this geography" if not found else
                    "match" if found == r.previous_day_printed else "differs"})
    return pd.DataFrame(out, columns=["check", "doc_id", "storm", "report_date", "key", "printed", "found", "result"])


SEASON = "FCC, 2017 Atlantic Hurricane Season Impact on Communications (DOC-353805A1, August 2018)"


def external_check() -> pd.DataFrame:
    """Part B3: the module against the FCC narrative figures the project already holds on cable/wireline subscribers
    and PSAPs. Only the 2017 season report has any (the Michael report, DOC-357387A1, draws them as charts, with no
    values in its text)."""
    cable, psap = load(OUT / "cable_wireline.csv"), load(OUT / "psap_status.csv")
    harvey = cable[(cable.storm == "Harvey") & (cable.subscribers_out != "")]
    top = harvey.loc[harvey.subscribers_out.astype(int).idxmax()]
    irma = psap[psap.storm == "Irma"].assign(n=lambda d: d.psaps.astype(int))
    s8 = irma[irma.report_date == "2017-09-08"]
    s8_by = s8.groupby("geography").n.sum().to_dict()
    fl11 = int(irma[(irma.report_date == "2017-09-11") & (irma.geography == "FL")].n.sum())
    rows = [
        {"id": "W1", "source": f"{SEASON}, p. 8",
         "fcc_text": "about 150,000 cable subscribers lacked service at some point during the Hurricane Harvey DIRS "
                     "reporting period (August 26-September 5, 2017)", "fcc_value": "150000",
         "module": f"largest daily figure {int(top.subscribers_out):,} ('at least', cable and wireline combined), "
                   f"{top.report_date} ({top.doc_id}); {len(harvey)} Harvey reports print a figure",
         "match": "n",
         "explanation": "Not the same measure: the season report counts cable subscribers only and rounds ('about'); "
                        "the daily reports print cable and wireline subscribers together, as a lower bound ('at "
                        "least'). Shown, not reconciled."},
        {"id": "W2", "source": f"{SEASON}, p. 14",
         "fcc_text": "all four PSAPs in the region initially affected by Hurricane Irma (two in Puerto Rico and two in "
                     "USVI) were affected; they were able to receive calls, but without automatic location "
                     "identifiers (ALI)", "fcc_value": "4 (PR 2, VI 2)",
         "module": f"2017-09-08: {int(s8.n.sum())} PSAPs (" + ", ".join(f"{k} {v}" for k, v in sorted(s8_by.items()))
                   + "), operational without location (PR) and without location or number (VI)",
         "match": "y" if s8_by == {"PR": 2, "VI": 2} else "n",
         "explanation": "The season report dates this 'September 8, 2018'; the daily report it matches is 2017's."},
        {"id": "W3", "source": f"{SEASON}, p. 15",
         "fcc_text": "By September 11, 2017, as the storm moved northwestward toward Florida, an additional 27 PSAPs in "
                     "that state were also affected", "fcc_value": "27",
         "module": f"2017-09-11, Florida: {fl11} PSAPs in the rows", "match": "y" if fl11 == 27 else "n",
         "explanation": "" if fl11 == 27 else "Read against the 2017-09-11 report's 911 section (see "
                                              "fcc_inconsistencies.csv and unparsed.csv for that report)."},
    ]
    return pd.DataFrame(rows, columns=["id", "source", "fcc_text", "fcc_value", "module", "match", "explanation"])


def main():
    cmp_ = compare()
    chk = checks()
    external_check().to_csv(OUT / "external_check.csv", index=False, lineterminator="\n")
    diff = cmp_[cmp_.result != "match"]
    bad = chk[chk.result == "differs"]
    unread = [(r.table, r.doc_id, r.key) for r in diff.itertuples() if (r.table, r.doc_id, r.key) not in REVIEWED]
    unread += [(r.check, r.doc_id, r.key) for r in bad.itertuples() if (r.check, r.doc_id, r.key) not in REVIEWED]
    cmp_.to_csv(OUT / "second_extraction_comparison.csv", index=False, lineterminator="\n")
    chk.to_csv(OUT / "checks.csv", index=False, lineterminator="\n")
    fcc = bad.assign(reading=[REVIEWED.get((r.check, r.doc_id, r.key), "") for r in bad.itertuples()])
    fcc.to_csv(OUT / "fcc_inconsistencies.csv", index=False, lineterminator="\n")
    fields = cmp_[cmp_.field != "(row)"]
    print(f"second extraction: {int((fields.result == 'match').sum())} of {len(fields)} fields match; "
          f"{int((cmp_.field == '(row)').sum())} rows in one extraction only")
    print(f"checks: {chk.result.value_counts().to_dict()}")
    if unread:
        print(f"{len(unread)} differences not yet read against the reports:")
        for u in unread:
            print("  ", u)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
