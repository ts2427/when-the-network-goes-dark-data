"""The story page's text and values (4.0.1, src/story.py): every number traces to a stored value.

Each value step 11 records is recomputed here from its source (results.json, a data/derived/ table or a docs/ table);
the quotations in the "Likely mechanism" lines are the verified why-layer's own words (src/why_layer.py, checked
against data/raw/why_citations_2026-11-28.csv); and the plan's questions are copied verbatim.
"""
import importlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from config import DOCS, OUTPUT  # noqa: E402

RESULTS = OUTPUT / "results.json"
needs_results = pytest.mark.skipif(not RESULTS.exists(), reason="needs results.json from a build")
story = importlib.import_module("story")


@pytest.fixture(scope="module")
def built():
    r = json.loads(RESULTS.read_text(encoding="utf-8"))
    return r, story.build(r, "x", "2026-11-28", "2026-12-01")


def _num(display: str) -> float:
    return float(re.sub(r"[^\d.\-]", "", display))


@needs_results
def test_every_value_recomputes_from_its_source(built):
    r, s = built
    for key, v in s["values"].items():
        op, src = v["op"], v["source"]
        if op == "value":
            assert src.startswith("results.json:"), key
            got = story.get(r, src[len("results.json:"):])
            assert got == v["value"], key
            assert abs(_num(v["display"]) - float(got)) <= 0.5 * 10 ** -len(v["display"].split(".")[1].rstrip("%")) \
                if "." in v["display"] else round(float(got)) == _num(v["display"]), key
        elif op == "sum":
            total = sum(story.get(r, p[len("results.json:"):]) for p in src)
            assert abs(total - v["value"]) < 1e-9, key
        elif op == "year":
            assert str(v["value"]) == story.get(r, src[len("results.json:"):])[:4], key
        elif op == "csv":
            rel, panel, col = src.split(":", 2)
            assert float(story.table_value(rel, panel[len("panel="):], col=col)) == v["value"], key
        else:
            assert op in {"min", "max", "count", "floor", "round_tenths", "bound_above", "min_year", "constant"}, (key, op)


@needs_results
def test_the_summary_claims_hold(built):
    r, s = built
    lr = r["v2_1_public_record_misses"]["headlines"]
    assert "in every storm" in s["summary"]
    assert lr["n_storms_with_sites_out_at_last_report"] == lr["n_storms"]  # "in every storm ... before every site"
    wz = r["chapter_7"]["by_wind_zone"]
    order = [wz[k]["value"] for k in ("inside 64 kt", "50-64 kt", "34-50 kt", "outside 34 kt")]
    assert order == sorted(order, reverse=True)  # "heaviest where the strongest winds hit"
    assert "usually" not in s["caveat"]


@needs_results
def test_mechanism_quotations_are_the_verified_words(built):
    _, s = built
    why = (ROOT / "src" / "why_layer.py").read_text(encoding="utf-8")
    why = re.sub(r'"\s*\n\s*"', "", why).replace('\\"', '"')
    for f in s["findings"]:
        for q in re.findall(r'"([^"]+)"', f["mechanism"]):
            assert q in why, (f["n"], q)


def test_plan_questions_are_verbatim():
    plan = (DOCS / "analysis_plan.md").read_text(encoding="utf-8")
    qs = story.plan_questions()
    assert len(qs) == 5
    for q in qs:
        assert q in plan


@needs_results
def test_the_site_has_this_story():
    site_story = ROOT.parent / "content" / "data" / "hurricane-story.json"
    if not site_story.exists():
        pytest.skip("needs the site beside this project")
    s = json.loads(site_story.read_text(encoding="utf-8"))
    r = json.loads(RESULTS.read_text(encoding="utf-8"))
    step11 = importlib.import_module("11_build_page")
    fresh = story.build(r, step11.DATA_VERSION, step11.RELEASE_DATE_4_0_0, step11.UPDATED)
    assert json.loads(json.dumps(fresh, ensure_ascii=False)) == s, "rerun step 11"


def test_rubric_thresholds_are_written_in():
    text = " ".join(m for _, _, m in story.RUBRIC)
    assert "90%" in text and "two thirds" in text
    assert story.rate(17, 17, 4, 4) == "High" and story.rate(15, 16, 4, 5) == "Moderate"
    assert story.rate(5, 16, 1, 5) == "Low"
