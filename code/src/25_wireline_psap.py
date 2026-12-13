"""Step 25 (5.0.0, Part B of Tim's prompt of 2026-12-02): the cable/wireline and PSAP module, first extraction.

  python src/25_wireline_psap.py

Reads two sections of every in-scope DIRS report PDF (wireline_psap_text.py: "Cable Systems and Wireline (Combined)"
and "911 Services") and writes, under config.MODULES / "wireline_psap" (data/modules/wireline_psap/ here,
build/modules/wireline_psap/ in the data repository):

  cable_wireline.csv        subscribers out of service, one row per report and geography as printed
  psap_status.csv           PSAPs by status, one row per report, geography and status as printed
  psap_printed_totals.csv   every printed PSAP total the rows can be checked against
  unparsed.csv              911 sentences the rules could not read (left out of psap_status.csv, never guessed)

and docs/wireline_psap_inventory.csv (config.DOCS_BUILT): one row per report, what each section prints, in what form
and at what geography, with the layout notes the parser needs.

Rules (docs/wireline_psap_spec.md, the spec both extractions follow): values as printed, no imputation, no totals the
FCC did not print, no allocation to counties; the FCC's inconsistencies are checked and logged by step 27, never
corrected. No provider is named: these sections name none, and the PSAP names kept are public agencies'.
"""
import re
import sys

import pandas as pd

import report_layout as layout
import shared_reports
import wireline_psap_text as w
from config import DOCS_BUILT, MODULES

OUT = MODULES / "wireline_psap"
STATES = {"Alabama": "AL", "Florida": "FL", "Georgia": "GA", "Louisiana": "LA", "Mississippi": "MS",
          "North Carolina": "NC", "South Carolina": "SC", "Tennessee": "TN", "Texas": "TX", "Virginia": "VA",
          "Kentucky": "KY", "West Virginia": "WV", "Arkansas": "AR", "Maryland": "MD", "Delaware": "DE",
          "New Jersey": "NJ", "Pennsylvania": "PA", "New York": "NY", "Oklahoma": "OK", "Puerto Rico": "PR",
          "U.S. Virgin Islands": "VI", "US Virgin Islands": "VI", "Virgin Islands": "VI"}
