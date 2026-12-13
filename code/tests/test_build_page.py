"""Step 11: page build helpers."""
import importlib
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
step11 = importlib.import_module("11_build_page")
from config import DOCS, OUTPUT, RAW  # noqa: E402  (same layout in the private project and the public repository)
RESULTS = OUTPUT / "results.json"
needs_results = pytest.mark.skipif(not RESULTS.exists() or "chapter_9" not in RESULTS.read_text(encoding="utf-8"),
                                   reason="needs results.json from a build (not committed): run python run_all.py first")


def chapters_text(r: dict) -> str:
    """Chapters 1 to 9 as written (the page places them since the 2026-11-25 restructure)."""
    return "\n".join("\n".join(v) for v in step11.chapter_blocks(r).values())


def v2_text(r: dict) -> str:
    return "\n".join("\n".join(v) for v in step11.v2_blocks(r).values())


def test_figure_verification_catches_a_changed_value(tmp_path):
    rows = {"x.csv": [{"storm": "Helene", "peak_pct_out": 12.1}]}
    step11.write_figure_csvs(rows, tmp_path)
    assert step11.verify_figure_csvs(rows, tmp_path) == {"x.csv": True}
    pd.DataFrame([{"storm": "Helene", "peak_pct_out": 12.4}]).to_csv(tmp_path / "x.csv", index=False)
    assert step11.verify_figure_csvs(rows, tmp_path) == {"x.csv": False}


def test_deviations_are_read_from_the_log():
    log = ("| Date | Decision | Why |\n|---|---|---|\n| 2026-11-22 | DEVIATION (x): did y | because z |\n"
           "| 2026-11-22 | ordinary decision | w |\n")
    assert step11.deviations(log) == [("2026-11-22", "DEVIATION (x): did y", "because z")]


def test_seen_before_registration_is_taken_from_the_plan():
    plan = "# Plan\n\n## Seen before registration\nline one\n- item\n\n## Questions\n1. q"
    assert step11.seen_before_registration(plan) == "line one\n- item"


@needs_results
def test_page_wording_and_required_items():
    r = json.loads(RESULTS.read_text(encoding="utf-8"))
    body = chapters_text(r)
    low = body.lower()
    for bad in ("because of vulnerab", "neglect", "prioritiz", "caused by", "coincided with faster",
                "battery", "generator depletion"):
        assert bad not in low, bad
    assert "can't yet show whether the fcc's 2024–2026 rule changes" in low  # the page's wording since 2026-11-25
    assert "6 to 11 of 20" in body and "Nicole: no report after its peak, so no recovery could be observed." in body  # Nicole left out (2026-11-23)


@needs_results
def test_every_figure_marker_has_a_figure():
    r = json.loads(RESULTS.read_text(encoding="utf-8"))
    body = chapters_text(r) + step11.methods_section(
        r, (DOCS / "decisions.md").read_text(encoding="utf-8"),
        (DOCS / "analysis_plan.md").read_text(encoding="utf-8"),
        pd.read_csv(OUTPUT / "validation_dirs.csv"),
        pd.read_csv(OUTPUT / "excluded_reports.csv", keep_default_na=False)) + step11.wireline_section()  # 5.0.0: Explore
    ids = {f["id"] for f in step11.figures_front_matter({k: True for k in step11.figure_rows(r)}, r)}
    import re
    assert set(re.findall(r"\[figure:([a-z0-9-]+)\]", body)) == ids


def test_front_matter_reads_back_as_yaml_structure():
    text = step11._yaml({"draft": True, "title": "When the Network Goes Dark",
                         "figures": [{"id": "fig-1", "verified": True, "title": "A title – dash"}]})
    lines = text.splitlines()
    assert lines[0] == "draft: true" and '  - id: "fig-1"' in lines and "    verified: true" in lines



def test_days_print_at_their_stated_precision():
    assert step11.fdays(7.000000000000001) == "7"
    assert step11.fdays(3.0000000000000004) == "3"
    assert step11.fdays(1.9583333333333335) == "2"
    assert step11.fdays(2.5) == "2.5"
    assert step11.fdays(None) == "–"



def test_neutral_wording_keeps_the_change_and_drops_who_chose():
    s = step11.neutral("Second independent check, finding 8; chosen by Tim from options proposed by Claude Code, "
                       "2026-11-23 (the footnote wording is Tim's)")
    assert s == "Second independent check, finding 8"
    assert step11.neutral("Tim's instruction, 2026-11-23") == ""
    w = step11.neutral("Serious (Tim): a, b. Assigned by Claude Code, not named by Tim: 'x' = serious")
    assert "Tim" not in w and "Claude" not in w and "Serious: a, b" in w and "'x' = serious" in w



def test_neutral_keeps_the_reason_inside_an_attributing_parenthesis():
    s = step11.neutral("Chosen by Tim from options proposed by Claude Code, 2026-11-22 (naming Helene Oct 1 is Tim's "
                       "addition; independent check, finding 15)")
    assert s == "Independent check, finding 15"
    assert step11.neutral("New exhibits (chosen by Tim from options proposed by Claude Code, 2026-11-22): a") == "New exhibits: a"



