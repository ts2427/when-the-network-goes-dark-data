"""Step 21 (4.0.0; was tools/cause_quality_check.py, Part B of Tim's prompt, 2026-11-28): the Delta/Zeta cause-quality
check. New files only; no existing value changes.

  python src/21_cause_quality_check.py

Writes, under config.DERIVED (data/derived/ here; build/derived/ in the data repository):
  cause_carryover_check.csv    counties in both storms of a pair (Laura then Delta; Sally then Zeta; and, since the
                               review of 2026-11-28, Helene then Milton, as the addendum names it): the earlier
                               storm's last report listing the county against the later storm's first report listing
                               it (sites out, damage, transport, power). Descriptive; no causal claim.
  delta_zeta_pdf_check.csv     every county row of DOC-367454A1 (Delta) and DOC-367895A1 (Zeta) read again from the
                               stored PDF with poppler's pdftotext -layout and compared field by field with the panel.
                               Needs poppler's pdftotext (PDFTOTEXT names it); without any pdftotext this one file
                               is not written, and with another pdftotext (Git for Windows ships xpdf's, which lays
                               the columns out differently) the step stops rather than write a different file.
  cause_quality_flags.csv      storm, state, flag (anomalous / ok), reason.
  cause_shares_sensitivity.csv chapter 5's pooled all-storm cause shares, reproduced, then without Delta and Zeta.
Definitions: docs/decisions.md, 2026-11-28 (Part B).
"""
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
a = importlib.import_module("10_analysis")
from config import DERIVED, OUTPUT, PROCESSED, RAW  # noqa: E402

OUT = DERIVED
PAIRS = [("Laura", "Delta"), ("Sally", "Zeta"), ("Helene", "Milton")]
COUNT_COLUMNS = [f"{w}_{c}" for w in ("before", "after") for c in ("sites_out", "damage", "transport", "power")]
CHECK_DOCS = {"DOC-367454A1": "Delta", "DOC-367895A1": "Zeta"}
CAUSES = ["out_damage", "out_transport", "out_power"]
PDFTOTEXT = os.environ.get("PDFTOTEXT", "pdftotext")


