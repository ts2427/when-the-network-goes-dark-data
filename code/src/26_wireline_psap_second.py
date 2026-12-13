"""Step 26 (5.0.0, Part B): the wireline/PSAP module's second, independently coded extraction (double entry).

  python src/26_wireline_psap_second.py [OUTPUT_DIR]

Written by an AI review agent (2026-12-02) from the extraction spec alone (docs/wireline_psap_spec.md), without
access to step 25's code or output, and reading the PDFs with a different library (pypdfium2; step 25 uses
pdfplumber). Step 27 compares the two row by row; step 25's rows are the ones published.

Reads the "Cable Systems and Wireline (Combined)" and "911 Services" sections of the FCC DIRS Communications Status
Report PDFs (pypdfium2 only) for the reports with status "ok" in the manifest, and writes cable_wireline.csv,
psap_status.csv and psap_printed_totals.csv as the extraction spec defines them, plus unparsed.csv: the sentences that
defeat the generic rules below (left out of the three outputs, never guessed). No per-document rules.
"""
import csv
import re
import sys
from pathlib import Path

import pypdfium2 as pdfium

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

CABLE_HDR = "Cable Systems and Wireline (Combined)"
PSAP_HDR = "911 Services"
SECTION_HDRS = {"Wireless Services", CABLE_HDR, PSAP_HDR, "Broadcast",
                "Special Temporary Authority (STA)/Waivers/Extensions", "Mandatory Disaster Response Initiative"}
# Lines after which a section's text is no longer section prose (next heading, chart labels, appendix, footnotes)
STOP_RE = re.compile(r"^(Broadcast\b|APPENDIX\b|The following chart|Television stations? status|\d+ These are )")

STATES = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO",
    "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC", "Florida": "FL", "Georgia": "GA",
    "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY",
    "Louisiana": "LA", "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH",
    "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY", "North Carolina": "NC", "North Dakota": "ND",
    "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI",
    "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT", "Vermont": "VT",
    "Virginia": "VA", "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
    "Puerto Rico": "PR", "U.S. Virgin Islands": "VI", "US Virgin Islands": "VI", "Virgin Islands": "VI",
}
CODES = set(STATES.values())
_NAMES_ALT = "|".join(re.escape(n) for n in sorted(STATES, key=len, reverse=True))
STATE_NAME_RE = re.compile(rf"\b(?:the\s+)?({_NAMES_ALT})\b")
# "in Louisiana", "in the U.S. Virgin Islands", "from Texas" (a state the sentence places the figure or PSAPs in)
IN_STATE_RE = re.compile(rf"\b(?:in|from)\s+(?:the\s+)?({_NAMES_ALT})\b")
# A state suffix on a PSAP name: "Kennesaw PD GA", "Portland Police Department, TX", "Columbia County, Fl",
# "Pickens Law Enforcement Center – South Carolina"
SUFFIX_RE = re.compile(rf"(?:,\s*|\s+|\s*[–-]\s*)([A-Z][A-Za-z]|{_NAMES_ALT})$")
HEADING_RE = re.compile(rf"^(?:In\s+|For\s+)?(?:the\s+)?({_NAMES_ALT}|[A-Z]{{2}})\s*:\s*(.*)$", re.S)

