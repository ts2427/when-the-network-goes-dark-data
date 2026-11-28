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
    s = (ROOT / "data" / "derived" / "sensitivity_helene_milton_overlap.csv")
    if not s.exists():
        pytest.skip("needs data/derived from step 20")
    name = next(r["panel"] for r in csv.DictReader(open(s, encoding="utf-8")) if r["panel"] != "published")
    assert re.fullmatch(r"without the \d+ Helene-Milton overlap counties \(of Milton's \d+\)", name)


def test_version_and_links_once_the_doi_is_reserved():
    """M1: the page's data version is the CITATION.cff version, and no data-repository link targets a branch."""
    step11 = importlib.import_module("11_build_page")
    version = re.search(r'^VERSION = "([^"]+)"', (ROOT / "src" / "14_data_repo.py").read_text(encoding="utf-8"), re.M)[1]
    page = (ROOT.parent / "content" / "analysis" / "when-the-network-goes-dark.md")
    if page.exists():
        links = re.findall(r"when-the-network-goes-dark-data/(?:blob|tree)/([^/)\s]+)", page.read_text(encoding="utf-8"))
        assert all(re.fullmatch(r"v\d+\.\d+\.\d+", x) for x in links), sorted(set(links))
    if not step11.RESERVED_DOI_4_0_0:
        pytest.skip("M1 waits for the reserved 4.0.0 DOI (Tim)")
    assert step11.DATA_VERSION == version