@needs_results
def test_opening_numbers_come_from_results():
    r = json.loads(RESULTS.read_text(encoding="utf-8"))
    n = step11.opening_numbers(r)
    h4 = r["chapter_4"]["headlines"]["n_storms_reaching_90pct_restored"]
    assert n["n_reports"] == r["chapter_1"]["headlines"]["n_reports_used"]["value"]
    assert (n["n90_low"], n["n90_high"], n["n_storms_recovery"]) == (h4["min"], h4["max"], h4["n"])
    text = "\n".join(step11.opening_section(r))
    assert "[" not in text and "{: .page-lede}" in text



def test_lookup_data_from_the_panel_leaves_flagged_reports_off_the_timeline():
    r = {"chapter_3": {"storms": [{"storm_key": "K", "storm": "Laura", "rule_period": "P0",
                                   "landfall_utc": "2020-08-26 14:00:00+00:00"}]},
         "chapter_1": {"time_flagged_reports": [{"storm": "Laura", "report_date": "2020-08-25", "doc_id": "D0"}]}}
    p = pd.DataFrame({"storm_key": "K", "doc_id": ["D0", "D1", "D1"], "fips": ["22001", "22001", "22003"],
                      "county": ["ACADIA", "ACADIA", "ALLEN"], "state": "Louisiana",
                      "as_of_utc": ["2020-08-25 16:00:00+00:00", "2020-08-27 14:00:00+00:00", "2020-08-27 14:00:00+00:00"],
                      "report_date": ["2020-08-25", "2020-08-27", "2020-08-27"], "sites_served": [10, 10, 20],
                      "sites_out": [5, 2, 0], "time_flag": ["pre_onset_likely_marco", "", ""]})
    d = step11.lookup_data(r, p)
    acadia = next(c for c in d["counties"] if c["fips"] == "22001")
    assert acadia["series"]["K"] == [[1.0, 20.0, 2, 10, "2020-08-27"]]        # the flagged report is not on the line
    assert d["storms"][0]["report_days"] == [1.0] and "left off Laura's line" in d["note"]



def test_map_topology_round_trip_matches_the_simplified_shapes():
    import shapely  # noqa: F401  (shapely 2 is required)
    from shapely.geometry import Polygon
    ring = [(-90.0, 30.0), (-89.5, 30.0), (-89.5, 30.4), (-90.0, 30.4), (-90.0, 30.0)]
    x0, y0, kx, ky = -91.0, 29.0, 0.001, 0.001
    arc = step11._encode_ring(ring, x0, y0, kx, ky)
    back = step11.decode_arc(arc, {"scale": [kx, ky], "translate": [x0, y0]})
    assert max(abs(a - c) + abs(b - d) for (a, b), (c, d) in zip(ring, back)) < 2 * kx
    assert Polygon(back).equals_exact(Polygon(ring), tolerance=kx)


def test_map_data_leaves_flagged_reports_off_the_slider_and_keeps_causes_blank_when_not_printed():
    r = {"chapter_3": {"storms": [{"storm_key": "K", "storm": "Laura", "rule_period": "P0",
                                   "landfall_utc": "2020-08-26 14:00:00+00:00"}]},
         "chapter_1": {"time_flagged_reports": [{"storm": "Laura", "report_date": "2020-08-25", "doc_id": "D0"}]}}
    p = pd.DataFrame({"storm_key": "K", "doc_id": ["D0", "D1"], "fips": ["22001", "22001"],
                      "as_of_utc": ["2020-08-25 16:00:00+00:00", "2020-08-27 14:00:00+00:00"],
                      "report_date": ["2020-08-25", "2020-08-27"], "sites_served": [10, 10], "sites_out": [5, 4],
                      "out_damage": [None, None], "out_transport": [None, None], "out_power": [None, None],
                      "time_flag": ["pre_onset_likely_marco", ""]})
    d = step11.map_data(r, p)
    reps = d["storms"][0]["reports"]
    assert [x["doc_id"] for x in reps] == ["D1"] and reps[0]["counties"]["22001"] == [40.0, 4, 10, None]



def test_map_topology_rings_wind_clockwise_for_d3():
    import json
    import shapely  # noqa: F401  (shapely 2 is required)
    from shapely.geometry import LinearRing
    topo = json.loads(step11.MAP_TOPO.read_text(encoding="utf-8")) if step11.MAP_TOPO.exists() else step11.map_topology()
    tr = topo["transform"]
    first_rings = [g["arcs"][0][0][0] for g in topo["objects"]["counties"]["geometries"][:50]]
    assert all(not LinearRing(step11.decode_arc(topo["arcs"][i], tr)).is_ccw for i in first_rings)


