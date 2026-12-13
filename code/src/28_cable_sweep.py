"""Step 28 (5.0.0): completeness sweep of the cable/wireline figures (Tim's decisions of 2026-12-13).

An independent read of every stored DIRS report PDF's "Cable Systems and Wireline (Combined)" section, compared with
the module's table, data/modules/wireline_psap/cable_wireline.csv. It reads the PDFs with poppler's pdftotext -layout
(the module reads them with pdfplumber, its second extraction with pypdfium2), classifies each section's layout with
its own rules, takes its own (geography, value) pairs, and fails if any in-scope report's pairs differ from the
module's. Written for the Step 0 check of 2026-12-13, which found the three reports the released step 17 had missed.

Layouts: sentence (a figure for the whole area, or for the one state the sentence names), state table (two-letter
codes, one per line), state list (state names on one line and figures on the next, or "State: N" items), statement
only (no figure). A report with no section, or a section none of these fits, fails the sweep.

Two rules came from false matches in its first run (2026-12-13): the heading is matched only as a line of its own,
never the summary paragraph's mention of "cable systems and wireline subscribers" (Michael 2018-10-21 to 24); and a
previous-day figure ("up from 26,716 subscribers out of service yesterday", Ian) is removed before figures are read.

Run on every build (run_all.py, after steps 25 to 27 and 17): any mismatch, a report with no section, or a section no
layout fits stops the build. It needs poppler's pdftotext (set PDFTOTEXT), as step 21 does; without it, it stops.

  python src/28_cable_sweep.py   # exit 1 on any mismatch
"""
import importlib
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

from config import MANIFEST, MODULES, RAW

PDFTOTEXT = os.environ.get("PDFTOTEXT", "pdftotext")
MODULE = MODULES / "wireline_psap" / "cable_wireline.csv"
STATES = {"Alabama": "AL", "Florida": "FL", "Georgia": "GA", "Louisiana": "LA", "Mississippi": "MS",
          "North Carolina": "NC", "South Carolina": "SC", "Tennessee": "TN", "Texas": "TX", "Virginia": "VA",
          "Kentucky": "KY", "West Virginia": "WV", "Arkansas": "AR", "Maryland": "MD", "Delaware": "DE",
          "New Jersey": "NJ", "Pennsylvania": "PA", "New York": "NY", "Puerto Rico": "PR", "Oklahoma": "OK",
          "U.S. Virgin Islands": "VI", "Virgin Islands": "VI"}
CODES = set(STATES.values())
NAME_RE = "|".join(re.escape(s) for s in sorted(STATES, key=len, reverse=True))
NUM = r"\d{1,3}(?:,\d{3})+|\d+"
# fix 1: the heading as a line of its own, not the summary paragraph's "cable systems and wireline subscribers"
HEAD = re.compile(r"^\s*(?:Cable\s+Systems?\s+and\s+Wireline(?:\s*\(Combined\))?|Wireline\s+and\s+Cable[^\n]*)\s*:?\s*$",
                  re.I | re.M)
END = re.compile(r"^\s*(Broadcast|Television|Radio|911\s+Services|Public\s+Safety\s+Answering|PSAP|Wireless|"
                 r"Cell\s+Site|Switching|Interoffice|Appendix)", re.I | re.M)
# fix 2: a previous-day figure is not a figure of this report
PREVIOUS_DAY = re.compile(rf"(?:up|down) from (?:at least )?(?:{NUM})(?: subscribers out of service)? yesterday", re.I)
SENTENCE = re.compile(rf"({NUM})\s*(?:\([^)]*\)\s*)?(?:cable system and wireline outage )?subscribers?"
                      rf"([^.]{{0,80}}?)out of service([^.;]{{0,120}})", re.I)


def layout_text(pdf: Path, cache: Path) -> str:
    out = cache / (pdf.stem + ".txt")
    if not out.exists():
        subprocess.run([PDFTOTEXT, "-layout", str(pdf), str(out)], check=True, capture_output=True)
    return out.read_text(encoding="utf-8", errors="replace")


def section(text: str) -> str | None:
    m = HEAD.search(text)
    if not m:
        return None
    rest = text[m.end():]
    e = END.search(rest)
    return rest[: e.start() if e else 2500]


def num(s: str) -> int:
    return int(s.replace(",", ""))