CODES = sorted(set(STATES.values()))
NAME_RE = "|".join(re.escape(s) for s in sorted(STATES, key=len, reverse=True))
CODE_RE = "|".join(CODES)
NUM = r"\d{1,3}(?:,\d{3})+|\d+"
WORDS = {"no": 0, "none": 0, "both": 2, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
COUNT = rf"(?:{NUM}|{'|'.join(WORDS)})"


def to_int(s: str) -> int:
    s = s.strip().lower()
    return WORDS[s] if s in WORDS else int(s.replace(",", ""))


def previous(paren: str | None, n: int | None = None) -> int | None:
    """The previous day's figure from "(down from 17 yesterday)", "(same as yesterday)", "(up from none yesterday)"."""
    if not paren:
        return None
    m = re.search(rf"(?:up|down) from (?:at least )?({COUNT})(?: subscribers)?(?: out of service)?(?: yesterday)?\b",
                  paren, re.I)
    if m:
        return to_int(m.group(1))
    if re.search(r"same as yesterday|no change from yesterday", paren, re.I):
        return n
    return None


# ------------------------------------------------------------------------------------------- cable/wireline ----

SENTENCE = re.compile(rf"(?P<atleast>at least )?(?P<n>{NUM})\s*(?P<p1>\([^)]*\))?\s*(?:cable system and wireline outage )?"
                      rf"subscribers?\s*(?P<p2>\([^)]*\))?\s*out of service(?P<where>[^.;:]*)", re.I)
# "This is down from N yesterday" right after the figure's sentence, or after one clause ("; this includes the loss
# of telephone, television, and/or Internet services. This is up from 26,716 subscribers out of service yesterday", Ian)
THIS_IS = re.compile(rf"^(?:[;,][^.]{{0,200}})?\.?\s*This is (?:up|down) from ({NUM})(?: subscribers out of service)? "
                     r"yesterday", re.I)


def where_states(where: str) -> list[str]:
    where = re.sub(r"for Hurricane \w+", "", where)
    return [STATES[s] for s in re.findall(NAME_RE, where)]


def parse_cable(sec: str) -> list[dict]:
    lines = [ln.strip() for ln in sec.splitlines()]
    text = w.flat(sec)
    rows = []
    if re.search(r"Subscribers", sec) and re.search(r"Out of", sec):  # a state table: "XX N" lines after the header
        for ln in lines:
            m = re.fullmatch(rf"({CODE_RE}) ({NUM})", ln)
            if m:
                rows.append({"geography": m.group(1), "printed": m.group(2), "form": "state table"})
    for i, ln in enumerate(lines[:-1]):  # Ida: the state names on one line, their figures on the next
        names = re.findall(NAME_RE, ln)
        nums = re.fullmatch(rf"((?:{NUM})(?:\s+(?:{NUM}))*)", lines[i + 1])
        if names and re.fullmatch(rf"(?:(?:{NAME_RE})\s*)+", ln) and nums and len(nums.group(1).split()) == len(names):
            rows += [{"geography": STATES[s], "printed": n, "form": "state list"}
                     for s, n in zip(names, nums.group(1).split())]
    for m in re.finditer(rf"({NAME_RE}):\s*({NUM}|None)\b", text):  # Ian: "Florida: 441,799 Georgia: None"
        rows.append({"geography": STATES[m.group(1)], "printed": m.group(2), "form": "state list"})
    for m in SENTENCE.finditer(text):
        if re.search(r"from\s+$", text[max(0, m.start() - 12):m.start()]):  # "This is up from N subscribers ..."
            continue
        named = where_states(m.group("where"))
        prev = previous(m.group("p1")) or previous(m.group("p2"))
        after = THIS_IS.search(text[m.end():])
        if prev is None and after:
            prev = to_int(after.group(1))
        rows.append({"geography": named[0] if len(named) == 1 else "disaster area",
                     "states_named": ";".join(named) if len(named) > 1 else "", "printed": m.group("n"),
                     "at_least": "y" if m.group("atleast") else "n", "form": "sentence", "previous_day_printed": prev})
    if not rows:
        rows = [{"geography": "none printed", "printed": "", "form": "statement only"}]
    for r in rows:
        r.setdefault("states_named", "")
        r.setdefault("at_least", "n")
        r.setdefault("previous_day_printed", None)
        r["subscribers_out"] = to_int(r["printed"]) if re.fullmatch(NUM, r["printed"]) else None
    return rows


# ------------------------------------------------------------------------------------------------------ PSAPs ----

LOC = r"(?:ALI|Automatic Location (?:Information|Identification)|location information|location)"
STATUS_RULES = [  # (status, pattern), first match wins; parentheticals are removed before matching
    ("down", re.compile(r"\bdown with no re-?routes?\b|^\W*(?:PSAP )?down\b|\b(?:is|are|been|being) (?:reported )?"
                        r"(?:as )?(?:being )?down\b|\bis down\b", re.I)),
    ("operational without location or number", re.compile(rf"\b(?:operational|up)\b.*without {LOC} or "
                                                          r"(?:ANI|Automatic Numbering)", re.I)),
    ("rerouted with location", re.compile(rf"re-?\s?rout.*\bwith {LOC}", re.I)),
    ("rerouted without location", re.compile(rf"re-?\s?rout.*\b(?:without|with no|no) {LOC}", re.I)),
    ("rerouted, location not stated", re.compile(r"re-?\s?rout", re.I)),
    ("operational without location", re.compile(rf"\b(?:operational|up|receiving 911 calls)\b.*\b(?:without|with no|no) "
                                                rf"{LOC}", re.I)),
    ("operational with location", re.compile(rf"\b(?:operational|up)\b.*\bwith {LOC}", re.I)),
]
SKIP = re.compile(r"fully (?:functional|operational|restored)|taken off the list|since been restored|now fully|"
                  r"(?:has|have) been added|added (?:is|are) in bold|same PSAPs that were listed|"
                  r"appeared in yesterday|listed as affected yesterday|were on yesterday|^\W*(?:This|These) PSAPs?\b|"
                  r"no other outages|ones added are in bold|calls are going to|\breceiving location information\b", re.I)
# sentences that change what an earlier one said, or describe a status no category fits: logged as unparsed, not read
UNREAD = re.compile(r"all other re-?routes|unable to retrieve", re.I)
NONE_ALL = re.compile(r"\bno (?:outages affecting )?PSAP'?s?\b.*\b(?:affected|out of service)\b|no outages affecting|"
                      r"^\W*All PSAPs\b.*fully (?:functional|operational)|^\W*No PSAPs affected", re.I)
NONE_DOWN = re.compile(r"\bno PSAP'?s?\b.*\bdown\b", re.I)
NONE_REROUTED = re.compile(r"\bno PSAP'?s?\b.*\bre-?routed\b", re.I)
NONE_COUNT = re.compile(r"^\W*(?:PSAP )?(?P<label>[A-Za-z][\w /()-]*?):\s*None\b", re.I)
TOTAL = re.compile(rf"(?P<n>{COUNT})\s*(?P<p>\([^)]*\))?\s*PSAPs? (?:are )?affected(?P<where>\s*\(all from [^)]*\)|"
                   rf"(?:\s+in the reporting area)?(?:\s+in (?:the )?(?:{NAME_RE}))?)", re.I)
REROUTED_TOTAL = re.compile(rf"(?:There are )?(?P<n>{COUNT}) PSAPs? in (?P<s>{NAME_RE})(?: and (?P<n2>{COUNT}) PSAPs? in "
                            rf"(?P<s2>{NAME_RE}))? (?:have|has) (?:their|its) 911 calls rerouted to another PSAP\s*[.:]?\s*$",
                            re.I)
SUBJECT = re.compile(r"^(?P<names>.+?)\s+(?:has|have|is|are|was|were)\s+(?:been\s+|had\s+|its\s+|their\s+|either\s+|"
                     r"partially\s+|reported\s+)*(?:re-?\s?rout|rerout|reported|operational|up\b|down\b|receiving|"
                     r"evacuated|its 911|their 911|911 calls)", re.I)
LEAD = re.compile(rf"^\W*(?:Also,\s*|The following (?:primary |secondary )?PSAPs? (?:is|are|has|have)\b[^:.]*[:.]\s*|"
                  rf"The\s+|(?P<n>{COUNT})\s+(?:primary\s+|secondary\s+)?PSAPs?\s*(?:\([^)]*\))?,?\s*)", re.I)
SUFFIX = re.compile(rf"(?:,\s*|\s+)({CODE_RE}|Fl|Ga|Tx|La|Al|Ms)\.?$")
STATE_PART = re.compile(rf"^(?:{CODE_RE}|Fl|Ga|Tx|La|Al|Ms)\.?$")
IN_STATE = re.compile(rf"\s+in (?:the )?({NAME_RE})\b")


def status_of(s: str) -> str | None:
    bare = re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", "", s))
    for status, rule in STATUS_RULES:
        if rule.search(bare):
            return status
    return None


def split_names(s: str) -> list[str]:
    s = re.sub(r"\s+", " ", s).strip(" .:;,")
    s = re.sub(r"^(?:and|both)\s+", "", s)
    if not s:
        return []
    parts = re.split(r";\s*(?:and\s+)?", s) if ";" in s else re.split(r",\s*(?:and\s+)?|\s+and\s+", s)
    out = []
    for p in (x.strip(" .") for x in parts):
        if not p:
            continue
        if STATE_PART.match(p) and out:
            out[-1] = f"{out[-1]}, {p}"
        else:
            out.append(re.sub(r"^and\s+", "", p))
    return out


def state_of(name: str) -> str | None:
    m = SUFFIX.search(name)
    return m.group(1).upper() if m else None


def units(sec: str) -> list[tuple[str, str]]:
    """("geo", code) markers and ("text", statement) units, in order."""
    text = w.flat(sec)
    # a count line printed without a full stop before it ("being down. 8 PSAPs", "Bulloch County 7 PSAPs", "...GA) Two
    # PSAPs"): a break before it, unless the number belongs to the sentence ("a total of 29 ... PSAPs", "and 2 PSAPs")
    text = re.sub(rf"(?<=\S) (?=(?:{COUNT}) (?:\([^)]*\) )?PSAPs?\b)", " • ", text, flags=re.I)
    text = re.sub(r"(?i)\b(of|and|are|were|with|There|There are|from|,) • ", r"\1 ", text)
    text = re.sub(r", • ", ", ", text)
    marker = re.compile(rf"(?:(?<=^)|(?<=[\s•.]))(?:In |For )?(?P<name>{NAME_RE}|{CODE_RE}):(?!\s*(?:{NUM}|None)\b)")
    out = []
    for piece in re.split(r"\s*•\s*", text):
        pos = 0
        for m in marker.finditer(piece):
            out += sentences(piece[pos:m.start()])
            name = m.group("name")
            out.append(("geo", STATES.get(name, name)))
            pos = m.end()
        out += sentences(piece[pos:])
        out.append(("break", ""))
    return out


ABBR = re.compile(r"(?:\bSt|\bFt|\bMt|\bJr|\bDr|\bSr|U\.S|\bNo)\.$")


def sentences(s: str) -> list[tuple[str, str]]:
    out, start = [], 0
    # never before "(": a parenthesis after a full stop belongs to the statement; but a closing parenthesis printed with
    # no full stop before the next sentence (Irma, 2017: "...Sanibel Police Department) In addition, ...") ends one
    for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z])|(?<=\))\s+(?=(?:The|In addition|There|Two|One)\b)", s):
        if ABBR.search(s[start:m.start()]):
            continue
        out.append(s[start:m.start()].strip())
        start = m.end()
    out.append(s[start:].strip())
    return [("text", x) for x in out if x and x not in (".", ":")]


