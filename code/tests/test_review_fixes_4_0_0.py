"""The pre-release review's fixes (2026-11-28): the checks that keep them from coming undone."""
import csv
import importlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from config import MANIFEST, OUTPUT  # noqa: E402

RESULTS = OUTPUT / "results.json"
needs_results = pytest.mark.skipif(not RESULTS.exists(), reason="needs results.json from a build")


def olukola() -> dict:
    with open(MANIFEST.parent / "external_olukola_2026.csv", encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


@needs_results
def test_olukola_o3_report_count_is_ours():
    """M5: O3 states our Helene report count; it must be the count chapter 5's external check uses."""
    r = json.loads(RESULTS.read_text(encoding="utf-8"))
    m = re.search(r"against our (\d+) reports", olukola()["O3"]["explanation"])
    assert m, "O3 no longer states our report count"
    assert int(m.group(1)) == r["chapter_5"]["external_check"]["n_reports_ours"]


@needs_results
def test_median_time_to_half_has_a_finite_worst_case_interval():
    """M11: with the censored storm above every observed time in every draw, the interval has an upper end."""
    h = json.loads(RESULTS.read_text(encoding="utf-8"))["chapter_4"]["headlines"]["median_time_to_50pct_restored"]
    assert h["ci_high"] is not None and h["ci_low"] <= h["value"] <= h["ci_high"]
    assert "every draw" in h["method"]


def test_worst_case_median_puts_censored_storms_last():
    a = importlib.import_module("10_analysis")
    assert a.median_censored_high([1, 2, 3], [False, False, True]) == 2.0
    assert a.median_censored_high([1, 2, 3], [False, True, True]) == float("inf")


def test_page_guard_catches_the_terms_and_spares_ordinary_words():
    step11 = importlib.import_module("11_build_page")
    for bad in ("written with an AI tool", "an assistant", "the employer", "a cable operator", "she works for",
                "a large language model", "LLM", "Claude"):
        with pytest.raises(SystemExit):
            step11.guard_page(bad)
    for ok in ("said, rain and air", "maintain", "detail", "aid workers", "Haiti", "Assistance (FEMA Individual "
               "Assistance)", "employment", "works", "operators of cable systems"):
        step11.guard_page(ok)  # none raises


def test_overlap_display_counts_the_counties_in_both_storms():
    # data/derived is beside src/ here and at the data repository's root (beside code/): the why-layer finds both
    s = importlib.import_module("why_layer")._derived("sensitivity_helene_milton_overlap.csv")
    assert s.exists(), s
    name = next(r["panel"] for r in csv.DictReader(open(s, encoding="utf-8")) if r["panel"] != "published")
    assert re.fullmatch(r"without the \d+ Helene-Milton overlap counties \(of Milton's \d+\)", name)


def test_one_version_switch():
    """Round 2 (C4): the page's data version, the CITATION.cff and .zenodo.json versions and the site's DATA_REF are the
    same release, and no data-repository link (on the page, in the site's report.py or in the archived docs) targets a
    branch."""
    step11 = importlib.import_module("11_build_page")
    version = re.search(r'^VERSION = "([^"]+)"', (ROOT / "src" / "14_data_repo.py").read_text(encoding="utf-8"), re.M)[1]
    assert step11.DATA_VERSION == version
    texts = {}
    data = ROOT.parents[1] / "when-the-network-goes-dark-data"
    if (data / "CITATION.cff").exists():
        assert re.search(r"^version: (\S+)$", (data / "CITATION.cff").read_text(encoding="utf-8"), re.M)[1] == version
        assert json.loads((data / ".zenodo.json").read_text(encoding="utf-8"))["version"] == version
        texts.update({p.name: p.read_text(encoding="utf-8") for p in [*data.glob("*.md"), *(data / "docs").glob("*.md")]})
    report_py = ROOT.parent / "report.py"  # the site's report pages (4.0.1; tabs.py before)
    if report_py.exists():
        t = report_py.read_text(encoding="utf-8")
        assert re.search(r'^DATA_REF = "([^"]+)"', t, re.M)[1] == f"v{version}"
        assert re.search(r"^DATA_VERSION_TAGGED = (\w+)", t, re.M)[1] == "True"
    page = ROOT.parent / "content" / "analysis" / "when-the-network-goes-dark.md"
    if page.exists():
        texts["page"] = page.read_text(encoding="utf-8")
    bad = {}
    for name, t in texts.items():
        for ref in re.findall(r"when-the-network-goes-dark-data/(?:blob|tree)/([^/)\s`\"']+)", t):
            if not re.fullmatch(r"v\d+\.\d+\.\d+", ref):
                bad.setdefault(name, set()).add(ref)
    assert not bad, bad


def test_every_page_visible_change_is_in_errata():
    """Round 2 (B1): every value printed on the page that changed since 3.2.1 (code/src/errata_check.py) is in
    ERRATA.md, in a hand-written row or the generated section."""
    ec = importlib.import_module("errata_check")
    site, data = ROOT.parent, ROOT.parents[1] / "when-the-network-goes-dark-data"
    page = site / "content" / "analysis" / "when-the-network-goes-dark.md"
    if not (page.exists() and (data / "ERRATA.md").exists() and (site / ".git").exists()):
        pytest.skip("needs the site (with its deployed branch) and the data repository beside this project")
    changes = __import__("pandas").read_csv(ROOT / "docs" / "changes_4_0_0_results.csv", dtype=str,
                                            keep_default_na=False)
    # the 4.0.0 changes as printed on the released 4.0.1 page (pinned in 5.0.0, as step 14 does)
    v = ec.page_visible_changes(ec.previous_page(site), ec.previous_page(site, ec.PAGE_4_0_1), changes)
    errata = (data / "ERRATA.md").read_text(encoding="utf-8")
    missing = [(r.before, r.after, r.passage[:80]) for r in v.itertuples() if not ec.listed(errata, r.after)]
    assert len(v) > 100 and not missing, missing[:10]
