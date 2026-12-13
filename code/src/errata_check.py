"""Page-visible changes since the last released page (round-2 review, 2026-11-28).

A changed results.json value (docs/changes_<version>_results.csv) is page-visible when its value before, as the page
prints it, is in a sentence or table row of the previous release's page, and its value after is in the matching
sentence or row of the new page: the same words once every number is masked. step 14 lists every such change in
ERRATA.md (those not already in a hand-written row, in a generated section), and tests/test_review_fixes_4_0_0.py
fails if any page-visible change is missing from ERRATA.md.

The previous page is the site's deployed branch (main); the new page is the one step 11 writes.
"""
import difflib
import re
import subprocess
from pathlib import Path

import pandas as pd

NUM = re.compile(r"(?<![\w.,])\d{1,3}(?:,\d{3})*(?:\.\d+)?(?![\w]|\.\d|,\d{3})")
SIMILAR = 0.9  # the masked sentences must match this closely (difflib ratio)


# The site commit whose page was 3.2.1's (the site's main until 4.0.0 was deployed, 2026-12-01). ERRATA lists what
# changed on the page from 3.2.1 to 4.0.0, so it always compares against this page, not against whatever main holds.
PAGE_3_2_1 = "14cbcce62b85dcf773f8ce3db20d46a0a9887f63"
# The site commit deployed as 4.0.1 (2026-12-02), whose page ERRATA's 4.0.0 section was generated from. The section
# lists the 4.0.0 corrections as printed then, so later wording (5.0.0's "printed by state only" in the peaks table)
# must not drop a row from it: the new page is pinned too (5.0.0).
PAGE_4_0_1 = "e25db8a271e2eae2a4da6d3097155940dca3d0df"


def previous_page(site: Path, ref: str = PAGE_3_2_1) -> str:
    out = subprocess.run(["git", "-C", str(site), "show", f"{ref}:content/analysis/when-the-network-goes-dark.md"],
                         capture_output=True, check=True)
    return out.stdout.decode("utf-8")


def sentences(text: str) -> list:
    """Sentences and table rows that print a number (front matter, HTML and chart captions left out)."""
    text = text.split("\n---\n", 1)[-1] if text.startswith("---") else text
    out = []
    for ln in text.splitlines():
        if ln.lstrip().startswith(("<", "title:", "caption:")):
            continue
        out += [s for s in re.split(r"(?<=[.;:])\s+(?=[A-Z(])", ln) if NUM.search(s)]
    return out


def _mask(s: str) -> str:
    return NUM.sub("#", s)


def page_visible_changes(old_page: str, new_page: str, changes: pd.DataFrame) -> pd.DataFrame:
    """(before, after, passage) for each distinct printed change, the passage being the new page's sentence."""
    s_old, s_new = sentences(old_page), sentences(new_page)
    tok_old = [set(NUM.findall(s)) for s in s_old]
    tok_new = [set(NUM.findall(s)) for s in s_new]
    found = {}
    for r in changes.itertuples():
        try:
            b, a = float(r.before), float(r.after)
        except ValueError:
            continue
        if b == a:
            continue
        for d in (0, 1, 2):
            for scale in ((1, 100) if max(abs(a), abs(b)) <= 1 else (1,)):
                fb, fa = f"{scale * b:,.{d}f}", f"{scale * a:,.{d}f}"
                if fb == fa or (fb, fa) in found:
                    continue
                for i, so in enumerate(s_old):
                    if fb not in tok_old[i]:
                        continue
                    hit = next((sn for j, sn in enumerate(s_new) if fa in tok_new[j]
                                and difflib.SequenceMatcher(None, _mask(so), _mask(sn)).ratio() > SIMILAR), None)
                    if hit:
                        found[(fb, fa)] = hit
                        break
    rows = [(b, a, p) for (b, a), p in found.items()]
    return pd.DataFrame(rows, columns=["before", "after", "passage"]).sort_values(["passage", "after"],
                                                                                  ignore_index=True)


def listed(errata_text: str, after: str) -> bool:
    """Whether ERRATA.md prints the value after at the page's rounding."""
    d = len(after.split(".")[1]) if "." in after else 0
    v = float(after.replace(",", ""))
    return any(abs(round(float(x.replace(",", "")), d) - v) < 1e-9 for x in NUM.findall(errata_text))
