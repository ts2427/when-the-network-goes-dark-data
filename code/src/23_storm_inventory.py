"""Part D (Tim's prompt, 2026-11-28): the storm coverage inventory, from stored files and Tim's notes only.

  python src/23_storm_inventory.py   (step 23; was tools/storm_inventory.py)

Writes docs/storm_inventory.csv (Tim's columns) and docs/STORM_COVERAGE.md. Nothing is fetched. Definitions:
docs/decisions.md, 2026-11-28 (Part D).
"""
import csv
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from config import DOCS_BUILT, MANIFEST, STORM_LISTING, STUDY_STATES  # noqa: E402

ACT = DOCS_BUILT / "dirs_activations.csv"  # step 19, run before this step
LISTING = STORM_LISTING
OUT_CSV = DOCS_BUILT / "storm_inventory.csv"  # docs/ here; build/docs/ in the data repository
OUT_MD = DOCS_BUILT / "STORM_COVERAGE.md"
CHECKED_UTC = "2026-11-28T16:34:58+00:00"  # when the stored files and notes were checked (Part D)
COLS = ["event", "year", "hazard_type", "states_or_territories", "in_dataset", "report_count_known", "has_county_tables",
        "has_cause_columns", "in_region", "status", "reason", "example_doc_url", "checked_utc"]
NOT_READ = "not read"
MARIA_DOCS = ["DOC-346881A1", "DOC-347364A1", "DOC-347571A1", "DOC-348313A1"]  # Tim's note; not fetched
TROPICAL = ("hurricane", "tropical storm", "typhoon")
# Pacific basin (Tim, 2026-12-01): every typhoon, and these Eastern/Central Pacific storms by FCC page slug
PACIFIC_BASIN = {"lane": "Hurricane Lane (2018)", "hilary": "Tropical Storm Hilary (2023)",
                 "lowell": "Hurricane Lowell (2026)"}
PACIFIC_REASON = "Pacific basin (typhoon or Eastern/Central Pacific hurricane), outside the Gulf/Southeast study region"
MAWAR_NOTE = "public reports stopped at the Guam governor's request (Tim's note)"


def pacific(kind: str, slug: str) -> bool:
    return kind == "typhoon" or slug in PACIFIC_BASIN


def region(geo: str) -> str:
    if not geo or geo.startswith(NOT_READ):
        return "unknown"
    places = [x.strip() for x in re.split(r",|\(|\)|:| and ", re.sub(r"also outside the study states", "", geo)) if x.strip()]
    inside = [p for p in places if p in STUDY_STATES]
    return "y" if inside and len(inside) == len(places) else "n"


def count(n: str) -> str:
    m = re.match(r"(\d+)", n or "")
    return m.group(1) if m else "unknown"