@needs_results
def test_v2_sections_wording_and_generated_numbers():
    r = json.loads(RESULTS.read_text(encoding="utf-8"))
    if "v2_5_network_redundancy" not in r:
        return
    text = v2_text(r) + "\n".join(step11.opening_section(r))
    low = text.lower()
    for bad in ("because of vulnerab", "neglect", "prioritiz", "caused by", "leads to", "drives", "predicted fail",
                "about to fail", "never restored", "abandon", "claude"):
        assert bad not in low, bad
    a = r["v2_1_public_record_misses"]["headlines"]
    assert f"{a['n_storms']} storms" in text and f"{a['sites_out_at_last_reports_headline']['value']:,.0f}" in text
    assert text.count("*Exploratory.*") == 4  # the opening marks its exploratory findings (2026-11-25)



def test_plan_commit_on_the_page_is_in_the_history():
    import subprocess
    out = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%h %ad %s", "--date=short", "--", "docs/analysis_plan.md"],
                         capture_output=True, text=True).stdout
    if not out:  # the public repository has no private history; it checks the plan file's SHA-256 instead
        import pytest
        pytest.skip("the plan's commit is in the private repository's history")
    line = next((ln for ln in out.splitlines() if ln.startswith(step11.PLAN_COMMIT["hash"])), "")
    assert line and "2026-11-22" in line and "before any recovery outcome" in line


def test_fcc_caveat_is_quoted_verbatim_from_the_reports():
    raw = RAW / "dirs"
    if not raw.exists():
        return
    hits = [p for p in raw.glob("*.txt") if step11.FCC_CAVEAT in p.read_text(encoding="utf-8", errors="replace")]
    assert len(hits) >= 1


@needs_results
def test_no_priority_or_preregistration_wording_on_the_page():
    r = json.loads(RESULTS.read_text(encoding="utf-8"))
    text = chapters_text(r).lower() + v2_text(r).lower()
    for bad in ("pre-registered", "preregistered", "pre-registration", "for the first time", "the first to",
                "first-ever", "first study of", "first analysis"):
        assert bad not in text, bad



@needs_results
def test_pointer_readme_names_the_repository_and_both_dois(tmp_path, monkeypatch):
    monkeypatch.setattr(step11, "OUTPUT", step11.OUTPUT)
    dest = step11.write_pointer(tmp_path / "hurricane_resilience")
    text = dest.read_text(encoding="utf-8")
    assert [p.name for p in dest.parent.iterdir()] == ["README.md"]
    for want in (step11.DATA_REPO, step11.CONCEPT_DOI, step11.VERSION_DOI or step11.CONCEPT_DOI):
        assert want in text


def citation_cff() -> Path | None:
    """CITATION.cff, written by step 14 into the data repository: the repository root in the public layout
    (code/tests -> the repository), or the sibling data repository next to the private project."""
    for p in (ROOT.parent / "CITATION.cff", ROOT.parents[1] / "when-the-network-goes-dark-data" / "CITATION.cff"):
        if p.is_file():
            return p
    return None


def test_dois_are_the_checked_concept_and_version_records():
    """The page's DOIs are the ones CITATION.cff records (since 3.2.1: read from it, not pinned here)."""
    cff = citation_cff()
    if cff is None:
        pytest.skip("CITATION.cff not found (the data repository is not next to this project)")
    ids = re.findall(r'-\s*type:\s*doi\s*\n\s*value:\s*"([^"]+)"\s*\n\s*description:\s*"([^"]+)"',
                     cff.read_text(encoding="utf-8"))
    by_desc = {d: v for v, d in ids}
    assert step11.CONCEPT_DOI == next(v for v, d in ids if d.startswith("Concept DOI"))
    # round 2 (2026-11-28): a version's DOI is minted at its release, so the version being released has none here
    # and is cited by the concept DOI with its version number
    assert step11.VERSION_DOI == by_desc.get(f"Version {step11.DATA_VERSION}")
    c = step11.dataset_citations()
    assert c["general"].endswith(step11.CONCEPT_DOI)
    assert c["version"].endswith(step11.VERSION_DOI or step11.CONCEPT_DOI)
    assert f"Version {step11.DATA_VERSION}" in c["version"]
    assert step11.VERSION_DOIS["2.1.0"] == "10.5281/zenodo.24480432"
    assert step11.VERSION_DOIS["2.0.0"] == "10.5281/zenodo.24477811"


def test_plan_sha256_on_the_page_is_the_published_plan_file():
    """The Methods paragraph's SHA-256 (since 3.2.1) is the hash of the plan file as committed, in the data
    repository (the repository root in the public layout, or the sibling data repository)."""
    import hashlib
    name = f"analysis_plan_as_committed_{step11.PLAN_COMMIT['hash']}.md"
    for docs in (ROOT.parent / "docs", ROOT.parents[1] / "when-the-network-goes-dark-data" / "docs"):
        if (docs / name).is_file():
            assert hashlib.sha256((docs / name).read_bytes()).hexdigest() == step11.PLAN_SHA256
            return
    pytest.skip("the published plan file is not next to this project")
