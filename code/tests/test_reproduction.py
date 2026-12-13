"""The code reproduces the published files: run python run_all.py first (each check skips until then).

CSVs must match byte for byte. results.json: numbers within a relative 1e-8 (or 1e-12 absolute, for values that are
zero up to floating-point noise), everything else exactly (platforms' math libraries differ in the last bits). The
analysis-ready panel: value by value at the same tolerance."""
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
BUILD = Path(os.environ.get("WTNGD_BUILD", str(REPO / "build")))  # the same folder run_all.py and config.py use
PUBLISHED = REPO / "data" / "analysis"
sys.path.insert(0, str(REPO / "code" / "src"))
from compare import ATOL, RTOL, differences  # noqa: E402

NOT_BUILT = "needs build/ (not committed): run python run_all.py first"
built = pytest.mark.skipif(not (BUILD / "output" / "results.json").exists(), reason=NOT_BUILT)


@built
def test_build_is_from_a_complete_run_of_this_code():
    """4.0.0: a stale or partial build/ can neither pass nor fail the comparisons below unnoticed."""
    stamp_file = BUILD / "run_stamp.json"
    assert stamp_file.exists(), "build/ has no run_stamp.json: rerun python run_all.py"
    stamp = json.loads(stamp_file.read_text(encoding="utf-8"))
    spec = importlib.util.spec_from_file_location("run_all", REPO / "run_all.py")
    run_all = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_all)
    assert stamp["complete"], "run_all.py did not finish: rerun it"
    assert stamp["code_sha256"] == run_all.code_digest(), "code/src or code/manifest changed since the run: rerun"
CSV_PAIRS = [("processed/dirs_county_day.csv", "dirs_county_day.csv"), ("processed/storms.csv", "storms.csv")] + [
    (f"output/{n}", f"validation/{n}") for n in ("validation_dirs.csv", "validation_summary.csv",
                                                 "excluded_reports.csv", "area_status_counts.csv",
                                                 "external_validation_fcc_2017.csv",
                                                 "external_validation_fcc_michael.csv",
                                                 "external_validation_olukola.csv",
                                                 "external_validation_fcc_21_99.csv")] + [
    ("processed/dirs_cable_wireline.csv", "context/dirs_cable_wireline.csv"),
    ("processed/fema_ia_county_storm.csv", "context/fema_ia_county_storm.csv"),
    ("output/fema_ia_set_aside.csv", "context/fema_ia_set_aside.csv")]
# the hazard table needs the NCEI files, which are not redistributed: compared only when step 18 was run with them
NCEI_PAIRS = [("processed/hazard_ncei_county_storm.csv", "context/hazard_ncei_county_storm.csv"),
              ("output/hazard_ncei_storm_summary.csv", "context/hazard_ncei_storm_summary.csv")]


@built
@pytest.mark.parametrize("built_path, published", CSV_PAIRS)
def test_csv_matches_published_byte_for_byte(built_path, published):
    got, want = (BUILD / built_path).read_bytes(), (PUBLISHED / published).read_bytes()
    if got != want:
        g, w = got.decode("utf-8").splitlines(), want.decode("utf-8").splitlines()
        diff = [(i + 1, a, b) for i, (a, b) in enumerate(zip(g, w)) if a != b]
        pytest.fail(f"{built_path}: {len(g)} vs {len(w)} lines, {len(diff)} differ; first: "
                    + " | ".join(f"line {n}: built {a!r} published {b!r}" for n, a, b in diff[:3]))


@pytest.mark.parametrize("built_path, published", NCEI_PAIRS)
def test_ncei_tables_match_published_when_built(built_path, published):
    if not (BUILD / built_path).exists():
        pytest.skip("needs the NCEI Storm Events files (not redistributed): set NCEI_RAW_DIR and run step 18")
    assert (BUILD / built_path).read_bytes() == (PUBLISHED / published).read_bytes(), built_path


# 4.0.0 (M2): steps 20 to 24 write to build/derived and build/docs; each file must match its published copy byte for
# byte. The Delta/Zeta PDF re-read needs poppler's pdftotext, so it is compared only when step 21 could run it.
DERIVED_FILES = ["cause_carryover_check.csv", "cause_quality_flags.csv", "cause_shares_sensitivity.csv",
                 "external_headline_check.csv", "sensitivity_helene_milton_overlap.csv"]
DOCS_FILES = ["sensitivity_single_report_counties.csv", "storm_inventory.csv", "STORM_COVERAGE.md", "dirs_activations.csv",
              "wireline_psap_inventory.csv"]
