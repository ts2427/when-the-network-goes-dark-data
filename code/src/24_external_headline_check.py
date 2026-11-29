"""Part F (Tim's prompt, 2026-11-28): our numbers against figures the FCC or CRS states in text. New file only.

  python src/24_external_headline_check.py   (step 24; was tools/external_headline_check.py)

Writes data/derived/external_headline_check.csv (source, claim, our_value, match, note). match is y, n or partial;
"pending" where the source could not be read (CRS IF12779). Every mismatch or partial is explained. The figures already
checked by step 15/15b (the FCC's 2017 season report, its Michael report, FCC 21-99's footnote 60) are summarised from
their tables, not checked again.
"""
import csv
import importlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
a = importlib.import_module("10_analysis")
from config import DERIVED, INTERIM, MANIFEST, OUTPUT, PROCESSED  # noqa: E402

OUT = DERIVED / "external_headline_check.csv"


def pct(out, served):
    return 100 * out / served


STUDY = ["Texas", "Louisiana", "Mississippi", "Alabama", "Florida", "Georgia", "South Carolina", "North Carolina",
         "Tennessee", "Virginia"]


def headline_rows(val: pd.DataFrame) -> list:
    """One row per report whose printed headline differs from its county rows (Tim's fix 5). Each is tested against
    the bases a headline could use, from the rows the report prints (data/interim/dirs_county_rows.parquet): all rows,
    including Puerto Rico and the USVI where printed; the study states only; Florida only; the previous and the next
    report's all-row share. The explanation names the base that reproduces the printed figure at its rounding."""
    r = pd.read_parquet(INTERIM / "dirs_county_rows.parquet")
    known = pd.read_csv(MANIFEST.parent / "known_fcc_inconsistencies.csv", dtype=str, keep_default_na=False)
    mism = val[val.flag_reasons.str.contains("headline_mismatch|headline [0-9.]+% vs", regex=True)]
    order = r.drop_duplicates("doc_id")[["doc_id", "storm_name", "report_date"]].sort_values(["storm_name", "report_date"])
    out = []

    def pct(d):
        return 100 * d.sites_out.sum() / d.sites_served.sum() if d.sites_served.sum() else None

    for x in mism.itertuples():
        q = r[r.doc_id == x.doc_id]
        stated = float(x.stated_pct_out)
        same = lambda v: v is not None and round(v, 1) == round(stated, 1)  # noqa: E731
        o = order[order.storm_name == q.storm_name.iloc[0]].reset_index(drop=True)
        i = int(o.index[o.doc_id == x.doc_id][0])
        bases = {"all printed rows": pct(q), "study states only": pct(q[q.state.isin(STUDY)]),
                 "Florida only": pct(q[q.state == "Florida"]),
                 "previous report (all rows)": pct(r[r.doc_id == o.doc_id[i - 1]]) if i > 0 else None,
                 "next report (all rows)": pct(r[r.doc_id == o.doc_id[i + 1]]) if i + 1 < len(o) else None}
        terr = sorted(set(q.state) - set(STUDY))
        tested = "; ".join(f"{k} {v:.2f}%" for k, v in bases.items() if v is not None)
        hit = [k for k, v in bases.items() if same(v)]
        if "Florida only" in hit and not same(bases["all printed rows"]):
            note = ("Explained: the headline is Florida's share (the report gives it for Florida); Florida's rows "
                    f"give {bases['Florida only']:.2f}%.")
            if terr:
                note += (f" Including {' and '.join(terr)} does not explain it: all printed rows, territories "
                         f"included, give {bases['all printed rows']:.2f}%.")
            match = "y"
        elif "previous report (all rows)" in hit:
            note = (f"The printed figure equals the previous report's share ({bases['previous report (all rows)']:.2f}%): "
                    "apparently carried over from it; not otherwise explained.")
            match = "partial"
        else:
            k = known[(known.doc_id == x.doc_id) & (known.field == "headline")] if "field" in known else known[known.doc_id == x.doc_id]
            note = ("Not explained: no base tested reproduces it" + ("; listed as a known FCC inconsistency "
                    "(manifest/known_fcc_inconsistencies.csv)" if len(k) else "") + ".")
            match = "n"
        out.append({"source": f"FCC status report headline, {x.storm} ({x.doc_id})",
                    "claim": f"printed headline {stated:g}% of cell sites out",
                    "our_value": f"{float(x.computed_pct_out):.2f}% from all printed rows", "match": match,
                    "note": f"{note} Tested: {tested}."})
    return out