def main():
    now = CHECKED_UTC  # fixed, so a rerun reproduces the file byte for byte (M2, 2026-11-28)
    act = pd.read_csv(ACT, dtype=str, keep_default_na=False)
    man = pd.read_csv(MANIFEST, dtype=str, keep_default_na=False)
    first_doc = man.sort_values(["report_date", "doc_id"]).groupby(["nhc_id", "dirs_activation_date"]).pdf_url.first()
    rows = []
    for a in act.itertuples():
        kind = a.event_type
        geo = a.geography
        if a.decision != "exclude":
            causes = "y" if "out due to damage" in a.table_columns else "n"
            url = first_doc.get((a.nhc_id, a.dirs_activation_date), "")
            rows.append(dict(event=a.event, year=a.year, hazard_type=kind, states_or_territories=geo, in_dataset="y",
                             report_count_known=count(a.n_reports), has_county_tables="y", has_cause_columns=causes,
                             in_region="y", status="included", reason="In the panel (inclusion rule, DATASHEET.md)",
                             example_doc_url=url, checked_utc=now))
            if "also outside the study states" in geo:
                rows[-1]["reason"] += "; its reports also cover places outside the study states, which are not in the panel"
            continue
        slug = a.page_url.rstrip("/").split("/")[-1]
        tables = "unknown"
        if "no county table" in a.table_columns:
            tables = "n"
        elif "county table" in a.table_columns or "municipio" in a.table_columns:
            tables = "y"
        causes = "n" if "no cause columns" in a.table_columns else "unknown"
        reg = region(geo)
        if slug == "matthew":
            reg = "y"  # Tim's note: Florida to Virginia
        elif pacific(kind, slug):
            reg = "n"  # Pacific basin: outside the ten study states
        url = ""
        if pacific(kind, slug):  # 2026-12-01: out of scope, never pending or a candidate module
            status, reason = "out of scope", PACIFIC_REASON
            if slug == "mawar":
                reason += "; " + MAWAR_NOTE
        elif slug == "matthew":
            status, reason = ("pending manual download", "Candidate module (pre-cause era, 2016) once its reports are "
                              "read: they are listed at fcc.gov/matthew with PDFs on transition.fcc.gov, neither of which "
                              "is requested (docs/manual_downloads_needed.csv)")
        elif slug == "maria":
            status = "candidate module"
            reason = ("Territorial module (Puerto Rico, U.S. Virgin Islands); known reports include "
                      + ", ".join(MARIA_DOCS) + " (Tim's note; not fetched); municipio and island tables, no cause columns")
            url = f"https://docs.fcc.gov/public/attachments/{MARIA_DOCS[0]}.pdf"
        elif slug == "fiona":
            status, reason = "candidate module", "Territorial module (Puerto Rico); 2 reports in the manifest as out_of_scope"
            m = man[man.storm_name.str.contains("Fiona", case=False)]
            url = m.pdf_url.iloc[0] if len(m) else ""
            tables = "y"
        elif slug == "isaias-2020":
            status, reason = "candidate module", "Connecticut only, outside the ten study states (Tim's note: DOC-366047A1)"
            url = "https://docs.fcc.gov/public/attachments/DOC-366047A1.pdf"
        elif slug == "laura" and "Puerto Rico" in a.event:
            status, reason = "candidate module", "Territorial module (Puerto Rico, U.S. Virgin Islands); page not read"
        elif kind in TROPICAL and NOT_READ in a.reason + geo:
            status, reason = "pending manual download", ("Its geography is not known without its FCC page, which is "
                                                         "not requested (docs/manual_downloads_needed.csv)")
        elif kind in TROPICAL:
            status, reason = "candidate module", a.reason
        else:
            status, reason = "out of scope", a.reason
        rows.append(dict(event=a.event, year=a.year, hazard_type=kind, states_or_territories=geo or NOT_READ,
                         in_dataset="n", report_count_known=count(a.n_reports), has_county_tables=tables,
                         has_cause_columns=causes, in_region=reg, status=status, reason=reason, example_doc_url=url,
                         checked_utc=now))
    # the listing's Archives section (pre-2016)
    archives = []
    on = False
    for line in LISTING.read_text(encoding="utf-8").splitlines():
        if line.strip() == "Archives":
            on = True
            continue
        if on and " | https://" in line:
            archives.append(line.split(" | ")[0].strip())
    for name in archives:
        if "Katrina" in name:
            rows.append(dict(event="Hurricane Katrina", year="2005", hazard_type="hurricane",
                             states_or_territories="not read", in_dataset="n", report_count_known="0",
                             has_county_tables="n", has_cause_columns="n", in_region="unknown", status="not retrievable",
                             reason="Before DIRS existed: FCC 24-5 (para. 6) says DIRS was established in 2007 \"in "
                             "response to Hurricane Katrina\"; the listing's entry is the Katrina Panel",
                             example_doc_url="", checked_utc=now))
        elif "Sandy" in name:
            rows.append(dict(event="Hurricane Sandy", year="2012", hazard_type="hurricane", states_or_territories="not read",
                             in_dataset="n", report_count_known="unknown", has_county_tables="unknown",
                             has_cause_columns="unknown", in_region="unknown", status="pending manual download",
                             reason="The listing's Archives entry is the FCC's emergency actions page, not read; whether "
                             "county reports exist is not known", example_doc_url="", checked_utc=now))
        elif "Derecho" in name:
            rows.append(dict(event="Derecho (2012)", year="2012", hazard_type="derecho", states_or_territories="not read",
                             in_dataset="n", report_count_known="unknown", has_county_tables="unknown",
                             has_cause_columns="unknown", in_region="unknown", status="out of scope",
                             reason="Not a hurricane or tropical storm; the listing's entry is the FCC's report and "
                             "recommendations", example_doc_url="", checked_utc=now))
    inv = pd.DataFrame(rows, columns=COLS)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(inv.to_dict("records"))
    OUT_MD.write_text(coverage_md(inv), encoding="utf-8", newline="\n")
    print(f"{OUT_CSV.name}: {len(inv)} events {inv.status.value_counts().to_dict()}")


PRIORITY = [  # candidate modules in priority order, with why
    ("Hurricane Matthew (2016)", "In the study region (Florida to Virginia, Tim's note) and the same county-table era as "
     "2017; needs its 8 reports downloaded by hand first (transition.fcc.gov is not requested). No cause columns."),
    ("Hurricane Maria (2017)", "The largest single record (107 reports, FCC 2017 season report); municipio and island "
     "tables without cause columns; a territorial module with its own geography (municipios, not counties)."),
    ("Hurricane Fiona (2022)", "Two reports already in the manifest (out_of_scope); municipio table; a small first "
     "territorial test."),
    ("Tropical Storm Laura, Puerto Rico and USVI (2020)", "Territorial; its page was not read."),
    ("Tropical Storm Isaias (2020), Connecticut", "Outside the study states (Connecticut only); a test of extending the "
     "region."),
]