def pdftotext_version(exe: str = PDFTOTEXT) -> tuple[str, str] | None:
    """(maker, version) of the pdftotext that would run, or None if there is none. maker is "poppler", "xpdf" or
    "unknown". delta_zeta_pdf_check.csv was made with poppler's pdftotext 26.09.0; xpdf's (Git for Windows puts it
    first on the PATH) misreads Delta's and Zeta's columns, so only poppler's may write it (CI fix, 2026-12-02)."""
    path = shutil.which(exe)
    if not path:
        return None
    r = subprocess.run([path, "-v"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout + r.stderr
    m = re.search(r"pdftotext version (\S+)", out)
    maker = "poppler" if "poppler" in out.lower() else "xpdf" if "glyph & cog" in out.lower() else "unknown"
    return maker, (m.group(1) if m else "of unknown version")


def require_poppler(exe: str = PDFTOTEXT) -> bool:
    """True if poppler's pdftotext is there; False if there is none; stops if another pdftotext would run."""
    found = pdftotext_version(exe)
    if found is None:
        return False
    maker, version = found
    if maker != "poppler":
        raise SystemExit(f"step 21 needs poppler's pdftotext; found {maker} {version} ({shutil.which(exe)}). "
                         "Set PDFTOTEXT to poppler's pdftotext (docs/update_procedure.md).")
    return True


N = r"([\d,]+)"
# state, county, served, out, percent, damage, transport, power, and (some tables) on backup power
ROW = re.compile(rf"^\s*([A-Z]{{2}})\s+(.+?)\s+{N}\s+{N}\s+([\d.]+)%\s+{N}\s+{N}\s+{N}(?:\s+{N})?\s*$")
NAME_ONLY = re.compile(r"^\s+([A-Z][A-Z .'-]+?)\s*$")  # the first line of a county name the layout wraps
STATE = {"AL": "Alabama", "FL": "Florida", "GA": "Georgia", "LA": "Louisiana", "MS": "Mississippi", "NC": "North Carolina",
         "SC": "South Carolina", "TN": "Tennessee", "TX": "Texas", "VA": "Virginia"}


def carryover(panel: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for before, after in PAIRS:
        b = panel[panel.storm == before].sort_values(["report_date", "doc_id"])
        f = panel[panel.storm == after].sort_values(["report_date", "doc_id"])
        for fips in sorted(set(b.fips) & set(f.fips)):
            x, y = b[b.fips == fips].iloc[-1], f[f.fips == fips].iloc[0]
            rows.append({"pair": f"{before} to {after}", "state": x.state, "county": x.county_name_census, "fips": fips,
                         "before_doc_id": x.doc_id, "before_report_date": str(x.report_date)[:10],
                         "before_sites_out": x.sites_out, "before_damage": x.out_damage,
                         "before_transport": x.out_transport, "before_power": x.out_power,
                         "after_doc_id": y.doc_id, "after_report_date": str(y.report_date)[:10],
                         "after_sites_out": y.sites_out, "after_damage": y.out_damage,
                         "after_transport": y.out_transport, "after_power": y.out_power})
    out = pd.DataFrame(rows)
    for c in COUNT_COLUMNS:  # counts as integers (blank where the report prints no cause columns)
        out[c] = out[c].round().astype("Int64")
    return out


def pdf_rows(doc: str) -> pd.DataFrame:
    txt = subprocess.run([PDFTOTEXT, "-layout", str(RAW / "dirs" / f"{doc}.pdf"), "-"], capture_output=True,
                         text=True, encoding="utf-8", errors="replace", check=True).stdout
    out, carry = [], ""
    num = lambda x: int(x.replace(",", ""))  # noqa: E731
    for line in txt.splitlines():
        m = ROW.match(line)
        if m and m.group(1) in STATE:
            st, cty, served, sout, pct, dmg, trn, pwr, _backup = m.groups()
            out.append({"doc_id": doc, "state": STATE[st], "county_printed": f"{carry} {cty.strip()}".strip(),
                        "sites_served": num(served), "sites_out": num(sout), "pct_out": float(pct),
                        "out_damage": num(dmg), "out_transport": num(trn), "out_power": num(pwr)})
            carry = ""
            continue
        n = NAME_ONLY.match(line)
        carry = n.group(1).strip() if n and not line.strip().startswith(("TOTAL", "State")) else ""
    return pd.DataFrame(out)


def pdf_check(panel: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for doc, storm in CHECK_DOCS.items():
        pdf = pdf_rows(doc)
        pan = panel[panel.doc_id == doc]
        key = lambda s: re.sub(r"[^A-Z]", "", str(s).upper().replace("SAINT", "ST"))  # noqa: E731
        pdf["k"] = pdf.state + "|" + pdf.county_printed.map(key)
        pan = pan.assign(k=pan.state + "|" + pan.county.map(key))
        m = pdf.merge(pan, on="k", how="outer", suffixes=("_pdf", "_panel"), indicator="side")
        for r in m.itertuples():
            fields = ["sites_served", "sites_out", *CAUSES]
            diffs = [] if r.side != "both" else [
                c for c in fields if float(getattr(r, f"{c}_pdf")) != float(getattr(r, f"{c}_panel"))]
            rows.append({"doc_id": doc, "storm": storm, "state_county": r.k,
                         "in": {"both": "pdf and panel", "left_only": "pdf only", "right_only": "panel only"}[r.side],
                         **{f"{c}_pdf": getattr(r, f"{c}_pdf") for c in fields},
                         **{f"{c}_panel": getattr(r, f"{c}_panel") for c in fields},
                         "match": "y" if r.side == "both" and not diffs else "n",
                         "fields_differing": ", ".join(diffs)})
    return pd.DataFrame(rows)


def shares(panel: pd.DataFrame, storm_keys) -> dict:
    reps = a.cause_by_report(panel[panel.storm_key.isin(storm_keys)])
    reps = reps[reps.sites_out > 0]
    return {**a.pooled_shares(reps), "n_storms": int(reps.storm_key.nunique()), "n_reports": len(reps)}


def main():
    panel = pd.read_parquet(PROCESSED / "panel.parquet")
    r = json.loads((OUTPUT / "results.json").read_text(encoding="utf-8"))
    c5 = r["chapter_5"]
    keys = [s["storm_key"] for s in c5["storms"]]
    OUT.mkdir(parents=True, exist_ok=True)

    co = carryover(panel)
    co.to_csv(OUT / "cause_carryover_check.csv", index=False, lineterminator="\n")
    if require_poppler():
        print(f"pdftotext: poppler {pdftotext_version()[1]} ({shutil.which(PDFTOTEXT)})")
        chk = pdf_check(panel)
        for c in [c for c in chk.columns if c.endswith(("_pdf", "_panel"))]:
            chk[c] = chk[c].round().astype("Int64")
        chk.to_csv(OUT / "delta_zeta_pdf_check.csv", index=False, lineterminator="\n")
    else:
        chk = None
        print(f"{PDFTOTEXT} not found: delta_zeta_pdf_check.csv not written (its reproduction test "
              "skips, or fails where PDFTOTEXT_REQUIRED=1, as in CI)")

    # sensitivity: reproduce the headline, then drop Delta and Zeta
    head = {k: c5["headlines"]["pooled_all_storms"][k]["value"] for k in ("power", "transport", "damage")}
    allr = shares(panel, keys)
    for k, v in head.items():
        assert abs(allr[k] - v) < 1e-6, (k, allr[k], v)
    dz = [s["storm_key"] for s in c5["storms"] if s["storm"] in ("Delta", "Zeta")]
    assert len(dz) == 2, dz
    nodz = shares(panel, [k for k in keys if k not in dz])
    sens = pd.DataFrame([{"panel": name, **{k: x[k] for k in ("power", "transport", "damage", "unattributed",
                                                             "overattributed") if k in x},
                          "sites_out_report_sum": int(round(x["sites_out"])), "n_storms": x["n_storms"],
                          "n_reports": x["n_reports"]}
                         for name, x in (("all storms with cause columns (published headline)", allr),
                                         ("without Delta and Zeta", nodz))])
    sens.to_csv(OUT / "cause_shares_sensitivity.csv", index=False, lineterminator="\n")

    # flags
    caus = panel[panel[CAUSES].notna().all(axis=1) & panel.storm_key.isin(keys)]
    flags = []
    for (storm, state), g in caus.groupby(["storm", "state"], sort=True):
        if storm in ("Delta", "Zeta"):
            pair = "Laura to Delta" if storm == "Delta" else "Sally to Zeta"
            sub = co[(co.pair == pair) & (co.state == state)]
            share = 100 * g.out_damage.sum() / g.sites_out.sum() if g.sites_out.sum() else float("nan")
            earlier = pair.split(" to ")[0]
            sites = lambda n: f"{n} site{'' if n == 1 else 's'}"  # noqa: E731
            lead = (f"Damage-coded share of sites out {share:.1f}% over its reports, against {head['damage']:.1f}% "
                    "pooled across all storms with cause columns; ")
            if sub.empty:
                body = (f"none of its counties were in {earlier}'s reports, so carry-over from {earlier} cannot account "
                        "for it (data/derived/cause_carryover_check.csv)")
            else:
                body = (f"{len(sub)} of its counties were also in {earlier}'s reports, which list "
                        f"{sites(int(sub.before_sites_out.sum()))} out there at their last report "
                        f"({int(sub.before_damage.sum())} coded damage), against {int(sub.after_sites_out.sum())} out "
                        f"({int(sub.after_damage.sum())} coded damage) in {storm}'s first report "
                        "(data/derived/cause_carryover_check.csv). Whether earlier damage is coded again in the later "
                        "storm's filings is not established")
            flags.append({"storm": storm, "state": state, "flag": "anomalous", "reason": lead + body})
        elif storm == "Milton":
            sub = co[(co.pair == "Helene to Milton") & (co.state == state)]
            flags.append({"storm": storm, "state": state, "flag": "ok", "reason": (
                f"carry-over check run (Helene to Milton): {len(sub)} of its counties were also in Helene's reports, "
                f"which list {int(sub.before_sites_out.sum())} sites out there at their last report "
                f"({int(sub.before_damage.sum())} coded damage), against {int(sub.after_sites_out.sum())} out "
                f"({int(sub.after_damage.sum())} coded damage) in Milton's first report; no anomaly flagged "
                "(data/derived/cause_carryover_check.csv)") if len(sub) else
                "carry-over check run (Helene to Milton): none of its counties were in Helene's reports"})
        else:
            flags.append({"storm": storm, "state": state, "flag": "ok", "reason": "no carry-over check run; no issue known"})
    pd.DataFrame(flags).to_csv(OUT / "cause_quality_flags.csv", index=False, lineterminator="\n")

    zeta = next(s for s in c5["storms"] if s["storm"] == "Zeta")["pooled_over_reports"]["damage"]["value"]
    zp = panel[(panel.storm == "Zeta") & panel[CAUSES].notna().all(axis=1)]
    zrep = a.cause_by_report(zp)
    zrep = zrep[zrep.sites_out > 0]
    zeta_re = a.pooled_shares(zrep)["damage"]
    print(f"carry-over rows: {len(co)} ({co.pair.value_counts().to_dict()})")
    if chk is not None:
        print(f"PDF check: {chk.match.eq('y').sum()} of {len(chk)} rows match; {chk['in'].value_counts().to_dict()}")
    print(f"Zeta pooled damage share: published {zeta:.4f}%, recomputed {zeta_re:.4f}%")
    print(sens.to_string(index=False))


if __name__ == "__main__":
    main()
