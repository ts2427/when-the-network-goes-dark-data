"""The storm coverage inventory's Pacific-basin rule (Tim, 2026-12-01): a typhoon, or an Eastern/Central Pacific storm,
is out of scope (outside the Gulf/Southeast study region), never "pending manual download" or "candidate module"."""
import csv
import importlib
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from config import DOCS, DOCS_BUILT, RAW  # noqa: E402

step23 = importlib.import_module("23_storm_inventory")
NOT_ALLOWED = {"pending manual download", "candidate module"}
PACIFIC_EVENTS = set(step23.PACIFIC_BASIN.values())
HURDAT = RAW / "nhc" / "hurdat2-1851-2025-092326.txt"


def rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def inventories() -> list[Path]:
    """The published inventory, and the rebuilt one where a build exists (the data repository's build/docs)."""
    return [p for p in {DOCS / "storm_inventory.csv", DOCS_BUILT / "storm_inventory.csv"} if p.exists()]


def is_pacific(r: dict) -> bool:
    return r["hazard_type"] == "typhoon" or f"{r['event']} ({r['year']})" in PACIFIC_EVENTS


def test_the_rule_flags_typhoons_and_the_listed_pacific_storms():
    assert step23.pacific("typhoon", "anything") and step23.pacific("hurricane", "lane")
    assert not step23.pacific("hurricane", "helene") and not step23.pacific("tropical storm", "henri")


@pytest.mark.parametrize("path", inventories(), ids=lambda p: p.parent.name)
def test_no_pacific_event_is_pending_or_a_candidate_module(path):
    inv = rows(path)
    pac = [r for r in inv if is_pacific(r)]
    assert {f"{r['event']} ({r['year']})" for r in pac} >= PACIFIC_EVENTS, "a listed Pacific storm is missing"
    for r in pac:
        assert r["status"] not in NOT_ALLOWED, f"{r['event']} ({r['year']}) is {r['status']!r}"
        assert r["status"] == "out of scope" and r["in_region"] == "n", r["event"]
        assert r["reason"].startswith(step23.PACIFIC_REASON), r["event"]
    mawar = [r for r in pac if "Mawar" in r["event"]]
    assert mawar and "Guam governor's request" in mawar[0]["reason"], "Mawar's note was lost"


def test_no_pacific_page_is_on_the_manual_downloads_list():
    ids = {r["doc_id"] for r in rows(DOCS / "manual_downloads_needed.csv")}
    slugs = set(step23.PACIFIC_BASIN) | {"mawar", "bavi", "sinlaku"}
    assert not ids & {f"page:{s}" for s in slugs}


def test_gap_audit_coverage_summary_matches_the_inventory():
    """The gap audit's section 6 states the pending list and the out-of-scope count; they must match the inventory."""
    inv = rows(DOCS / "storm_inventory.csv")
    audit = (DOCS / "gap_audit_2026-11-28.md").read_text(encoding="utf-8")
    pending = [r for r in inv if r["status"] == "pending manual download"]
    oos = [r for r in inv if r["status"] == "out of scope"]
    m = re.search(r"Pending manual download \((\d+), all Atlantic\): (.+?)\.\n", audit, re.S)
    assert m and int(m.group(1)) == len(pending)
    listed = re.sub(r"\s+", " ", m.group(2))
    assert all(f"{r['event']} ({r['year']})" in listed for r in pending)
    m = re.search(r"Out of scope \((\d+)\): (\d+) in the Pacific basin", audit)
    assert m and int(m.group(1)) == len(oos) and int(m.group(2)) == sum(is_pacific(r) for r in oos)


@pytest.mark.skipif(not HURDAT.exists(), reason="needs NHC's HURDAT2 (the Atlantic best tracks)")
def test_the_listed_pacific_storms_are_not_atlantic_storms():
    """A check on the list: none of the named storms of 2025 or earlier is in NHC's Atlantic best-track file."""
    text = HURDAT.read_text(encoding="utf-8")
    atlantic = {(m[2].strip().upper(), m[1]) for m in re.finditer(r"^AL\d\d(\d{4}),\s*([A-Z -]+),", text, re.M)}
    for ev in PACIFIC_EVENTS:
        name, year = re.fullmatch(r"(?:Hurricane|Tropical Storm) (\w+) \((\d{4})\)", ev).groups()
        if int(year) <= 2025:
            assert (name.upper(), year) not in atlantic, ev


def test_activation_reasons_match_the_inventory_for_the_pacific_basin():
    """4.0.1 (Tim, 2026-12-01): docs/dirs_activations.csv gives every Pacific-basin activation the inventory's reason,
    never "pending manual download" or a planned module."""
    acts = {(r["event"], r["year"]): r for r in rows(DOCS / "dirs_activations.csv")}
    for r in rows(DOCS / "storm_inventory.csv"):
        if is_pacific(r):
            a = acts[(r["event"], r["year"])]
            assert a["reason"] == step23.PACIFIC_REASON, (r["event"], a["reason"])
            assert "pending manual download" not in a["reason"] and "module" not in a["reason"]