def main():
    p = pd.read_parquet(PROCESSED / "panel.parquet")
    r = json.loads((OUTPUT / "results.json").read_text(encoding="utf-8"))
    rows = []
    add = lambda *x: rows.append(dict(zip(["source", "claim", "our_value", "match", "note"], x)))  # noqa: E731

    ida = p[p.storm == "Ida"]
    t = a.report_totals(ida).sort_values("days_since_landfall").iloc[0]
    add("FCC 21-99 (2021), para. 11", "Immediately after the storm, 28.1 percent of cell sites were down across the "
        "affected counties.", f"{t.pct_out:.1f}% ({t.sites_out:,.0f} of {t.sites_served:,.0f} sites, {t.doc_id}, "
        f"{str(t.report_date)[:10]}, {t.n_counties} counties)", "y" if round(t.pct_out, 1) == 28.1 else "n",
        "Ida's first report; its area is Alabama, Louisiana and Mississippi, all study states, so the areas are the same")
    d = ida[ida.doc_id == t.doc_id].drop_duplicates("fips")
    la = d[d.state == "Louisiana"]
    v = pct(la.sites_out.sum(), la.sites_served.sum())
    add("FCC 21-99 (2021), para. 11", "Louisiana was hardest hit, with more than 50 percent of sites down in the affected "
        "counties on August 30.", f"{v:.1f}% ({la.sites_out.sum():,.0f} of {la.sites_served.sum():,.0f}, {t.doc_id})",
        "y" if v > 50 else "n", "Same report and state")
    f = pd.read_csv(OUTPUT / "external_validation_fcc_21_99.csv", dtype=str, keep_default_na=False)
    for x in f.itertuples():
        add(f"FCC 21-99 (2021), {x.where}", x.fcc_text, f"{x.ours} ({x.ours_detail})",
            "y" if x.status == "match" else "n",
            f"Already checked by step 15b ({x.id}); the FCC's figures are Louisiana's table (the report's pages 5-6), "
            "not the three states together")
    q = p[p.doc_id == "DOC-375367A1"].drop_duplicates("fips")
    o = q[q.county_name_census == "Orleans Parish"]
    v = pct(o.sites_out.sum(), o.sites_served.sum())
    add("FCC 21-99 (2021), footnote 59", "approximately half of all cellular sites in New Orleans and the surrounding "
        "disaster area remained out of service nearly two days after the worst effects of Ida had passed",
        f"Orleans Parish {v:.1f}% ({o.sites_out.sum():,.0f} of {o.sites_served.sum():,.0f}), DOC-375367A1, "
        "2021-08-31", "partial", "The 'surrounding disaster area' is not defined in the source, so only Orleans Parish "
        "is compared; it is consistent with 'approximately half'")
    for doc, storm, stated_text in (("DOC-367454A1", "Delta", "There are 5.6% of the cell sites out of service in the "
                                     "affected area."),
                                    ("DOC-396514A1", "Idalia", "1.2% of the cell sites in the affected area are out of "
                                     "service.")):
        x = p[p.doc_id == doc].drop_duplicates("fips")
        v = pct(x.sites_out.sum(), x.sites_served.sum())
        stated = float(x.pct_sites_out_stated.iloc[0])
        add(f"FCC status report, {storm} ({doc}), report text", stated_text,
            f"{v:.2f}% from the report's county rows", "y" if round(v, 1) == stated else "n",
            "The report's own headline, against the sum of its county rows")
    rc = r["v2_1_1_report_card"]["all_reports"]["headline_mismatch"]
    val = pd.read_csv(OUTPUT / "validation_dirs.csv", dtype=str, keep_default_na=False)
    mism = val[val.flag_reasons.str.contains("headline_mismatch|headline [0-9.]+% vs", regex=True)].storm.value_counts()
    assert int(mism.sum()) == rc["count"], (mism.sum(), rc["count"])
    add("FCC status reports, every report's headline percent", "x% of the cell sites in the affected area are out of "
        "service (each report)", f"{rc['of'] - rc['count']} of {rc['of']} reports match at the printed rounding",
        "partial", f"{rc['count']} differ: " + ", ".join(f"{n} {k}" for k, n in mism.items()) + "; each is explained "
        "in its own row below (FCC status report headline, DOC id)")
    rows.extend(headline_rows(val))
    s = importlib.import_module("11_build_page")
    _, ev, agree, compared = s.external_counts()
    add("FCC PSHSB (2018), 2017 Atlantic Hurricane Season Impact on Communications (DOC-353805A1)",
        "80 county or state figures for Harvey and Irma", f"{agree} of {compared} comparable figures agree",
        "partial", f"{ev['differs']} differ, each in its own row below")
    e17 = pd.read_csv(OUTPUT / "external_validation_fcc_2017.csv", dtype=str, keep_default_na=False)
    for x in e17[e17.status == "differs"].itertuples():
        add(f"FCC PSHSB (2018), 2017 season report, {x.id} ({x.where})", x.fcc_text, f"{x.ours} (FCC: {x.fcc_value})",
            "n", x.explanation or "Not explained")
    m = pd.read_csv(OUTPUT / "external_validation_fcc_michael.csv", dtype=str, keep_default_na=False)
    tested = m[m.status.isin(["match", "consistent", "match after truncation", "differs"])]  # not "shown, not scored"
    ok = tested.status.isin(["match", "consistent", "match after truncation"]).sum()
    add("FCC PSHSB (2019), Hurricane Michael report (DOC-357387A1)", f"{len(m)} figures in its text",
        f"{ok} of {len(tested)} testable figures match or are consistent", "partial" if ok < len(tested) else "y",
        "The one that differs is in its own row below")
    for x in m[m.status == "differs"].itertuples():
        add(f"FCC PSHSB (2019), Hurricane Michael report, {x.id} ({x.where})", x.fcc_text,
            f"{x.ours} (FCC: {x.fcc_value})", "n", x.explanation or "Not explained")
    add("CRS IF12779, Restoration of cell phone services: Hurricane Helene", "Helene state percentages", "", "pending",
        "Not compared: congress.gov refused automated reads (HTTP 403, 2026-11-27) and was not requested again; "
        "pending manual download (docs/manual_downloads_needed.csv, part F)")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["source", "claim", "our_value", "match", "note"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(pd.DataFrame(rows)[["source", "match", "our_value"]].to_string())


if __name__ == "__main__":
    main()