def parse_psap(sec: str) -> tuple[list[dict], list[dict], list[str]]:
    """(status rows, printed totals, unparsed sentences) for one report's 911 section."""
    rows, totals, unparsed = [], [], []
    geo, pending, skipping = None, None, False

    def add(status, names, n_printed, prev, note, geo_here):
        names = [x for x in names if x]
        by_state = {}
        if geo_here:
            by_state = {geo_here: names}
        else:
            states = [state_of(x) for x in names]
            if names and all(states):
                for x, st in zip(names, states):
                    by_state.setdefault(st, []).append(x)
            else:
                by_state = {"disaster area": names}
        if n_printed is not None and len(by_state) > 1:  # one printed count over several states: a total to check
            totals.append({"geography": "disaster area", "scope": status, "printed_total": n_printed,
                           "previous_day_printed": prev})
            n_printed, prev = None, None
        for g, ns in by_state.items():
            rows.append({"geography": g, "status": status,
                         "psaps": n_printed if n_printed is not None else len(ns),
                         "count_basis": "printed" if n_printed is not None else "named",
                         "psaps_named": "; ".join(ns), "previous_day_printed": prev, "note": note})

    def close(pend):
        """End a count line's names: if they all fell in one state, the printed count is that state's row."""
        if pend and pend.get("total") is not None and pend["rows"]:
            geos = {rows[i]["geography"] for i in pend["rows"]}
            if len(geos) == 1:
                first, *more = pend["rows"]
                rows[first].update(psaps=pend["count"], count_basis="printed", previous_day_printed=pend["prev"])
                for i in more:  # the same state's names in two pieces: one row
                    rows[first]["psaps_named"] = "; ".join(x for x in (rows[first]["psaps_named"],
                                                                         rows[i]["psaps_named"]) if x)
                    rows[i] = None
                totals[pend["total"]] = None
        return None

    for kind, s in units(sec):
        if kind == "geo":
            geo = s
            continue
        if kind == "break":
            skipping, pending = False, close(pending)
            continue
        bare = re.sub(r"\([^)]*\)", "", s)
        if SKIP.search(s) and not NONE_ALL.search(bare):
            skipping = bool(re.search(r":\s*$", s)) or skipping
            pending = close(pending)
            continue
        totals_here = [m for m in TOTAL.finditer(s) if to_int(m.group("n")) != 0]
        if totals_here:
            for m in totals_here:
                where = m.group("where") or ""
                named = re.findall(NAME_RE, where)
                g = STATES[named[0]] if named and "but" not in where else (geo or "disaster area")
                n = to_int(m.group("n"))
                totals.append({"geography": g, "scope": "affected (any)", "printed_total": n,
                               "previous_day_printed": previous(m.group("p"), n)})
            pending = close(pending)
            continue
        m = REROUTED_TOTAL.search(s)
        if m:
            for n, st in ((m.group("n"), m.group("s")), (m.group("n2"), m.group("s2"))):
                if n:
                    totals.append({"geography": STATES[st], "scope": "rerouted (any)", "printed_total": to_int(n),
                                   "previous_day_printed": None})
            geo = STATES[m.group("s")] if not m.group("s2") else geo
            pending = close(pending)
            continue
        none_label = NONE_COUNT.match(s)
        if none_label:  # Irma: "Down with no re-routes: None"
            st = status_of(none_label.group("label"))
            if st:
                rows.append({"geography": geo or "disaster area", "status": st, "psaps": 0,
                             "count_basis": "none statement", "psaps_named": "", "previous_day_printed": None,
                             "note": ""})
                continue
        if re.match(r"^\W*(?:There (?:are|were) )?no\b|^\W*All PSAPs\b|^\W*No PSAP", bare, re.I):
            st = ("affected (any)" if NONE_ALL.search(bare) and not NONE_DOWN.search(bare) else
                  "down" if NONE_DOWN.search(bare) else "rerouted (any)" if NONE_REROUTED.search(bare) else None)
            if st == "affected (any)" and re.search(r"down/out of service", bare):
                st = "down"
            if st:
                prev = previous(s, 0)
                m_none = IN_STATE.search(bare)
                rows.append({"geography": STATES[m_none.group(1)] if m_none else geo or "disaster area", "status": st,
                             "psaps": 0, "count_basis": "none statement", "psaps_named": "",
                             "previous_day_printed": prev, "note": ""})
                pending = close(pending)
                continue
        if UNREAD.search(s):
            unparsed.append(s)
            continue
        status = status_of(s)
        if status is None:
            if pending and not skipping:  # names under a state heading, for the count line above (Michael)
                before = len(rows)
                add(pending["status"], split_names(s), None, None, "", geo)
                pending["rows"] += list(range(before, len(rows)))
                pending["named"] += len(split_names(s))
                continue
            if not skipping and not re.fullmatch(r"\W*", s):
                unparsed.append(s)
            continue
        if pending and pending["count"] is not None:
            pending = close(pending)
        note = "; ".join(x for x in (
            "partially re-routed" if re.search(r"partially", s, re.I) else "",
            "a secondary PSAP" if re.search(r"secondary PSAP", s, re.I) else "",
            "evacuated" if re.search(r"evacuat", s, re.I) else "",
            "reroute in place before the storm" if re.search(r"prior to the hurricane", s, re.I) else "",
            "worded as unable to retrieve location information and ANI" if re.search(r"unable to retrieve", s, re.I)
            else "") if x)
        lead = LEAD.match(s)
        n_printed = to_int(lead.group("n")) if lead and lead.group("n") else None
        count_label = re.search(rf":\s*(?P<n>{COUNT}|None)\s*(?:\((?P<names>.*)\))?\s*$", s)  # Irma: "Up without ALI: 9 (...)"
        prev = previous((re.search(r"\(([^)]*yesterday[^)]*)\)", s) or [None, None])[1], n_printed)
        geo_here = geo
        m_in = IN_STATE.search(re.sub(r"\([^)]*\)", "", s))
        if m_in and not re.search(r"re-?\s?routed to\b[^.]*\bin\b", s[:m_in.start() + 1] if m_in else ""):
            geo_here = STATES[m_in.group(1)]
        names = []
        paren = [p for p in re.findall(r"\(([^)]*)\)", s)
                 if not re.search(r"yesterday|^(?:ALI|ANI|PSSC|DIRS)$|Automatic|Numbering|Location", p)]
        if count_label:
            n_printed = to_int(count_label.group("n"))
            body = count_label.group("names") or ""
            if re.search(r"^both PSAPs in (?:the )?(.+)$", body):
                where = re.findall(NAME_RE, body)
                geo_here = STATES[where[0]] if where else geo_here
            else:
                names = split_names(body)
        elif re.search(r":\s*$", s) or (re.match(r"^\W*The following", s) and not re.search(r"[:.]\s*\S", s.rstrip(". "))):
            # "8 PSAPs ... have been re-routed with ALI:" (Michael) or "The following PSAPs are operational without
            # ALI." (Helene): the names follow, under state headings or in the next sentence. A count printed on such
            # a line is for every state it lists: a total for the disaster area, checked against the rows.
            pending = {"status": status, "count": n_printed, "named": 0, "rows": [], "total": None, "prev": prev}
            if n_printed is not None:
                pending["total"] = len(totals)
                totals.append({"geography": "disaster area" if not m_in else geo_here, "scope": status,
                               "printed_total": n_printed, "previous_day_printed": prev})
            continue
        elif ":" in s and (both := re.match(rf"\s*({COUNT}) PSAPs? in (?:the )?({NAME_RE})", s.split(":", 1)[1], re.I)):
            n_printed, geo_here = to_int(both.group(1)), STATES[both.group(2)]
        elif ":" in s and status_of(s.split(":", 1)[0]) and re.match(r"\s*[A-Z]", s.split(":", 1)[1]):
            # the status, a colon, then the names ("PSAP down with no re-route: Calhoun County Sheriff, TX.")
            names = split_names(s.split(":", 1)[1])
        elif re.match(r"^\W*The following", s) and re.search(r"\.\s+(?=[A-Z])", s):
            names = split_names(re.split(r"\.\s+(?=[A-Z])", s, maxsplit=1)[1])
        elif paren and n_printed is not None:
            names = split_names(paren[0])
        else:
            m = SUBJECT.match(LEAD.sub("", s, count=1) if lead and not lead.group("n") else s)
            subj = m.group("names") if m else ""
            subj = re.sub(r"^\W*(?:Also,\s*|The\s+)", "", subj)
            subj = re.sub(r",\s*a (?:primary|secondary) PSAP,?$", "", subj)
            subj = re.sub(rf"^(?:{COUNT})\s+PSAPs?\s*(?:\(([^)]*)\))?,?\s*",
                          lambda x: "" if not x.group(1) or "yesterday" in x.group(1) else x.group(1), subj, flags=re.I)
            subj = IN_STATE.sub("", subj)
            names = split_names(subj)
        names = [IN_STATE.sub("", x) for x in names]
        if n_printed is None and not names:
            unparsed.append(s)
            continue
        add(status, names, n_printed, prev, note, geo_here)
        pending = close(pending)
    close(pending)
    return combine([r for r in rows if r]), [t for t in totals if t], unparsed