# 5.0.0: the cable/wireline and PSAP module (steps 25 to 27), every published file, the second extraction's included
MODULE_FILES = sorted(p.relative_to(REPO / "data").as_posix() for p in (REPO / "data" / "modules").rglob("*.csv"))
PAIRS_4 = ([(f"derived/{n}", REPO / "data" / "derived" / n) for n in DERIVED_FILES]
           + [(f"docs/{n}", REPO / "docs" / n) for n in DOCS_FILES]
           + [(n, REPO / "data" / n) for n in MODULE_FILES])


def test_the_module_is_published_and_checked():
    """5.0.0: the module's files are there, and none of its checks or comparisons was left unread (step 27 stops)."""
    names = {p.split("/")[-1] for p in MODULE_FILES}
    assert {"cable_wireline.csv", "psap_status.csv", "psap_printed_totals.csv", "checks.csv",
            "second_extraction_comparison.csv", "fcc_inconsistencies.csv", "external_check.csv"} <= names, names


@built
@pytest.mark.parametrize("built_path, published", PAIRS_4, ids=[p for p, _ in PAIRS_4])
def test_derived_and_docs_tables_match_published(built_path, published):
    assert (BUILD / built_path).read_bytes() == published.read_bytes(), built_path


@built
def test_pdf_recheck_matches_published_when_built():
    # step 21's own check (CI fix, 2026-12-02): only poppler's pdftotext may make this file; xpdf's (first on the PATH
    # with Git for Windows) misreads Delta's and Zeta's columns, so this fails with that reason, not a byte diff
    # CI sets PDFTOTEXT_REQUIRED=1 (Ubuntu fix, 2026-12-02): there a missing pdftotext fails, so the re-read can never
    # pass by being skipped; local runs without one still skip, with the message
    step21 = importlib.import_module("21_cause_quality_check")
    if not step21.require_poppler():
        msg = "needs poppler's pdftotext (set PDFTOTEXT) for step 21's PDF re-read; none found"
        if os.environ.get("PDFTOTEXT_REQUIRED") == "1":
            pytest.fail(f"PDFTOTEXT_REQUIRED=1 (CI): {msg}")
        pytest.skip(msg)
    got = BUILD / "derived" / "delta_zeta_pdf_check.csv"
    assert got.exists(), "poppler's pdftotext is present but step 21 did not write delta_zeta_pdf_check.csv"
    assert got.read_bytes() == (REPO / "data" / "derived" / "delta_zeta_pdf_check.csv").read_bytes()


@built
def test_results_json_matches_published():
    got = json.loads((BUILD / "output" / "results.json").read_text(encoding="utf-8"))
    want = json.loads((PUBLISHED / "results.json").read_text(encoding="utf-8"))
    diffs = differences(got, want, RTOL)
    assert not diffs, f"{len(diffs)} differences, first: {diffs[:10]}"


@built
@pytest.mark.parametrize("ext", ["csv", "parquet"])
def test_analysis_ready_panel_matches_published(ext):
    import pandas as pd
    from load import load_panel
    got = load_panel(BUILD / "processed" / f"panel_analysis_ready.{ext}")
    want = load_panel(PUBLISHED / f"panel_analysis_ready.{ext}")
    pd.testing.assert_frame_equal(got, want, check_exact=False, rtol=RTOL, atol=ATOL)


def test_inputs_match_their_hashes():
    import csv
    import hashlib
    with open(REPO / "data" / "input" / "INPUTS.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            assert hashlib.sha256((REPO / row["path"]).read_bytes()).hexdigest() == row["sha256"], row["path"]


def test_manifest_tables_unchanged():
    """Step 2b rewrites some of code/manifest; after a run they must equal the published tables."""
    import hashlib
    for line in (REPO / "code" / "manifest.sha256").read_text(encoding="utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        assert hashlib.sha256((REPO / "code" / "manifest" / name).read_bytes()).hexdigest() == digest, name


def test_addendum_4x_as_committed_matches_its_hash():
    import hashlib
    line = (REPO / "docs" / "analysis_plan_addendum_4x_as_committed.sha256").read_text(encoding="utf-8").split()
    assert hashlib.sha256((REPO / "docs" / line[1]).read_bytes()).hexdigest() == line[0]


def test_plan_as_committed_matches_its_hash():
    import hashlib
    line = (REPO / "docs" / "analysis_plan_as_committed.sha256").read_text(encoding="utf-8").split()
    assert hashlib.sha256((REPO / "docs" / line[1]).read_bytes()).hexdigest() == line[0]
