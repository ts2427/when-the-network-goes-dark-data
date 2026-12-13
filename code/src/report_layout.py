"""What each report's layout prints, for docs/wireline_psap_inventory.csv (5.0.0, Step 3 of Tim's finishing prompt of
2026-12-13). Read from the report PDF's text (wireline_psap_text.report_text), as printed:

  as of            the time and time zone of the report's "as of" line, as printed ("not printed" if there is none)
  cause columns    where sites out by cause are printed: "county rows" (cause columns in a county table), "state
                   total only" (a cause sentence or total with no county columns), "none"
  backup column    the states whose county table has a "Cell Sites Up but On Back-up Power" column, or "none"
  cable wording    how the cable/wireline section defines its figure: R1 "users who get service from cable system or
                   wireline providers" (2017), R2 "which may include the loss of telephone, television, and/or
                   Internet services", R3 "This includes the loss of ...", "none" (no definition printed)
  broadcast        the Broadcast section's station counts as printed: its sentences verbatim (spaces normalised),
                   without the lists of station call signs

The backup and cause rules read each county table's header: the lines between the last prose line (one ending with a
period or colon, or a bullet) and the table's first county row. They were checked against the panel's parsed columns
(step 3) for every report, by report and state.
"""
import re

STATES = {"Alabama": "AL", "Arkansas": "AR", "Florida": "FL", "Georgia": "GA", "Louisiana": "LA", "Mississippi": "MS",
          "North Carolina": "NC", "South Carolina": "SC", "Tennessee": "TN", "Texas": "TX", "Virginia": "VA",
          "Kentucky": "KY", "West Virginia": "WV"}
ROW = re.compile(r"^\s*(?:([A-Z]{2})\s+)?[A-Za-z][A-Za-z .'()-]*?\s+[\d,]+\s+[\d,]+\s+[\d.]+%")
HEADING = re.compile(r"^\s*(" + "|".join(STATES) + r")\s*:?\s*$", re.I)
PROSE_END = re.compile(r"[.:]\s*$|^\s*[•�]")
ASOF = re.compile(r"as of (?:(?P<d1>[A-Z][a-z]+\.?\s*\d{1,2}, ?\d{4}),? (?:at )?)?(?P<t>\d{1,2}(?::\d{2})? ?[ap]\.? ?m\.?)"
                  r"\s*\(?(?P<z>[ECMP][DS]T)?\)?(?:,? on (?P<d2>[A-Z][a-z]+\.?\s*\d{1,2}, ?\d{4}))?", re.I)
WORDING = [("R1", re.compile(r"users who get service from", re.I)),
           ("R2", re.compile(r"may include the loss of", re.I)),
           ("R3", re.compile(r"this includes the loss of", re.I))]


def as_of(text: str) -> tuple[str, str]:
    """(time, zone) as printed in the report's opening, or ("not printed", "")."""
    m = ASOF.search(re.sub(r"\s+", " ", text[:3000]))
    return (m.group("t"), m.group("z") or "not printed") if m else ("not printed", "")


def table_headers(text: str) -> list[tuple[str, str]]:
    """(state code, header text) for each county table: the header is the lines before its first county row."""
    lines, out, last, heading = text.splitlines(), [], -1, None
    for i, ln in enumerate(lines):
        h = HEADING.match(ln)
        if h:
            heading = STATES.get(h.group(1).title(), heading)
        m = ROW.match(ln)
        if m:
            if last != i - 1:
                j = i
                while j > max(last + 1, i - 25) and not PROSE_END.search(lines[j - 1]):
                    j -= 1
                head = "\n".join(lines[j:i])
                if "Served" in head and (m.group(1) or heading):
                    out.append((m.group(1) or heading, head))
            last = i
        elif ln.strip().startswith("TOTAL"):
            last = i
    return out


def backup_column(text: str) -> str:
    states = sorted({st for st, head in table_headers(text) if re.search(r"\bBack\b|Back-|Backup", head)})
    return "; ".join(states) or "none"


def cause_columns(text: str) -> str:
    if any("Damage" in head and "Transport" in head for _, head in table_headers(text)):
        return "county rows"
    flat = re.sub(r"\s+", " ", text)
    if re.search(r"(?:out|down) (?:of service )?(?:due to|because of|caused by)[^.]{0,40}(?:damage|transport|power)",
                 flat, re.I):
        return "state total only"
    return "none"


def cable_wording(cable_section: str) -> str:
    flat = re.sub(r"\s+", " ", cable_section or "")
    return "; ".join(k for k, rx in WORDING if rx.search(flat)) or "none"


CALL_SIGNS = re.compile(r"\s*\((?=[^()]{0,400}?[A-Z]{3})[^()]{0,400}\)|:\s*[A-Z]{2}\s+-\s+[A-Z0-9, -]{0,300}(?:and [A-Z0-9-]{1,12})?")  # bounded, no nested repeats


def broadcast(text: str) -> str:
    """The Broadcast section's sentences that give station counts, verbatim (spaces normalised), with the lists of
    station call signs left out; "not printed" if the report has no Broadcast section."""
    i = text.find("Broadcast")
    if i < 0:
        return "not printed"
    sec = text[i + len("Broadcast"):]
    end = re.search(r"\n\s*(?:Cable Systems and Wireline|Wireline|911 Services|Wireless Services|Special|Appendix)", sec)
    sec = sec[: end.start()] if end else sec[:4000]
    flat = CALL_SIGNS.sub("", re.sub(r"\s+", " ", sec.replace("\u2022", " ").replace("\ufffd", " "))).strip(" :")
    return flat or "no counts printed"
