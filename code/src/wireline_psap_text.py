"""The two sections the wireline/PSAP module reads (5.0.0), from each stored DIRS report PDF with pdfplumber.

  "Cable Systems and Wireline (Combined)"  subscribers out of service, as printed
  "911 Services"                           the status of Public Safety Answering Points (PSAPs), as printed

The FCC's .txt files leave the 911 section out of about a third of the reports, so only the PDFs are read. Text is
read page by page (pdfplumber's extract_text with x_tolerance=1.5); the page footer "As prepared by the Federal
Communications Commission: <date> <time>" and bare page numbers are dropped, since the 911 section often runs across a
page break. The standard opening paragraph of the 911 section ("The Public Safety and Homeland Security Bureau ...
individual PSAPs.") and everything from "The following chart" on (chart axis labels, not values) are cut.
"""
import re
from functools import lru_cache

import pandas as pd
import pdfplumber

from config import MANIFEST, RAW

FOOTER = re.compile(r"As prepared by the Federal Communications Commission:?[^\n]*?(?:a\.m\.|p\.m\.)(?: ?[ECMP][DS]T)?",
                    re.I)
PAGE_NO = re.compile(r"^\s*(?:\d{1,2}|P\s*a\s*g\s*e\s*\|\s*\d+)\s*$")
# the running header some reports print on every page (Nicole, 2022): it is not part of any section
HEADER = re.compile(r"(?:\d+\s+)?FC\s+Federal Communications Commission\s+Communications Status Report for Areas Impacted "
                    r"by[^\n]*\n(?:.*\n){0,6}?.*?this report[^\n]*\n?", re.I)
SECTION_END_911 = re.compile(r"\n\s*(?:Wireless Services|Cable Systems and Wireline|Broadcast|Wireline Services)\b")
SECTION_END_CABLE = re.compile(r"\n\s*(?:Broadcast|Television stations|AM Radio|FM Radio|Interoffice|Mandatory Disaster|"
                               r"Wireless Services|911 Services)\b")
BOILERPLATE_911 = re.compile(r"^.*?individual PSAPs\.", re.S)
CHART = re.compile(r"The following chart.*", re.S | re.I)
QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-",
                        " ": " ", "": "•", "": "•"})  # curly quotes, dashes, bullets


def reports() -> pd.DataFrame:
    """The in-scope reports (manifest status "ok"), in manifest order."""
    m = pd.read_csv(MANIFEST, dtype=str, keep_default_na=False)
    return m[m.status == "ok"].reset_index(drop=True)


@lru_cache(maxsize=None)
def report_text(doc_id: str) -> str:
    """The report's text, pages joined, footers and bare page numbers dropped."""
    with pdfplumber.open(RAW / "dirs" / f"{doc_id}.pdf") as pdf:
        pages = [p.extract_text(x_tolerance=1.5) or "" for p in pdf.pages]  # 3, the default, joins words in some 2017 reports ("4PSAPsaffectedin")
    text = "\n".join(pages).translate(QUOTES)
    text = FOOTER.sub("", text)
    text = HEADER.sub("", text)
    return "\n".join(ln for ln in text.splitlines() if not PAGE_NO.match(ln))


def section(doc_id: str, name: str) -> str | None:
    """The 911 or cable section's text (lines kept), or None if the report has no such heading."""
    text = report_text(doc_id)
    if name == "911":
        m = re.search(r"(?m)^\s*911 Services\s*$", text)
        if not m:
            return None
        body = text[m.end():]
        end = SECTION_END_911.search(body)
        body = body[:end.start()] if end else body
        body = BOILERPLATE_911.sub("", body, count=1)
    else:
        m = re.search(r"Cable Systems and Wireline \(Combined\)", text)
        if not m:
            return None
        body = text[m.end():]
        end = SECTION_END_CABLE.search(body)
        body = body[:end.start()] if end else body
    return CHART.sub("", body).strip()


def flat(s: str) -> str:
    """One line, single spaces; a word broken at a line end with a hyphen ("re-\\nrouted") is joined."""
    s = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "-", s)
    return re.sub(r"\s+", " ", s).strip()