def classify(sec: str) -> tuple[str, list[tuple]]:
    """(layout, [(geography, value or None)]) for one section."""
    lines = [ln for ln in sec.splitlines() if ln.strip()]
    lines = [ln for ln in lines if not re.fullmatch(r"\s{40,}\d{1,3}\s*", ln)]  # page numbers, far right
    body = "\n".join(lines)
    rows = [re.fullmatch(rf"\s*([A-Z]{{2}})\s+({NUM}|None)\s*", ln) for ln in lines]
    rows = [r for r in rows if r and r.group(1) in CODES]
    if rows:
        return "state table", [(r.group(1), None if r.group(2) == "None" else num(r.group(2))) for r in rows]
    colon = re.findall(rf"({NAME_RE})\s*:\s*({NUM}|None)", body)
    if colon:
        return "state list", [(STATES[n], None if v == "None" else num(v)) for n, v in colon]
    for i, ln in enumerate(lines[:-1]):
        names = re.findall(NAME_RE, ln)
        if names and not re.sub(NAME_RE, "", ln).strip() and re.fullmatch(rf"\s*(?:(?:{NUM}|None)\s*)+", lines[i + 1]):
            vals = re.findall(rf"{NUM}|None", lines[i + 1])
            if len(vals) == len(names):
                return "state list", [(STATES[n], None if v == "None" else num(v)) for n, v in zip(names, vals)]
    flat = PREVIOUS_DAY.sub("", re.sub(r"\s+", " ", body))
    found = SENTENCE.findall(flat)
    if found:
        out = []
        for n, mid, where in found:
            named = sorted({STATES[s] for s in re.findall(NAME_RE, mid + where)})
            out.append((named[0] if len(named) == 1 else "disaster area", num(n)))
        return "sentence", out
    return "statement only", []


def sweep(cache: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every stored report PDF: its layout, and for the in-scope ones, any difference from the module."""
    mod = pd.read_csv(MODULE, dtype=str, keep_default_na=False)
    man = pd.read_csv(MANIFEST, dtype=str)
    recs, mism = [], []
    for pdf in sorted((RAW / "dirs").glob("*.pdf")):
        st = man.loc[man.doc_id == pdf.stem].iloc[0]
        sec = section(layout_text(pdf, cache))
        layout, pairs = ("no section", []) if sec is None else classify(sec)
        recs.append({"doc_id": pdf.stem, "storm": st.storm_name, "report_date": st.report_date, "status": st.status,
                     "layout": layout, "figures": len(pairs)})
        if st.status == "out_of_scope":
            continue
        mine = {(g, "" if v is None else str(v)) for g, v in pairs}
        m = mod[mod.doc_id == pdf.stem]
        theirs = {(g, v) for g, v in zip(m.geography, m.subscribers_out) if g != "none printed"}
        if sec is None or mine != theirs:
            mism.append({"doc_id": pdf.stem, "storm": st.storm_name, "report_date": st.report_date,
                         "layout": layout, "sweep_only": sorted(mine - theirs), "module_only": sorted(theirs - mine)})
    in_scope = set(man[man.status != "out_of_scope"].doc_id)
    for doc in sorted(in_scope - {r["doc_id"] for r in recs}):
        mism.append({"doc_id": doc, "storm": "", "report_date": "", "layout": "no stored PDF", "sweep_only": [],
                     "module_only": []})
    return pd.DataFrame(recs), pd.DataFrame(mism, columns=["doc_id", "storm", "report_date", "layout", "sweep_only",
                                                           "module_only"])


def main() -> int:
    if not importlib.import_module("21_cause_quality_check").require_poppler(PDFTOTEXT):
        raise SystemExit("step 28 needs poppler's pdftotext; none found. Set PDFTOTEXT (docs/update_procedure.md).")
    with tempfile.TemporaryDirectory() as tmp:
        reports, mism = sweep(Path(tmp))
    ins = reports[reports.status != "out_of_scope"]
    print(f"cable sweep: {len(reports)} PDFs, {len(ins)} in scope; layouts {ins.layout.value_counts().to_dict()}; "
          f"{len(mism)} differ from the module")
    if len(mism):
        print(mism.to_string(index=False))
    return 1 if len(mism) else 0


if __name__ == "__main__":
    sys.exit(main())