def combine(rows: list[dict]) -> list[dict]:
    """One row per geography and status (the spec's grain): a status printed in two statements for the same state
    (Florence's "Also, ... a secondary PSAP, has ..."; Ida's bullets) is one row, its counts added and names joined."""
    out = {}
    for r in rows:
        k = (r["geography"], r["status"])
        if k not in out:
            out[k] = dict(r)
            continue
        o = out[k]
        o["psaps"] += r["psaps"]
        o["count_basis"] = o["count_basis"] if o["count_basis"] == r["count_basis"] else "printed and named"
        o["psaps_named"] = "; ".join(x for x in (o["psaps_named"], r["psaps_named"]) if x)
        o["previous_day_printed"] = None  # a previous-day figure belongs to one printed count, not to a sum
        o["note"] = "; ".join(dict.fromkeys(x for x in (o["note"], r["note"]) if x))
    return list(out.values())


# --------------------------------------------------------------------------------------------------- inventory ----

def inventory_row(r, cable_rows: list[dict], psap_rows: list[dict], totals: list[dict], cable_sec: str,
                  psap_sec: str) -> dict:
    forms = sorted({c["form"] for c in cable_rows})
    geos = sorted({c["geography"] for c in cable_rows})
    level = ("none" if geos == ["none printed"] else "total" if set(geos) <= {"disaster area"} else
             "state" if "disaster area" not in geos else "total and state")
    named = any(p["count_basis"] == "named" for p in psap_rows)
    counted = any(p["count_basis"] == "printed" for p in psap_rows)
    nones = all(p["count_basis"] == "none statement" for p in psap_rows) and psap_rows
    psap_form = ("none-affected statements only" if nones else
                 "; ".join(x for x in ("counts by status" if counted else "", "names by status" if named else "",
                                       "printed total" if totals else "") if x) or "not read")
    psap_geo = sorted({p["geography"] for p in psap_rows} | {t["geography"] for t in totals})
    notes = []
    if not (w.RAW / "dirs" / f"{r.doc_id}.txt").exists() or "911 Services" not in re.sub(
            r"\s+", " ", (w.RAW / "dirs" / f"{r.doc_id}.txt").read_text(encoding="utf-8", errors="replace")):
        notes.append("911 section in the PDF only (the FCC's .txt omits it)")
    if any(c.get("at_least") == "y" for c in cable_rows):
        notes.append("cable figure printed as 'at least'")
    if re.search(r"switching cent", cable_sec, re.I):
        notes.append("switching centres out and on backup power printed (not parsed)")
    if re.search(r"double/triple", cable_sec, re.I):
        notes.append("FCC note: earlier cable figures double/triple-counted some filings (removed from this report on)")
    if re.search(r"large percentages", cable_sec, re.I):
        notes.append("cable: 'large percentages' of consumers out in PR and USVI, no figure")
    if re.search(r"(?m)^\s*(?:" + NAME_RE + r")(?:\s+(?:" + NAME_RE + r"))+\s*$", cable_sec):
        notes.append("state list: the state names on one line, the figures on the next")
    rep = w.report_text(r.doc_id)
    asof = layout.as_of(rep)
    if re.search(r"Number of PSAPs Affected|trend in the (?:effects on PSAPs|number of PSAPs)|number of PSAPs affected",
                 rep, re.I):
        notes.append("PSAP chart by date (an image, no values in the text)")
    if re.search(r"Wireline/Cable Users Affected|trends? in the number of subscribers", rep, re.I):
        notes.append("cable chart by date (an image, no values in the text)")
    if re.search(r"taken off the list|now fully|since been restored|listed as affected yesterday", psap_sec, re.I):
        notes.append("PSAPs restored since the previous report are listed (not counted)")
    if re.search(r"PSAPs?\b[^\n]*:\s*\n\s*(?:" + NAME_RE + r"|" + CODE_RE + r"):", psap_sec):
        notes.append("a count line, then the names under state headings")
    return {"doc_id": r.doc_id, "storm": r.storm_name, "nhc_id": r.nhc_id, "report_date": r.report_date,
            "cable_printed": "n" if level == "none" else "y", "cable_geography": level,
            "cable_form": "; ".join(forms), "cable_total_printed": "; ".join(
                f"{c['geography']} {c['printed']}" for c in cable_rows if c["form"] == "sentence"),
            "psap_printed": "y" if psap_rows or totals else "n", "psap_form": psap_form,
            "psap_geography": "; ".join(psap_geo),
            "psap_totals_printed": "; ".join(f"{t['geography']} {t['scope']} {t['printed_total']}" for t in totals),
            "layout_notes": "; ".join(notes),
            # 5.0.0 (Step 3 of Tim's finishing prompt): the rest of each report's layout, from the PDF (report_layout.py)
            "as_of_time": asof[0], "as_of_zone": asof[1], "cause_columns": layout.cause_columns(rep),
            "backup_column": layout.backup_column(rep), "cable_wording": layout.cable_wording(cable_sec),
            "broadcast_printed": layout.broadcast(rep)}