WORDS = {"zero": 0, "none": 0, "no": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
         "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
         "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "both": 2}
NUMWORD = r"(?:\d[\d,]*|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|" \
          r"fifteen|sixteen|seventeen|eighteen|nineteen|twenty|both)"
ABBREV = {"St", "Ft", "Mt", "U.S", "Dr", "Jr", "Sr", "Co", "No", "Inc", "Dept"}
BULLETS = ("•", "", "", "", "▪")

DISASTER = "disaster area"
DOWN = "down"
RR_WITH = "rerouted with location"
RR_WITHOUT = "rerouted without location"
RR_NS = "rerouted, location not stated"
OP_WITHOUT = "operational without location"
OP_WITHOUT_ANI = "operational without location or number"
OP_WITH = "operational with location"
AFFECTED_ANY = "affected (any)"
RR_ANY = "rerouted (any)"

STATUS_KW = re.compile(r"\b(down|re-?rout\w*|operational|out of service|affected|affecting|ALI|location|up|"
                       r"receiving|functional|functioning|lost power|No PSAP)", re.I)
SKIP_RE = re.compile(r"taken off|restored|fully functional|fully operational|functioning normally|been added|"
                     r"in bold|same PSAPs|no other outages", re.I)
UNSURE_RE = re.compile(r"\beither\b|\ball other\b|unable to|do not know|lost power", re.I)
PREV_PAREN_RE = re.compile(r"\s*\(([^()]*\b(?:yesterday|up from|down from|same as|no change)\b[^()]*)\)", re.I)


# ----------------------------------------------------------------------------------------------- PDF text

def pdf_lines(path: Path) -> list[str]:
    pdf = pdfium.PdfDocument(str(path))
    try:
        text = "\n".join(pdf[i].get_textpage().get_text_range() for i in range(len(pdf)))
    finally:
        pdf.close()
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    out: list[str] = []
    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            continue
        if out and out[-1].endswith("￾"):  # a word broken across lines
            out[-1] = out[-1][:-1] + "-" + line
            continue
        out.append(line)
    return [ln.replace("￾", "-") for ln in out]


def section(lines: list[str], name: str) -> list[str]:
    cur, buf = None, []
    for ln in lines:
        if ln in SECTION_HDRS:
            cur = ln
            continue
        if re.match(r"P a g e \| \d+$", ln) or ln.startswith("As prepared by the Federal"):
            continue
        if cur == name:
            buf.append(ln)
    return buf


def clean_section(lines: list[str]) -> list[str]:
    """Cut at the first stop line; drop lone page/footnote numbers and footnote marks after a full stop."""
    out = []
    for ln in lines:
        if STOP_RE.match(ln):
            break
        if re.fullmatch(r"\d{1,2}", ln):
            continue
        out.append(re.sub(r"(?<=[A-Za-z)])\.\d$", ".", ln))
    return out


def split_sentences(text: str) -> list[str]:
    """Split at '. ' + capital/opening paren outside parentheses, not after an abbreviation."""
    out, depth, start = [], 0, 0
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch == "." and depth == 0 and i + 2 <= len(text):
            j = i + 1
            while j < len(text) and text[j] == " ":
                j += 1
            if j > i + 1 and j < len(text) and (text[j].isupper() or text[j] in "(•["):
                word = re.search(r"([A-Za-z.]+)$", text[start:i])
                w = word.group(1) if word else ""
                if w not in ABBREV and not re.fullmatch(r"[A-Z]", w):
                    out.append(text[start:i + 1].strip())
                    start = j
                    i = j
                    continue
        i += 1
    tail = text[start:].strip()
    if tail:
        out.append(tail)
    merged: list[str] = []
    for s in out:  # a sentence that is only a parenthesis belongs to the one before ("... down. (Name, FL).")
        if merged and re.fullmatch(r"\(.*\)\.?", s):
            merged[-1] = merged[-1] + " " + s
        else:
            merged.append(s)
    return merged


def to_int(tok: str) -> int | None:
    t = tok.strip().lower().replace(",", "")
    if t.isdigit():
        return int(t)
    return WORDS.get(t)


def state_code(name: str) -> str:
    return STATES[re.sub(r"^the\s+", "", name)]


# ----------------------------------------------------------------------------------------------- cable

FIG_RE = re.compile(r"(?P<al>at least\s+)?(?P<n>\d{1,3}(?:,\d{3})+|\d+)\s*(?:\([^)]*\)\s*)?"
                    r"(?:cable system and wireline outage\s+)?subscribers", re.I)
PREV_RE = re.compile(r"\b(?:up|down)\s+from\s+(?:at least\s+)?(\d[\d,]*)", re.I)
SAME_RE = re.compile(r"\b(?:same as|no change from)\s+yesterday", re.I)
TABLE_WORDS = {"State", "Subscribers", "Out", "of", "Service"}
VALUE = r"(\d{1,3}(?:,\d{3})+|\d+|None)"


def state_names_only(line: str) -> list[str] | None:
    """The state codes if the line is nothing but full state names, else None."""
    rest, codes = line.strip(), []
    while rest:
        m = re.match(rf"({_NAMES_ALT})(?:\s+|$)", rest)
        if not m:
            return None
        codes.append(STATES[m.group(1)])
        rest = rest[m.end():]
    return codes or None


def parse_cable(lines: list[str]) -> tuple[list[dict], list[str]]:
    rows, unparsed, prose = [], [], []
    i = 0
    while i < len(lines):
        ln = lines[i]
        words = ln.split()
        if words and set(words) <= TABLE_WORDS:  # a state table header ("State / Subscribers / Out of / Service")
            hdr = []
            while i < len(lines) and lines[i].split() and set(lines[i].split()) <= TABLE_WORDS:
                hdr += lines[i].split()
                i += 1
            if "Subscribers" not in hdr:
                continue
            while i < len(lines):
                m = re.fullmatch(rf"([A-Z]{{2}})\s+{VALUE}", lines[i])
                if not m or m.group(1) not in CODES:
                    break
                rows.append(cable_row(m.group(1), "", m.group(2), False, "state table", None))
                i += 1
            continue
        codes = state_names_only(ln)
        if codes and i + 1 < len(lines):  # Ida: the state names, then the numbers in the same order
            vals = lines[i + 1].split()
            if len(vals) == len(codes) and all(re.fullmatch(VALUE, v) for v in vals):
                for c, v in zip(codes, vals):
                    rows.append(cable_row(c, "", v, False, "state list", None))
                i += 2
                continue
        items = re.findall(rf"({_NAMES_ALT}):\s*{VALUE}", ln)  # Ian: "Florida: 441,799"
        if items and re.fullmatch(rf"(?:\s*(?:{_NAMES_ALT}):\s*{VALUE})+\s*", ln):
            for name, v in items:
                rows.append(cable_row(STATES[name], "", v, False, "state list", None))
            i += 1
            continue
        prose.append(ln)
        i += 1
    last = None
    for s in split_sentences(" ".join(prose)):
        m = FIG_RE.search(s)
        if re.match(r"^This is (?:up|down) from", s, re.I):
            m = None  # "This is up from 26,716 subscribers out of service yesterday." is the previous day's figure
        if re.search(r"switching cent", s, re.I) and not re.search(r"subscribers", s, re.I):
            continue  # switching-centre counts (Harvey, Irma 2017) are not part of this table
        if m:
            after = s[m.end():]
            after = re.split(r"\.\s|;", after)[0]
            codes = []
            for nm in STATE_NAME_RE.findall(after):
                c = state_code(nm)
                if c not in codes:
                    codes.append(c)
            prev = PREV_RE.search(s[m.start():])
            prev_v = int(prev.group(1).replace(",", "")) if prev else None
            if prev_v is None and SAME_RE.search(s):
                prev_v = int(m.group("n").replace(",", ""))
            if len(codes) == 1:
                geo, named = codes[0], ""
            else:
                geo, named = DISASTER, ";".join(sorted(codes)) if len(codes) > 1 else ""
            last = cable_row(geo, named, m.group("n"), bool(m.group("al")), "sentence", prev_v)
            rows.append(last)
        elif last is not None and re.match(r"^(?:This|this) is (?:up|down)", s) and PREV_RE.search(s):
            if last["previous_day_printed"] == "":
                last["previous_day_printed"] = int(PREV_RE.search(s).group(1).replace(",", ""))
        elif re.search(r"subscribers", s, re.I) and re.search(r"\d", s):
            unparsed.append(s)
        elif re.search(r"\d", s) and re.search(r"\b(up|down) from\b", s) and last is not None:
            unparsed.append(s)
    if not rows:
        rows.append({"geography": "none printed", "states_named": "", "subscribers_out": "", "printed": "",
                     "at_least": "n", "form": "statement only", "previous_day_printed": ""})
    return rows, unparsed


def cable_row(geo, named, printed, at_least, form, prev) -> dict:
    return {"geography": geo, "states_named": named,
            "subscribers_out": "" if printed == "None" else int(printed.replace(",", "")),
            "printed": printed, "at_least": "y" if at_least else "n", "form": form,
            "previous_day_printed": "" if prev is None else prev}


# ----------------------------------------------------------------------------------------------- 911

def psap_sentences(lines: list[str]) -> list[str]:
    """Join the section into pieces (bullets, headings and finished sentences start a new piece), then sentences."""
    text = "\n".join(lines)
    text = re.sub(r"^.*?individual PSAPs\.\s*", "", text, count=1, flags=re.S) if "individual PSAPs." in text \
        else text
    pieces: list[str] = []
    prev_end = True
    for ln in text.split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        bullet = ln.startswith(BULLETS)
        if bullet:
            ln = ln.lstrip("".join(BULLETS)).strip()
        if prev_end == "paren" and re.match(r"^(?:PSAPs?\b|[a-z])", ln):
            prev_end = False  # "... and 2 (same as yesterday) | PSAPs affected ..." continues
        starts = bullet or bool(prev_end) or bool(HEADING_RE.match(ln) and HEADING_RE.match(ln).group(1) in
                                            (*STATES, *CODES)) \
            or bool(re.match(rf"^(?:{NUMWORD}|No|There|The following|All)\s+(?:primary\s+|secondary\s+)?PSAP",
                             ln, re.I))
        if starts or not pieces:
            pieces.append(ln)
        else:
            pieces[-1] += " " + ln
        last_word = re.search(r"([A-Za-z.]+)\.$", ln)
        balanced = pieces[-1].count("(") == pieces[-1].count(")")
        paren_end = "paren" if ln.endswith(")") and balanced else False
        prev_end = (ln.endswith(".") and not (last_word and last_word.group(1) in ABBREV)) or paren_end
    out = []
    for p in pieces:
        out.extend(split_sentences(p))
    return out


def heading(sentence: str) -> tuple[str | None, str]:
    m = HEADING_RE.match(sentence)
    if not m:
        return None, sentence
    g = m.group(1)
    if g in STATES or re.sub(r"^the\s+", "", g) in STATES:
        return state_code(g), m.group(2).strip()
    if g in CODES:
        return g, m.group(2).strip()
    return None, sentence


def classify(text: str) -> str | None:
    t = text.lower()
    if re.search(r"\bdown\b", t):
        return DOWN
    if re.search(r"re-?rout", t):
        if re.search(r"without (?:ali|automatic location|location)|with no location|no location", t):
            return RR_WITHOUT
        if re.search(r"with (?:ali|location|automatic location)", t):
            return RR_WITH
        return RR_NS
    if re.search(r"\boperational\b|\bup\b|receiving 911 calls", t):
        if re.search(r"\bani\b|automatic number", t):
            return OP_WITHOUT_ANI
        if re.search(r"without (?:ali|automatic location|location)|with no location|no location", t):
            return OP_WITHOUT
        if re.search(r"with (?:ali|location|automatic location)", t):
            return OP_WITH
        return None
    if "out of service" in t:
        return DOWN
    return None


def prev_value(paren: str, current: int | None) -> int | str:
    p = paren.lower()
    if re.search(r"same as|no change", p):
        return "" if current is None else current
    m = re.search(rf"\bfrom\s+(?:at least\s+)?({NUMWORD}|none)\b", p)
    if m:
        v = to_int(m.group(1))
        return "" if v is None else v
    return ""


def strip_prev(s: str) -> tuple[str, list[str]]:
    found = PREV_PAREN_RE.findall(s)
    return PREV_PAREN_RE.sub("", s), found


def split_names(s: str) -> list[str]:
    s = s.strip().strip(".").strip()
    s = re.sub(r"^and\s+", "", s)
    if not s:
        return []
    parts = [p.strip() for p in (s.split(";") if ";" in s else s.split(","))]
    tokens: list[str] = []
    for p in parts:
        p = re.sub(r"^and\s+", "", p).strip()
        if p.count(")") > p.count("("):
            p = p.rstrip(")").strip()
        tokens.extend(x.strip() for x in re.split(r"\s+and\s+", p) if x.strip())
    out: list[str] = []
    for bare in tokens:  # a bare state after a comma is the previous name's suffix ("Columbia County, Fl")
        if out and (bare in CODES or bare in STATES or re.fullmatch(r"[A-Z][a-z]", bare) and bare.upper() in CODES):
            out[-1] = out[-1] + ", " + bare
        else:
            out.append(bare)
    return out


def name_state(name: str) -> str | None:
    m = SUFFIX_RE.search(name)
    if not m:
        return None
    tok = m.group(1)
    if tok in STATES:
        return STATES[tok]
    if tok.upper() in CODES and (tok.isupper() or re.fullmatch(r"[A-Z][a-z]", tok)):
        return tok.upper()
    return None


def in_state(text: str) -> str | None:
    """The one state a phrase places itself in ("in Louisiana", "(all from Texas)"), ignoring other parentheses."""
    t = re.sub(r"\((?!all from)[^()]*\)", "", text)
    t = re.sub(r"\(all but[^()]*\)", "", t)
    codes = {state_code(m) for m in IN_STATE_RE.findall(t)}
    return codes.pop() if len(codes) == 1 else None


class Doc:
    def __init__(self):
        self.contrib: dict[tuple[str, str], list[tuple[int, str, list[str]]]] = {}
        self.totals: list[dict] = []
        self.unparsed: list[str] = []
        self.oos_none: list[str] = []  # geographies with a bare "no PSAPs out of service" statement

    def add(self, geo, status, count, basis, names):
        self.contrib.setdefault((geo, status), []).append((count, basis, names))

    def total(self, geo, scope, n, prev):
        self.totals.append({"geography": geo, "scope": scope, "printed_total": n, "previous_day_printed": prev})


def emit(doc: Doc, status: str, count: int | None, names: list[str], geo: str | None, prev: str | int = "",
         sublists: list[tuple[str, list[str]]] | None = None):
    """Rows for one status statement: one geography, or split by sublist headings or by the names' state suffixes."""
    groups: dict[str, list[str]] = {}
    if sublists:
        for g, ns in sublists:
            groups.setdefault(g, []).extend(ns)
    elif geo is None and names and all(name_state(n) for n in names):
        for n in names:
            groups.setdefault(name_state(n), []).append(n)
    else:
        groups[geo or DISASTER] = names
    if len(groups) == 1:
        (g, ns), = groups.items()
        if count is not None:
            doc.add(g, status, count, "printed", ns)
        else:
            doc.add(g, status, len(ns), "named", ns)
        return
    for g, ns in groups.items():
        doc.add(g, status, len(ns), "named", ns)
    if count is not None:
        doc.total(geo or DISASTER, status, count, prev)


def leading_count(s: str) -> tuple[int | None, str]:
    m = re.match(rf"^(?:There (?:are|is)\s+)?({NUMWORD})\s+(?:primary\s+|secondary\s+)?PSAPs?\b", s, re.I)
    if m:
        return to_int(m.group(1)), s[m.end():]
    return None, s


def process_sentence(doc: Doc, s: str, geo_ctx: str | None, state: dict):
    orig = s
    if SKIP_RE.search(s) and not re.match(r"^All PSAPs", s):
        return
    if not STATUS_KW.search(s):
        return  # context with no status ("This PSAP has been evacuated.", "Dillon County PSAP was flooded.")
    if re.match(r"^All PSAPs", s):
        if re.search(r"fully (?:functional|operational)", s):
            doc.add(in_state(s) or geo_ctx or DISASTER, AFFECTED_ANY, 0, "none statement", [])
        return
    if UNSURE_RE.search(s):
        doc.unparsed.append(orig)
        return
    body, prevs = strip_prev(s)
    # "none" statements
    if re.match(r"^(?:There (?:are|is)\s+)?No\s+PSAP", body, re.I) or re.search(r"no outages affecting PSAPs", body,
                                                                             re.I):
        g = in_state(body) or geo_ctx or DISASTER
        low = body.lower()
        if re.search(r"\bdown\b", low):
            doc.add(g, DOWN, 0, "none statement", [])
        elif re.search(r"re-?rout", low):
            doc.add(g, RR_ANY, 0, "none statement", [])
        elif re.search(r"affect|fully", low):
            doc.add(g, AFFECTED_ANY, 0, "none statement", [])
        elif "out of service" in low:
            doc.oos_none.append(g)
        else:
            doc.unparsed.append(orig)
        return
    # totals over statuses: "There are a total of N PSAPs affected in X and M PSAPs affected in Y"
    if re.search(r"\bPSAPs?\s+affected\b", s) and re.search(rf"\b{NUMWORD}\s+(?:\([^)]*\)\s*)?PSAPs?\s+affected",
                                                           s, re.I):
        body2 = re.sub(r"^There (?:are|is) a total of\s+", "", s.rstrip(":. "))
        clauses = re.split(rf"(?:,\s*and\s+|,\s*|\s+and\s+)(?={NUMWORD}\s+(?:\([^)]*\)\s*)?PSAPs?\b)", body2,
                           flags=re.I)
        for cl in clauses:
            m = re.match(rf"({NUMWORD})\s*(\([^)]*\))?\s*PSAPs?\s+affected(.*)$", cl.strip(), re.I)
            if not m:
                doc.unparsed.append(orig)
                return
            n = to_int(m.group(1))
            prev = prev_value(m.group(2)[1:-1], n) if m.group(2) else ""
            doc.total(in_state(m.group(3)) or geo_ctx or DISASTER, AFFECTED_ANY, n, prev)
        return
    # a count of PSAPs rerouted with nothing about location or names: "Six PSAPs in North Carolina have ... rerouted"
    if re.search(r"re-?rout", body, re.I) and not re.search(r"location|\bALI\b", body) and \
            re.match(rf"^(?:There (?:are|is)\s+)?{NUMWORD}\s+PSAPs?\s+(?:in|have|has)\b", body, re.I) and \
            "(" not in body and not re.search(r"\bdown\b", body):
        head = re.split(r"\b(?:have|has)\b", body)[0]
        clauses = re.findall(rf"({NUMWORD})\s+PSAPs?\s+in\s+(?:the\s+)?({_NAMES_ALT})", head, re.I)
        if clauses:
            for n, st in clauses:
                doc.total(state_code(st), RR_ANY, to_int(n), "")
            if len(clauses) == 1:  # the statements that follow are about that state
                state["set_block"] = state_code(clauses[0][1])
        else:
            n, _ = leading_count(body)
            doc.total(geo_ctx or DISASTER, RR_ANY, n, "")
        return
    prev = prevs[0] if prevs else ""
    # colon form: "<status>: names" / "<status>: N (names)" / "<status>:" (names in the sublists that follow)
    depth, colon = 0, -1
    for k, ch in enumerate(body):
        depth += ch == "("
        depth -= ch == ")"
        if ch == ":" and depth == 0:
            colon = k
            break
    if colon >= 0:
        head, tail = body[:colon].strip(), body[colon + 1:].strip()
        status = classify(head)
        if status is None:
            doc.unparsed.append(orig)
            return
        count, rest = leading_count(head)
        g = in_state(rest if count is not None else head) or geo_ctx
        m = re.fullmatch(rf"({NUMWORD}|None)\s*(?:\((.*)\))?\.?", tail, re.I | re.S)
        if m:
            n = to_int(m.group(1))
            inner = (m.group(2) or "").strip()
            mb = re.match(rf"^(?:both|all)\s+PSAPs\s+in\s+(?:the\s+)?({_NAMES_ALT})", inner, re.I)
            if mb:
                emit(doc, status, n, [], state_code(mb.group(1)))
            elif n == 0 and not inner:
                doc.add(g or DISASTER, status, 0, "none statement", [])
            else:
                emit(doc, status, n, split_names(inner), g, prev_value(prev, n) if prev else "")
            return
        if not tail:
            state["pending"] = {"status": status, "count": count, "geo": g, "prev": prev, "sub": [],
                                "orig": orig}
            return
        emit(doc, status, count, split_names(tail), g, prev_value(prev, count) if prev else "")
        return
    # count first: "9 PSAPs have been re-routed with ALI (names)", "One PSAP, Name in State, is down ..."
    count, rest = leading_count(body)
    if count is not None:
        names: list[str] = []
        m = re.match(r"^\s*\(([^()]*)\)", rest)
        ma = re.match(r"^\s*,\s*(.+?),\s*(?=(?:is|are|has|have|was|were)\b)", rest)
        if m:
            names, rest = split_names(m.group(1)), rest[m.end():]
        elif ma:
            subj = ma.group(1)
            g_sub = in_state(subj)
            subj = re.sub(rf"\s+in\s+(?:the\s+)?(?:{_NAMES_ALT})$", "", subj)
            names, rest = split_names(subj), rest[ma.end():]
            status = classify(rest)
            if status is None:
                doc.unparsed.append(orig)
                return
            emit(doc, status, count, names, g_sub or geo_ctx, prev_value(prev, count) if prev else "")
            return
        mt = re.search(r"\(([^()]*)\)\s*\.?$", rest)
        if not names and mt and " " in mt.group(1).strip():  # not an acronym such as "(ANI)"
            names, rest = split_names(mt.group(1)), rest[:mt.start()]
        status = classify(rest)
        if status is None:
            doc.unparsed.append(orig)
            return
        verb = re.split(r"\b(?:is|are|has|have|was|were)\b", rest)[0]
        emit(doc, status, count, names, in_state(verb) or geo_ctx, prev_value(prev, count) if prev else "")
        return
    # "The following PSAPs are operational without ALI." with the names in the next sentence
    if re.match(r"^The following PSAPs?\b", body):
        status = classify(body)
        if status is None:
            doc.unparsed.append(orig)
            return
        state["following"] = {"status": status, "geo": geo_ctx, "orig": orig}
        return
    # subject first: "Name, Name and Name have been rerouted to ... with location information."
    mv = re.search(r"\b(?:has|have|is|are|was|were)\b", body)
    if not mv:
        doc.unparsed.append(orig)
        return
    subj, pred = body[:mv.start()].strip(), body[mv.start():]
    status = classify(pred)
    if status is None or not subj:
        doc.unparsed.append(orig)
        return
    subj = re.sub(r"^Also,\s*", "", subj)
    subj = re.sub(r",\s*an?\s+[^,]*\bPSAP\s*,?$", "", subj)  # ", a secondary PSAP,"
    g = None
    ms = re.search(rf"\s+in\s+(?:the\s+)?({_NAMES_ALT})$", subj)
    if ms:
        g, subj = state_code(ms.group(1)), subj[:ms.start()]
    emit(doc, status, None, split_names(subj), g or geo_ctx)


def finalize_pending(doc: Doc, state: dict):
    p = state.pop("pending", None)
    if not p:
        return
    if not p["sub"]:
        doc.unparsed.append(p["orig"])
        return
    prev = prev_value(p["prev"], p["count"]) if p["prev"] else ""
    if len(p["sub"]) == 1 and p["geo"] is None:
        g, ns = p["sub"][0]
        emit(doc, p["status"], p["count"], ns, g)
    else:
        emit(doc, p["status"], p["count"], [], p["geo"], prev, sublists=p["sub"])


def parse_psap(lines: list[str]) -> Doc:
    doc = Doc()
    state: dict = {}
    block: str | None = None
    for s in psap_sentences(lines):
        h, content = heading(s)
        if state.get("following") and h is None and not STATUS_KW.search(s):
            f = state.pop("following")
            emit(doc, f["status"], None, split_names(s), f["geo"])
            continue
        if state.get("following"):
            doc.unparsed.append(state.pop("following")["orig"])
        if h is not None:
            if state.get("pending") is not None and content and not STATUS_KW.search(content):
                state["pending"]["sub"].append((h, split_names(content)))
                continue
            finalize_pending(doc, state)
            block = h
            if content:
                process_sentence(doc, content, h, state)
            continue
        finalize_pending(doc, state)
        process_sentence(doc, s, block, state)
        block = state.pop("set_block", block)
    finalize_pending(doc, state)
    if state.get("following"):
        doc.unparsed.append(state.pop("following")["orig"])
    for g in doc.oos_none:  # "No PSAPs reported being out of service": affected (any) when the only statement
        others = [k for k in doc.contrib if k[0] == g]
        doc.add(g, AFFECTED_ANY if not others else DOWN, 0, "none statement", [])
    return doc


def psap_rows(doc: Doc) -> list[dict]:
    rows = []
    for (geo, status), cs in doc.contrib.items():
        names = [n for c in cs for n in c[2]]
        bases = {c[1] for c in cs}
        if len(cs) == 1:
            count, basis = cs[0][0], cs[0][1]
        else:
            count = sum(c[0] for c in cs)
            basis = bases.pop() if len(bases) == 1 else "named" if "printed" not in bases else "printed"
            if len(bases) > 1:
                print(f"  note: mixed count basis merged for {geo} / {status}: {cs}")
        rows.append({"geography": geo, "status": status, "psaps": count, "count_basis": basis,
                     "psaps_named": "; ".join(names)})
    return rows


# ----------------------------------------------------------------------------------------------- main

def write(path: Path, cols: list[str], rows: list[dict]):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


def main():
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else config.MODULES / "wireline_psap" / "second_extraction"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(config.MANIFEST, encoding="utf-8", newline="") as f:
        reports = [r for r in csv.DictReader(f) if r["status"] == "ok"]
    cable, psap, totals, unparsed = [], [], [], []
    for r in reports:
        base = {"doc_id": r["doc_id"], "storm": r["storm_name"], "report_date": r["report_date"]}
        lines = pdf_lines(config.RAW / "dirs" / f"{r['doc_id']}.pdf")
        c_rows, c_un = parse_cable(clean_section(section(lines, CABLE_HDR)))
        cable += [{**base, **x} for x in c_rows]
        unparsed += [{"doc_id": r["doc_id"], "section": CABLE_HDR, "sentence": s, "_d": r["report_date"]}
                     for s in c_un]
        doc = parse_psap(clean_section(section(lines, PSAP_HDR)))
        psap += [{**base, **x} for x in psap_rows(doc)]
        totals += [{**base, **x} for x in doc.totals]
        unparsed += [{"doc_id": r["doc_id"], "section": PSAP_HDR, "sentence": s, "_d": r["report_date"]}
                     for s in doc.unparsed]

    cable.sort(key=lambda x: (x["report_date"], x["doc_id"], x["geography"], x["form"], x["printed"]))
    psap.sort(key=lambda x: (x["report_date"], x["doc_id"], x["geography"], x["status"]))
    totals.sort(key=lambda x: (x["report_date"], x["doc_id"], x["geography"], x["scope"]))
    unparsed.sort(key=lambda x: (x["_d"], x["doc_id"], x["section"]))  # stable: sentence order kept within a doc
    base_cols = ["doc_id", "storm", "report_date"]
    write(out_dir / "cable_wireline.csv", base_cols + ["geography", "states_named", "subscribers_out", "printed",
                                                       "at_least", "form", "previous_day_printed"], cable)
    write(out_dir / "psap_status.csv", base_cols + ["geography", "status", "psaps", "count_basis", "psaps_named"],
          psap)
    write(out_dir / "psap_printed_totals.csv", base_cols + ["geography", "scope", "printed_total",
                                                            "previous_day_printed"], totals)
    write(out_dir / "unparsed.csv", ["doc_id", "section", "sentence"], unparsed)
    print(f"cable_wireline.csv: {len(cable)} rows ({len({x['doc_id'] for x in cable})} reports)")
    print(f"psap_status.csv: {len(psap)} rows ({len({x['doc_id'] for x in psap})} reports)")
    print(f"psap_printed_totals.csv: {len(totals)} rows ({len({x['doc_id'] for x in totals})} reports)")
    print(f"unparsed.csv: {len(unparsed)} sentences")
    print(f"written to {out_dir}")


if __name__ == "__main__":
    main()