HAZARD = [  # source, licence, access route, county aggregation, status
    ("NHC Tropical Cyclone Reports: storm surge and high-water-mark tables (all 22 storms)", "U.S. government work; "
     "licence not checked", "PDF reports at nhc.noaa.gov/data/tcr/ (one opened, Delta, for Part B)",
     "Maximum surge or high-water mark per county from the tables' locations", "Listed; not downloaded"),
    ("USACE Hurricane Helene high-water marks", "Not checked", "lrd.usace.army.mil (Helene flood data collection page; "
     "not opened)", "County maximum of the marks", "Listed; not downloaded"),
    ("NOAA Stage IV and MRMS rainfall", "Not checked", "NOAA/NCEP and NSSL distributions (not opened)",
     "Storm-total rainfall averaged or maximised over each county's grid cells", "Listed; not downloaded"),
    ("OpenFEMA NFIP redacted claims", "OpenFEMA terms (the project already shows OpenFEMA's disclaimer); this "
     "dataset not checked", "OpenFEMA API", "Claims and paid amounts per county and storm (date of loss)",
     "Listed; not downloaded"),
    ("IBTrACS", "Not checked", "NOAA NCEI", "As for HURDAT2: distance and wind at closest approach", "Listed; not "
     "downloaded (HURDAT2 already covers the Atlantic storms)"),
    ("ERA5 gusts", "Not checked", "Copernicus Climate Data Store", "Maximum gust over each county's grid cells",
     "Listed; not downloaded"),
    ("USGS ScienceBase data releases for STN (storm-tide and high-water-mark data)", "Not checked",
     "ScienceBase data releases only: the USGS STN web endpoint answered HTTP 403 before and is not used",
     "County maximum of the marks", "Listed; not downloaded"),
]


def coverage_md(inv: pd.DataFrame) -> str:
    by = inv.status.value_counts()
    inc = inv[inv.status == "included"]
    pend = inv[inv.status == "pending manual download"]
    oos = inv[inv.status == "out of scope"]
    n_pac = int(oos.reason.str.startswith(PACIFIC_REASON).sum())
    L = ["# Storm coverage", "",
         "Written by `src/23_storm_inventory.py` (2026-11-28; `code/src/` in the data repository) from stored files and Tim's notes only; nothing was "
         "fetched. Every event, with its columns: `docs/storm_inventory.csv`.", "",
         "| Status | Events |", "|---|---|", *[f"| {k} | {v} |" for k, v in by.items()], "",
         "## What is included", "",
         f"{len(inc)} storms, {inc.year.min()} to {inc.year.max()}, in the ten study states "
         f"({', '.join(STUDY_STATES)}), every report of each: "
         + ", ".join(f"{r.event} ({r.year})" for r in inc.itertuples()) + ". The inclusion rule is in `DATASHEET.md`.", "",
         "## Candidate modules, in priority order", "",
         *[f"{i}. **{name}.** {why}" for i, (name, why) in enumerate(PRIORITY, 1)], "",
         "Other events on the FCC's listing are out of scope here (other hazards, or the Pacific basin) or pending a "
         "manual download (their pages or reports have not been read); see the inventory.", "",
         f"- **Pending manual download ({len(pend)}):** " + ", ".join(f"{r.event} ({r.year})" for r in pend.itertuples())
         + ".",
         f"- **Out of scope ({len(oos)}):** {n_pac} in the Pacific basin, outside the Gulf/Southeast study region, and "
         f"{len(oos) - n_pac} other hazards.", "",
         "## Known to be unavailable", "",
         "- **Before 2007: no DIRS.** FCC 24-5 (para. 6) says DIRS was established in 2007 \"in response to Hurricane "
         "Katrina\", so Katrina (2005) and earlier storms have no DIRS reports.",
         "- **2007 to 2015.** Not known: the FCC's listing has an Archives section (Sandy, the 2012 derecho, the Katrina "
         "Panel) whose pages were not read. Whether county reports exist for those years is open.",
         "- **2016.** Matthew's reports are listed by the FCC but not stored; pending manual download.",
         "- **Guam (Mawar, 2023).** Public reports stopped at the governor's request (Tim's note).", "",
         "## How to add a storm", "",
         "A new storm is added as a **module**: its own files beside the existing ones, so every published value is "
         "unchanged and the release is a **minor** version (`docs/update_procedure.md`, the versioning policy). Adding "
         "it into the main panel instead changes pooled results and is a major version.", "",
         "1. Commit the module's analysis plan before reading its reports.",
         "2. List its reports in `manifest/dirs_reports.csv` (storm, NHC ID, DIRS activation date, report date, DOC id, "
         "URLs), with its notices for the reporting area (`src/02b_reporting_areas.py`).",
         "3. Download through the logged step (`src/02_download.py`: SHA-256 in `manifest/downloads.csv`); where a site "
         "refuses automated requests, record it and download by hand into `data/raw/sources/`.",
         "4. Parse and validate (`src/03_parse_dirs.py`, `src/04_validate_dirs.py`); a new table layout gets its own "
         "parser branch and tests.",
         "5. Map names to FIPS (or municipios, for a territorial module), add the covariates, and write the module's "
         "files; check that every existing file's SHA-256 is unchanged (`code/tests/test_version_guard.py`).",
         "6. Log every decision in `docs/decisions.md`, add the module to the CHANGELOG, and release as a minor version.",
         "", "## Candidate hazard datasets (listing only; nothing downloaded)", "",
         "| Dataset | Licence | Access route | County aggregation | Status |", "|---|---|---|---|---|",
         *[f"| {a} | {b} | {c} | {d} | {e} |" for a, b, c, d, e in HAZARD], ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
