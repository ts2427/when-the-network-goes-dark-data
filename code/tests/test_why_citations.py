"""tools/why_citations.py reproduces the hand-kept citations log exactly (4.0.1).

The log, data/raw/why_citations_2026-11-28.csv, is published in the data repository. The script once lagged it (rows
R01-R13 and the M21/M22 edits were written by hand), so a rerun would have dropped rows and undone wording. These tests
fail if a rerun would change a single byte, and if any claim the log carries goes missing from the script.
"""
import importlib.util
import os
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "why_citations.py"
if not TOOL.exists():  # the data repository publishes the log, not the private tools/ that wrote it
    pytest.skip("tools/why_citations.py is in the private project only", allow_module_level=True)
spec = importlib.util.spec_from_file_location("why_citations", TOOL)
why = importlib.util.module_from_spec(spec)
spec.loader.exec_module(why)


def test_a_rerun_would_not_change_the_log():
    rows = why.build_rows(check_quotes=False)  # the rows do not depend on reading the sources
    assert why.render(rows).encode("utf-8") == why.OUT.read_bytes(), (
        "tools/why_citations.py no longer reproduces data/raw/why_citations_2026-11-28.csv; bring the script up to "
        "date with the log (or the log with the script) before rerunning it")


def test_every_logged_claim_is_in_the_script():
    logged = pd.read_csv(why.OUT, dtype=str, keep_default_na=False)
    assert len(logged) == 85
    built = [r["claim_id"] for r in why.build_rows(check_quotes=False)]
    assert built == logged["claim_id"].tolist()
    assert {f"R{i:02d}" for i in range(1, 14)} <= set(built)


def test_the_michael_attributions_of_2026_12_01():
    rows = {r["claim_id"]: r for r in why.build_rows(check_quotes=False)}
    assert "citing one provider's filing" in rows["A09"]["claim_text"]
    assert "citing one provider's comments" in rows["A20"]["claim_text"]
    assert "fn. 58" in rows["A09"]["note"] and "fn. 61" in rows["A20"]["note"]


def _poppler():
    exe = os.environ.get("PDFTOTEXT", "")
    return exe if exe and Path(exe).exists() and "poppler" in exe.lower() else ""


@pytest.mark.skipif(not _poppler(), reason="the quote check reads PDFs with poppler's pdftotext (set PDFTOTEXT)")
def test_every_quote_is_in_its_stored_source():
    why.PDFTOTEXT = _poppler()
    rows = why.build_rows(check_quotes=True)  # raises SystemExit on any quote not found word for word
    assert len(rows) == 85