def main():
    reps = w.reports()
    cable, psap, totals, unparsed, inv = [], [], [], [], []
    for r in reps.itertuples():
        base = {"doc_id": r.doc_id, "storm": r.storm_name, "report_date": r.report_date}
        csec, psec = w.section(r.doc_id, "cable") or "", w.section(r.doc_id, "911") or ""
        c = parse_cable(csec)
        p, t, u = parse_psap(psec)
        for x in c:  # 5.0.0: a state figure of a shared report goes to the storm whose counties it covers
            a = shared_reports.attribute(r.doc_id, r.storm_name, f"{r.nhc_id}_{r.dirs_activation_date}", r.nhc_id,
                                         x["geography"])
            cable.append({**base, **x, "storm": a["storm"], "shared_report": a["shared_report"]})
        psap += [{**base, **x} for x in p]
        totals += [{**base, **x} for x in t]
        unparsed += [{**base, "section": "911", "sentence": x} for x in u]
        inv.append(inventory_row(r, c, p, t, csec, psec))
    OUT.mkdir(parents=True, exist_ok=True)
    DOCS_BUILT.mkdir(parents=True, exist_ok=True)
    cable_cols = ["doc_id", "storm", "report_date", "geography", "states_named", "subscribers_out", "printed", "at_least",
                  "form", "previous_day_printed", "shared_report"]
    psap_cols = ["doc_id", "storm", "report_date", "geography", "status", "psaps", "count_basis", "psaps_named",
                 "previous_day_printed", "note"]
    total_cols = ["doc_id", "storm", "report_date", "geography", "scope", "printed_total", "previous_day_printed"]
    write(pd.DataFrame(cable, columns=cable_cols), OUT / "cable_wireline.csv", ["report_date", "doc_id", "geography"])
    write(pd.DataFrame(psap, columns=psap_cols), OUT / "psap_status.csv",
          ["report_date", "doc_id", "geography", "status"])
    write(pd.DataFrame(totals, columns=total_cols), OUT / "psap_printed_totals.csv",
          ["report_date", "doc_id", "geography", "scope"])
    write(pd.DataFrame(unparsed, columns=["doc_id", "storm", "report_date", "section", "sentence"]),
          OUT / "unparsed.csv", ["report_date", "doc_id"])
    write(pd.DataFrame(inv), DOCS_BUILT / "wireline_psap_inventory.csv", ["report_date", "doc_id"])
    print(f"wireline_psap: {len(reps)} reports; cable {len(cable)} rows, psap {len(psap)} rows, "
          f"totals {len(totals)}, unparsed {len(unparsed)}")
    return 0


def write(d: pd.DataFrame, path, order: list[str]) -> None:
    for c in ("subscribers_out", "previous_day_printed", "psaps", "printed_total"):
        if c in d:
            d[c] = d[c].astype("Int64")
    d.sort_values(order, kind="stable").to_csv(path, index=False, lineterminator="\n")


if __name__ == "__main__":
    sys.exit(main())
