"""Step 14 (Phase C): assemble the public data repository, when-the-network-goes-dark-data.

Usage: python src/14_data_repo.py [TARGET]   (default: ../../when-the-network-goes-dark-data next to threshold-site)

Copies only what may be published:
  data/input/     FCC DIRS reports (PDF and text), FCC notices, the two FCC orders cited, Census, ACS, CDC/ATSDR SVI,
                  OpenFEMA pages, NHC files, EAGLE-I's filtered extract plus MCC.csv and coverage_history.csv (never a
                  year file), and the BDC county provider counts (counts only; never a raw BDC file or provider ID).
                  INPUTS.csv gives each file's source, URL, retrieval time and SHA-256.
  data/analysis/  the published panel, the storm table, results.json (what the page shows) and, since 2.2.0, the
                  analysis-ready panel (CSV and Parquet).
  code/           the pipeline (src/), its hand-made tables (manifest/) and tests, with a config.py that reads
                  data/input and writes build/.
  docs/           the analysis plan as committed (with its SHA-256), the addendum, the decision log, sources notes.
Writes README.md, SOURCES.md, CITATION.cff, CHANGELOG.md, DEVIATIONS.md, AI_ASSISTANCE.md, LICENSE, LICENSE-DATA.md,
datapackage.json and CODEBOOK.md (generated from datapackage.json), run_all.py, requirements.txt, requirements.lock
(copied from this project, with hashes; uv pip compile) and the CI workflow (.github/workflows/ci.yml). Then checks
datapackage.json with frictionless (0 errors or it stops).
Never copies .env, .venv, data/interim, data/raw/bdc, the EAGLE-I year files or anything else not listed here.
"""
import hashlib
import importlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

import load
from config import (BDC_COUNTS, BDC_COUNTS_META, DOWNLOADS_LOG, EAGLEI_EXTRACT, EAGLEI_RAW_DIR, OUTPUT, PROCESSED,
                    RAW, REGIMES, ROOT)

VERSION = "5.0.0"
RELEASE_DATE = importlib.import_module("11_build_page").RELEASE_DATE_5_0_0  # one date: step 11 (5.0.0 release day)
RELEASE_DATE_4_0_1 = importlib.import_module("11_build_page").RELEASE_DATE_4_0_1  # the [4.0.1] entry keeps its date
RELEASE_DATE_4_0_0 = importlib.import_module("11_build_page").RELEASE_DATE_4_0_0  # the [4.0.0] entry keeps its date
CREATED = f"{RELEASE_DATE}T12:00:00-06:00"  # datapackage.json created: ISO 8601 date-time (v2.2.0)
# Set to True only after CI has passed on both ubuntu-latest and windows-latest (README then says so).
CI_PASSED_ON_BOTH = False  # 4.0.0: not yet run on CI
# Tim's versioning policy, 2026-11-27 (4.0.0): CHANGELOG, README, DATASHEET, CONTRIBUTING, docs/update_procedure.md
POLICY_TEXT = ("major: an existing published value, or the meaning of a variable, changes; minor: rows, storms, files or variables are added and every existing published value is unchanged; patch: no value changes (bytes may change, for example a format or documentation fix, and the changelog says so)")
MANIFEST_CSV = ROOT / "manifest" / "dirs_reports.csv"
SNAPSHOTS = ROOT / "snapshots"  # the version guard's frozen record of each major version's published files
GITHUB = "https://github.com/ts2427/when-the-network-goes-dark-data"
BOOTSTRAP_NOTE = importlib.import_module("11_build_page").BOOTSTRAP_METHODS
PUBLIC_REQUIREMENTS = [
    "pandas==2.3.3", "numpy==2.5.5", "scipy==1.18.1", "statsmodels==0.15.0", "scikit-learn==1.9.1",
    "lifelines==0.30.3", "pdfplumber==0.11.11", "pdfminer.six==20260107", "pypdfium2==5.15.2",  # 4.0.0: second reading
    "geopandas==1.2.0", "shapely==2.2.0",
    "pyogrio==0.13.0", "pyproj==3.8.0", "pyarrow==26.0.1", "requests==2.34.2", "pytest==9.2.0",
    "frictionless==5.21.0", "matplotlib==3.11.2", "nbmake==1.5.5", "ipykernel==7.4.0", "ruff==0.17.6"]
LOCKFILE = ROOT / "requirements.lock"  # uv pip compile requirements.txt --universal --generate-hashes (see README)
_PANEL = pd.read_csv(PROCESSED / "dirs_county_day.csv", usecols=["storm_key", "doc_id"])
N_STORMS, N_REPORTS = _PANEL.storm_key.nunique(), _PANEL.doc_id.nunique()  # from the panel, never typed
N_STORMS_210 = 21  # storms in the panel as published in 2.1.0 (CHANGELOG history)
REPO_NAME = "when-the-network-goes-dark-data"
TITLE = "When the Network Goes Dark: Gulf Coast cell-site outages in hurricanes, 2017-2026 (data and code)"
AUTHOR = {"family": "Spivey", "given": "Timothy D.", "orcid": "0009-0009-8990-4308"}
PAGE_URL = "https://thresholddatasciences.com/analysis/when-the-network-goes-dark/"
PLAN_COMMIT = "9fc17a4"
PLAN_FILE = "docs/analysis_plan.md"
# addendum 4.x-1 (v3.2.0): committed on its own before its sources were downloaded or anything was computed
ADDENDUM_COMMIT = "d7bdc66"
ADDENDUM_FILE = "docs/analysis_plan_addendum_4x.md"
STUDY_FIPS = {"48", "22", "28", "01", "12", "13", "45", "37", "47", "51"}

# data/input subfolder -> (source label, files): every published input, by name
INPUT_DIRS = {
    "dirs": "FCC DIRS Communications Status Reports",
    "notices": "FCC DIRS activation and area-change notices",
    "census": "U.S. Census Bureau",
    "acs": "U.S. Census Bureau, ACS 5-year 2022 (Census Data API)",
    "svi": "CDC/ATSDR Social Vulnerability Index 2022",
    "fema": "OpenFEMA Disaster Declarations Summaries v2",
    "fema_ia": "OpenFEMA Individual Assistance: RI-IHP v2 and Housing Assistance Program Data - Renters v2 (v3.2.0)",
    "nws": "NWS zone-county correlation file bp16ap26.dbx (v3.2.0)",
}
NHC_FILES = ["hurdat2-1851-2025-092326.txt", "al092026_best_track.zip"]
RULE_FILES = ["FCC-22-50A1_Rcd.pdf", "FCC-26-34A1.txt"]
EXTERNAL_FILES = ["DOC-353805A1.pdf"]  # the FCC's 2017 season report, for the external check (step 15, v3.1.0)
MICHAEL_FILES = ["DOC-357387A1.pdf"]  # the FCC's Hurricane Michael report, for the external check (step 15b, v3.2.0)
FCC_21_99_FILES = ["FCC-21-99A1.pdf"]  # FCC 21-99, whose footnote 60 gives Ida's causes (step 15b, v3.2.0)
EAGLEI_FILES = ["MCC.csv", "coverage_history.csv"]  # unmodified EAGLE-I files; the year files are never copied
BDC_LISTINGS = ["storm_releases.json", "provider_summary_files.csv"]
STORM_PAGE_FILES = ["fcc_storm_documents.csv", "fcc_storm_documents_supplement.csv", "README_fcc_storm_documents.md"]

NEVER = (".env", ".venv", "__pycache__", "bdc_provider_county", "eaglei_outages_", "bdc_us_provider_summary",
         "listAvailabilityData", ".pytest_cache")
MAX_BYTES = 50 * 1024 * 1024

# --------------------------------------------------------------------------------------------------- codebook --
# Display wording for a stored rule-period label that overstates what was in force (decision log, 2026-11-25): FCC
# 26-34's DIRS streamlining (47 CFR 4.18, amendatory instruction 3, and the new forms) was not in force when Isaias was
# reported. The stored label (config.REGIMES, results.json) changes only in the next major version.
PERIOD_DISPLAY = {"Streamlined DIRS (FCC 26-34)":  # 5.0.0: the delayed part named exactly (Tim's decision, 2026-12-13)
                  "Mandatory DIRS, with FCC 26-34 in effect from 2026-06-30 (its revised reporting list and "
                  "public-safety networks paragraph, 47 CFR 4.18(a)(1)\u2013(5) and (c), delayed indefinitely)"}  # 3.2.1: worded so it cannot be read as DIRS being suspended
PERIODS = "; ".join(f"P{i}: {PERIOD_DISPLAY.get(name, name)} ({start} to {end if end < '2099' else 'present'})"
                    for i, (name, start, end) in enumerate(REGIMES))
SITE_LIMIT = ("Cell sites as reported by providers to the FCC; a site out is not a count of people without service "
              "(the FCC's caveat).")
PANEL_FIELDS = [
    # name, type, description, unit, limitation
    ("storm_key", "string", "Storm key: NHC ID and DIRS activation date, joined by an underscore.", "",
     "Names repeat across years (Isaias 2020 and 2026); always join on this key, not the name."),
    ("nhc_id", "string", "National Hurricane Center storm ID (basin, number, year).", "", ""),
    ("storm", "string", "Storm name.", "", "Not unique across years."),
    ("dirs_activation_date", "date", "Date the FCC activated DIRS for the storm.", "", ""),
    ("rule_period", "string", f"FCC rule period by activation date. {PERIODS}.", "",
     "Descriptive grouping only; periods differ in storms, hazards and filers."),
    ("doc_id", "string", "FCC EDOCS document number of the report.", "", ""),
    ("report_date", "date", "Date of the report.", "", ""),
    ("as_of_utc", "datetime", "The report's stated as-of time, in UTC.", "UTC",
     "Where the report prints none, set to 12:00 Eastern on the report date (as_of_imputed)."),
    ("as_of_imputed", "boolean", "True when as_of_utc was set to 12:00 Eastern because the report prints no time.", "",
     ""),
    ("report_status", "string", "Validation status of the report (step 4): ok, flagged (a check raised a note) or "
     "known_fcc_inconsistency (a stated total the FCC's own rows do not sum to, listed in "
     "code/manifest/known_fcc_inconsistencies.csv).", "", "Excluded reports are not in the file."),
    ("state", "string", "State, as printed.", "", "Ten study states only."),
    ("county", "string", "County as printed by the FCC; case and suffix vary by report format.", "",
     "Use fips or county_name_census."),
    ("county_name_census", "string", "The county's 2020 Census name for its FIPS code (NAMELSAD form, e.g. "
     "\"Baldwin County\", \"Orleans Parish\"), from data/input/census/national_county2020.txt.", "",
     "Added in 4.0.0. One name per FIPS across every report."),
    ("fips", "string", "Five-digit county FIPS code (with leading zero).", "",
     "Mapped from the printed name with code/manifest/fips_exceptions.csv."),
    ("sites_served", "integer", "Cell sites served in the county, as reported.", "sites",
     "The denominator differs by storm and report; compare percentages with care. " + SITE_LIMIT),
    ("sites_out", "integer", "Cell sites out of service in the county, as reported.", "sites", SITE_LIMIT),
    ("pct_out", "number", "Percent of sites out, as printed (computed from the two counts where not printed).",
     "percent", "Where pct_printed is false the value is computed, not printed."),
    ("pct_printed", "boolean", "True when the report printed the percent column.", "", ""),
    ("out_damage", "integer", "Sites out due to damage, as reported.", "sites",
     "Blank where the report has no cause columns. Causes can overlap (see out_overattributed)."),
    ("out_transport", "integer", "Sites out due to transport (backhaul), as reported.", "sites",
     "Blank where the report has no cause columns."),
    ("out_power", "integer", "Sites out due to power, as reported.", "sites",
     "Blank where the report has no cause columns."),
    ("on_backup_power", "integer", "Sites operating on backup power, as reported.", "sites",
     "Blank where the report has no such column. Not a measure of sites about to fail."),
    ("out_unattributed", "integer", "Sites out with no cause given: sites_out minus the three causes, never below 0.",
     "sites", "Blank where the report has no cause columns. Kept apart from out_overattributed; never net them."),
    ("out_overattributed", "integer", "Causes in excess of sites out (sites counted under more than one cause).",
     "sites", "Blank where the report has no cause columns."),
    ("area_status", "string", "Whether the county is in the FCC's notice area on the report date: inside, "
     "inside_spelling_variant, outside_notice_area or table_not_in_list.", "",
     "From the FCC's notices (code/manifest/reporting_areas.csv)."),
    ("fema_declared", "boolean", "True if OpenFEMA lists a declaration for the storm covering the county.", "",
     "Context for reuse only; no result uses it. This product uses the Federal Emergency Management Agency's "
     "OpenFEMA API, but is not endorsed by FEMA."),
    ("time_flag", "string", "Blank, or pre_onset_likely_marco for Laura's Aug 25, 2020 report (the FCC's combined "
     "Marco and Laura report), which is kept but left out of every time-based result.", "", ""),
]
STORM_FIELDS = [
    ("nhc_id", "string", "National Hurricane Center storm ID.", "", ""),
    ("dirs_activation_date", "date", "Date the FCC activated DIRS.", "", ""),
    ("storm_key", "string", "NHC ID and DIRS activation date.", "", ""),
    ("storm", "string", "Storm name.", "", "Not unique across years."),
    ("rule_period", "string", f"FCC rule period by activation date. {PERIODS}.", "", "Blank for storms not in the panel."),
    ("landfall_utc", "datetime", "Day 0: the first time the storm's 34-kt wind radii reach a study-state county "
     "(fallback: first study-state landfall at tropical-storm strength or above).", "UTC",
     "Defined from NHC best-track radii; see docs/decisions.md (2026-11-23)."),
    ("landfall_source", "string", "Which rule set day 0.", "", ""),
    ("previous_landfall_utc", "datetime", "Day 0 under the original rule (kept for chapter 8's comparison).", "UTC",
     "Superseded; not used for the main results."),
    ("interim_landfall_utc", "datetime", "Day 0 under the first 2026-11-23 rule (kept for comparison).", "UTC",
     "Superseded; not used for the main results."),
    ("n_reports", "integer", "Reports in the panel.", "reports", "Blank for storms not in the panel. DOC-375778A1 "
     "and DOC-375808A1 are shared by Ida and Nicholas and counted for both, so the column sums to more than the reports "
     "used (README, Report counts)."),
    ("n_counties", "integer", "Counties in the panel.", "counties", "Blank for storms not in the panel."),
    ("first_report", "date", "First report date in the panel.", "", ""),
    ("last_report", "date", "Last report date in the panel.", "", "The FCC's last public report, not the end of outages."),
    ("excluded_reports", "string", "Reports left out, with date and reason.", "", ""),
    ("in_panel", "boolean", "True if the storm has at least one report in the panel.", "", ""),
]
BDC_FIELDS = [
    ("release", "date", "FCC Broadband Data Collection release (as-of date).", "", ""),
    ("fips", "string", "Five-digit county FIPS code.", "", "Study-state counties only."),
    ("mobile_half", "integer", "Mobile broadband providers reporting coverage of at least half of the county.",
     "providers", "Reported coverage, not which networks were out; providers are never named."),
    ("mobile_any", "integer", "Mobile broadband providers reporting any coverage in the county.", "providers",
     "Reported coverage, not which networks were out."),
    ("fixed_any_excl_near_universal", "integer", "Fixed providers with any residential service, near-universal "
     "providers excluded.", "providers", "Near-universal: service in at least 95% of study-state counties."),
    ("fixed_any", "integer", "Fixed providers with any residential service.", "providers",
     "Includes near-universal (likely satellite or national fixed-wireless) providers."),
    ("fixed_half", "integer", "Fixed providers serving at least half of residential locations.", "providers", ""),
    ("fixed_half_excl_near_universal", "integer", "As fixed_half, near-universal providers excluded.", "providers", ""),
]

_EAGLEI_LIMIT = ("ORNL/DOE EAGLE-I (CC BY 4.0); 'customers' are meters. Blank where no EAGLE-I record lies within 30 "
                 "minutes of the time (never set to zero); see eaglei_match.")
_GROUP_NOTE = ("For storms before 2022 (bdc_role 'sensitivity') the release postdates the storm; chapter 13's main "
               "analysis uses storms from 2022 on.")
ANALYSIS_READY_EXTRA = [  # v2.2.0: columns of panel_analysis_ready after the published panel's (PANEL_FIELDS)
    ("eaglei_time", "datetime", "Time of the EAGLE-I record matched to the report's as-of time.", "UTC",
     "Blank when no record lies within 30 minutes."),
    ("eaglei_match", "string", "EAGLE-I match at the as-of time: matched, no_record_within_30min, "
     "county_not_in_eaglei_window, no_as_of_time or no_eaglei_release (Isaias 2026; EAGLE-I ends in 2025).", "", ""),
    ("eaglei_gap_min", "number", "Minutes between the matched record and the as-of time.", "minutes", ""),
    ("eaglei_customers_out", "integer", "Electricity customers out at the as-of time.", "customers", _EAGLEI_LIMIT),
    ("eaglei_customers_out_6h", "integer", "Customers out 6 hours before the as-of time.", "customers", _EAGLEI_LIMIT),
    ("eaglei_customers_out_12h", "integer", "Customers out 12 hours before.", "customers", _EAGLEI_LIMIT),
    ("eaglei_customers_out_24h", "integer", "Customers out 24 hours before.", "customers", _EAGLEI_LIMIT),
    ("eaglei_customers_out_zero_filled", "integer", "As eaglei_customers_out, with no record counted as 0 where the "
     "county has an EAGLE-I record in the storm's window.", "customers", "Sensitivity display only."),
    ("eaglei_modeled_customers", "integer", "EAGLE-I modeled customers in the county (MCC.csv).", "customers",
     "Below observed outages in some counties; see eaglei_mcc_flag."),
    ("eaglei_pct_out", "number", "eaglei_customers_out as a percent of eaglei_modeled_customers.", "percent",
     "Not used where eaglei_mcc_flag is not ok."),
    ("eaglei_max_out_in_window", "integer", "Highest customers out in the storm's EAGLE-I window (21 days before "
     "activation to 21 days after deactivation).", "customers", ""),
    ("eaglei_release", "boolean", "True if EAGLE-I covers the storm's year (through 2025).", "", ""),
    ("eaglei_mcc_flag", "string", "ok, mcc_below_observed_outages (percent out not used) or no_mcc.", "", ""),
    ("eaglei_coverage_flag", "string", "ok, low_coverage (state's minimum covered share below 0.75 that year; kept), "
     "coverage_unknown (no published coverage for the year) or no_eaglei_release.", "", "Coverage is published by "
     "state and year only (2018-2022)."),
    ("eaglei_state_min_covered", "number", "State's minimum share of customers covered by EAGLE-I in the storm year.",
     "share (0-1)", "Blank when not published."),
    ("eaglei_state_max_covered", "number", "State's maximum share of customers covered in the storm year.",
     "share (0-1)", "Blank when not published."),
    ("min_dist_km", "number", "Distance from the county's Census internal point to the storm's track (15-minute "
     "interpolation).", "km", "NHC HURDAT2; Isaias 2026 from the GIS best track."),
    ("wind_kt_at_closest", "number", "Storm's maximum sustained wind at the track point closest to the county.",
     "knots", ""),
    ("in_34kt", "boolean", "True if the county's internal point fell inside the 34-knot wind radii at some time.", "",
     ""),
    ("in_50kt", "boolean", "True if inside the 50-knot wind radii at some time.", "", ""),
    ("in_64kt", "boolean", "True if inside the 64-knot wind radii at some time.", "", ""),
    ("wind_zone", "string", "Chapter 7's wind zone from the three radii: inside 64 kt, 50-64 kt, 34-50 kt or outside "
     "34 kt.", "", ""),
    ("first_34kt_utc", "datetime", "First time the county was inside the 34-knot wind radii.", "UTC",
     "Blank if never inside."),
    ("nearest_landfall_utc", "datetime", "The storm's HURDAT2 landfall nearest the county.", "UTC",
     "Blank for Isaias 2026 (no landfall marker in the GIS best track)."),
    ("nearest_landfall_km", "number", "Distance from the county to that landfall.", "km", ""),
    ("track_source", "string", "HURDAT2 or GIS best track (Isaias 2026).", "", ""),
    ("landfall_utc", "datetime", "Day 0: the first time the storm's 34-knot wind radii reach a study-state county.",
     "UTC", "Same for every county of a storm; see storms.csv."),
    ("landfall_source", "string", "Which rule set day 0.", "", ""),
    ("days_since_landfall", "number", "Deprecated alias of days_since_day0 (same values), kept until 4.0.0.",
     "days", "Use days_since_day0: day 0 is not always a landfall (see landfall_source)."),
    ("days_since_day0", "number", "Days from day 0 to the report's as-of time (since 3.1.0).", "days", ""),
    ("svi_overall", "number", "CDC/ATSDR SVI 2022 overall national percentile rank (RPL_THEMES).", "percentile (0-1)",
     "Chapter 8's quartiles are of the at-risk storm-counties, not of this column's national cut points."),
    ("svi_socioeconomic", "number", "SVI 2022 theme 1, socioeconomic status (RPL_THEME1).", "percentile (0-1)", ""),
    ("svi_household", "number", "SVI 2022 theme 2, household characteristics (RPL_THEME2).", "percentile (0-1)", ""),
    ("svi_minority_language", "number", "SVI 2022 theme 3, racial and ethnic minority status (RPL_THEME3).",
     "percentile (0-1)", ""),
    ("svi_housing_transport", "number", "SVI 2022 theme 4, housing type and transportation (RPL_THEME4).",
     "percentile (0-1)", ""),
    ("acs_households", "integer", "Households, ACS 2022 5-year (B11001_001E).", "households", ""),
    ("acs_population", "integer", "Population, ACS 2022 5-year (B01001_001E).", "people", ""),
    ("acs_pct_65plus", "number", "Percent of the population aged 65 or over, ACS 2022 5-year (B01001).", "percent", ""),
    ("acs_pct_broadband", "number", "Percent of households with a broadband subscription, ACS 2022 5-year "
     "(B28002_004E / B28002_001E).", "percent", ""),
    ("bdc_release", "date", "FCC Broadband Data Collection release matched to the storm: the latest on or before day "
     "0, or the earliest for storms before 2022.", "", ""),
    ("bdc_role", "string", "main (storms from 2022 on) or sensitivity: network data from after the storm.", "", ""),
    ("bdc_mobile_half", "integer", "Mobile providers covering at least half the county's area (chapter 13's main "
     "measure).", "providers", "Reported coverage, not which networks were out; providers are never named."),
    ("bdc_mobile_any", "integer", "Mobile providers with any coverage in the county.", "providers", ""),
    ("bdc_fixed_any_excl_near_universal", "integer", "Fixed providers with any residential service, near-universal "
     "providers excluded.", "providers", ""),
    ("bdc_fixed_any", "integer", "Fixed providers with any residential service.", "providers", ""),
    ("bdc_fixed_half", "integer", "Fixed providers serving at least half of residential locations.", "providers", ""),
    ("bdc_fixed_half_excl_near_universal", "integer", "As bdc_fixed_half, near-universal providers excluded.",
     "providers", ""),
    ("bdc_mobile_half_group", "string", "Chapter 13's group on bdc_mobile_half: 2 or fewer, 3, or 4 or more "
     "(cut points fixed from counts only; results.json v2_5_groups).", "", _GROUP_NOTE),
    ("first_report_date", "date", "The county's first report in the storm's panel.", "", ""),
    ("last_report_date", "date", "The county's last report in the storm's panel.", "", ""),
    ("n_reports_county", "integer", "Reports in the storm's panel that list the county.", "reports", ""),
    ("censoring", "string", "none, left_reports_while_out (left the reports before the storm's last report while "
     "still out) or out_at_last_report.", "", "Censored counties are not recovered."),
]
ANALYSIS_READY_FIELDS = PANEL_FIELDS + ANALYSIS_READY_EXTRA


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def copy(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


# -------------------------------------------------------------------------------------------------- inputs --
def copy_inputs(T: Path) -> pd.DataFrame:
    log = pd.read_csv(DOWNLOADS_LOG, dtype=str, keep_default_na=False)
    log = log[log.status != "exists"].drop_duplicates("path", keep="last").set_index("path")
    rows, inp = [], T / "data" / "input"

    def add(src: Path, rel: str, source: str, logged: str, note: str = ""):
        copy(src, inp / rel)
        hit = log.loc[logged] if logged in log.index else None
        status = "" if hit is None else hit.status
        if status.startswith("not found"):
            note = ("The FCC served a 'not found' page for this .txt URL; the saved page is kept because step 3 reads "
                    "the .txt first and then falls back to the PDF, which holds the report.")
        rows.append({"path": f"data/input/{rel}", "source": source,
                     "doc_id": src.stem if rel.startswith(("dirs/", "notices/", "rules/")) else "",
                     "url": "" if hit is None else hit.url, "retrieved_utc": "" if hit is None else hit["when"],
                     "download_status": status, "sha256": sha256(inp / rel), "bytes": (inp / rel).stat().st_size,
                     "note": note})

    for sub, source in INPUT_DIRS.items():
        for p in sorted((RAW / sub).iterdir()):
            if p.is_file() and not p.name.startswith("."):
                add(p, f"{sub}/{p.name}", source, f"data/raw/{sub}/{p.name}")
    for name in NHC_FILES:
        add(RAW / "nhc" / name, f"nhc/{name}", "NOAA National Hurricane Center", f"data/raw/nhc/{name}")
    for name in RULE_FILES:
        add(RAW / "rules" / name, f"rules/{name}", "FCC orders (cited for rule dates)", f"data/raw/rules/{name}")
    for name in EXTERNAL_FILES:
        add(RAW / "rules" / name, f"rules/{name}", "FCC PSHSB report (external check, step 15)",
            f"data/raw/rules/{name}")
    for name in MICHAEL_FILES:
        add(RAW / "rules" / name, f"rules/{name}", "FCC PSHSB report on Hurricane Michael (external check, step 15b)",
            f"data/raw/rules/{name}", "DOC number given by the author (fcc.gov refused an automated look-up); "
            "downloaded from docs.fcc.gov.")
    for name in FCC_21_99_FILES:
        add(RAW / "rules" / name, f"rules/{name}", "FCC 21-99, notice of proposed rulemaking (external check, step 15b)",
            f"data/raw/rules/{name}")
    for name in STORM_PAGE_FILES:
        add(RAW / "storm_pages" / name, f"storm_pages/{name}", "FCC storm pages (document lists)",
            f"data/raw/storm_pages/{name}", "Compiled by reading the FCC storm pages (www.fcc.gov/<storm>) on "
            "2026-11-22; see README_fcc_storm_documents.md. No single URL.")
    for name in EAGLEI_FILES:
        add(EAGLEI_RAW_DIR / name, f"eaglei/{name}", "ORNL/DOE EAGLE-I (unmodified)", f"$EAGLEI_RAW_DIR/{name}")
    add(EAGLEI_EXTRACT, "eaglei/eaglei_extract.parquet", "ORNL/DOE EAGLE-I (modified)", "",
        "Derived by code/src/06_eaglei.py from the 2017-2024 year files: study counties and storm windows only "
        "(21 days before activation to 21 days after deactivation). Modified: aggregated to county at report times.")
    for name in BDC_LISTINGS:
        add(RAW / "bdc" / "listings" / name, f"bdc/listings/{name}", "FCC Broadband Data Collection (file list)",
            f"data/raw/bdc/listings/{name}", "Written by code/src/06c_bdc_list.py from the FCC's file listings: "
            "the files used and each storm's release (the latest on or before its day 0).")
    add(BDC_COUNTS, "bdc/bdc_county_provider_counts.csv", "FCC Broadband Data Collection (derived counts)", "",
        "Derived by code/src/06e_bdc_counties.py and 06f_bdc_counts.py: provider counts by county and release; "
        "no provider ID or name.")
    add(BDC_COUNTS_META, "bdc/bdc_county_provider_counts_meta.json", "FCC Broadband Data Collection (derived)", "",
        "The number of near-universal fixed providers and the measure definitions.")
    # 4.0.0 (M2, 2026-11-28): the listing step 23 reads, so the storm inventory can be rebuilt; added last
    add(RAW / "fcc_past_response_efforts_2026-11-27.txt", "storm_pages/fcc_past_response_efforts_2026-11-27.txt",
        "FCC Past Response Efforts listing (event names and links)", "",
        "Transcribed by the author from the FCC's listing (https://www.fcc.gov/past-response-efforts) in a browser on "
        "2026-11-27; automated requests to www.fcc.gov are not made. Read by code/src/23_storm_inventory.py.")
    idx = pd.DataFrame(rows)
    idx.to_csv(inp / "INPUTS.csv", index=False, lineterminator="\n")
    return idx


# ------------------------------------------------------------------------------------------------ analysis --
CONTEXT_FILES = [  # (built file, published name), v3.2.0 (addendum 4.x-1)
    (PROCESSED / "dirs_cable_wireline.csv", "dirs_cable_wireline.csv"),
    (PROCESSED / "fema_ia_county_storm.csv", "fema_ia_county_storm.csv"),
    (OUTPUT / "fema_ia_set_aside.csv", "fema_ia_set_aside.csv"),
    (PROCESSED / "hazard_ncei_county_storm.csv", "hazard_ncei_county_storm.csv"),
    (OUTPUT / "hazard_ncei_storm_summary.csv", "hazard_ncei_storm_summary.csv"),
]


def copy_analysis(T: Path) -> None:
    a = T / "data" / "analysis"
    copy(PROCESSED / "dirs_county_day.csv", a / "dirs_county_day.csv")
    copy(PROCESSED / "storms.csv", a / "storms.csv")  # written by step 9 (counts as integers) since v2.2.0
    for ext in ("csv", "parquet"):
        copy(PROCESSED / f"panel_analysis_ready.{ext}", a / f"panel_analysis_ready.{ext}")
    copy(OUTPUT / "results.json", a / "results.json")
    for f in ("validation_dirs.csv", "validation_summary.csv", "excluded_reports.csv", "area_status_counts.csv",
              "external_validation_fcc_2017.csv", "external_validation_fcc_michael.csv",
              "external_validation_olukola.csv", "external_validation_fcc_21_99.csv"):
        copy(OUTPUT / f, a / "validation" / f)
    for src, name in CONTEXT_FILES:  # v3.2.0: context tables that no published result reads
        copy(src, a / "context" / name)


# -------------------------------------------------------------------------------------------------- code --
PUBLIC_CONFIG_PATHS = '''"""Paths and constants shared by all scripts (public data repository).

The constants below the path block are the private project's, unchanged. Only the paths differ: inputs are read from
data/input and every output goes to build/ (set WTNGD_BUILD to use another folder). tests/test_reproduction.py
compares build/ with the published files in data/analysis.
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ROOT = REPO / "code"
RAW = REPO / "data" / "input"
BUILD = Path(os.environ.get("WTNGD_BUILD", str(REPO / "build")))
INTERIM = BUILD / "interim"
PROCESSED = BUILD / "processed"
OUTPUT = BUILD / "output"
DOCS = REPO / "docs"
MANIFEST = ROOT / "manifest" / "dirs_reports.csv"
DOWNLOADS_LOG = ROOT / "manifest" / "downloads.csv"  # every download; a rerun adds nothing (files exist)
# steps 20 to 24 (4.0.0): built into build/; tests/test_reproduction.py compares them with data/derived and docs/
DERIVED = BUILD / "derived"
DOCS_BUILT = BUILD / "docs"
# data modules (5.0.0): built into build/modules/<name>/; the reproduction test compares them with data/modules/<name>/
MODULES = BUILD / "modules"
STORM_LISTING = RAW / "storm_pages" / "fcc_past_response_efforts_2026-11-27.txt"
# MCC.csv and coverage_history.csv only (the year files are not redistributed); EAGLEI_RAW_DIR overrides it
EAGLEI_RAW_DIR = Path(os.environ.get("EAGLEI_RAW_DIR", str(RAW / "eaglei")))
EAGLEI_EXTRACT = RAW / "eaglei" / "eaglei_extract.parquet"
# NOAA NCEI Storm Events details files (step 18, v3.2.0): not redistributed; download them and set NCEI_RAW_DIR
NCEI_RAW_DIR = Path(os.environ.get("NCEI_RAW_DIR", str(RAW / "ncei")))
BDC_COUNTS = RAW / "bdc" / "bdc_county_provider_counts.csv"
BDC_COUNTS_META = RAW / "bdc" / "bdc_county_provider_counts_meta.json"
for _d in (INTERIM, PROCESSED, OUTPUT, DERIVED, DOCS_BUILT, MODULES):
    _d.mkdir(parents=True, exist_ok=True)
'''


def public_config() -> str:
    s = (ROOT / "src" / "config.py").read_text(encoding="utf-8")
    start = s.index("\n\ndef census_api_key")
    return PUBLIC_CONFIG_PATHS + s[start:]


def copy_code(T: Path) -> None:
    c = T / "code"
    for p in sorted((ROOT / "src").glob("*.py")):
        if p.name == "config.py":
            write(c / "src" / "config.py", public_config())
        else:
            copy(p, c / "src" / p.name)
    hashes = []
    for p in sorted((ROOT / "manifest").iterdir()):
        if p.is_file():
            copy(p, c / "manifest" / p.name)
            hashes.append(f"{sha256(p)}  {p.name}")
    # step 2b rewrites some of these tables; the reproduction test checks they come out unchanged
    write(c / "manifest.sha256", "\n".join(hashes) + "\n")
    for p in sorted((ROOT / "tests").rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            copy(p, c / "tests" / p.relative_to(ROOT / "tests"))


# -------------------------------------------------------------------------------------------------- docs --
def plan_as_committed(T: Path) -> dict:
    blob = subprocess.run(["git", "-C", str(ROOT), "show", f"{PLAN_COMMIT}:{PLAN_FILE}"], capture_output=True,
                          check=True).stdout
    when = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%ad", "--date=iso-strict", PLAN_COMMIT],
                          capture_output=True, text=True, check=True).stdout.strip()
    blob_id = subprocess.run(["git", "-C", str(ROOT), "rev-parse", f"{PLAN_COMMIT}:{PLAN_FILE}"], capture_output=True,
                             text=True, check=True).stdout.strip()
    dest = T / "docs" / f"analysis_plan_as_committed_{PLAN_COMMIT}.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(blob)
    info = {"file": dest.name, "commit": PLAN_COMMIT, "committed": when, "git_blob": blob_id,
            "sha256": hashlib.sha256(blob).hexdigest(), "bytes": len(blob)}
    write(T / "docs" / "analysis_plan_as_committed.sha256",
          f"{info['sha256']}  {dest.name}\n")
    return info


def addendum_as_committed(T: Path) -> dict:
    """Addendum 4.x-1 as committed (v3.2.0), with its SHA-256, as for the original plan."""
    blob = subprocess.run(["git", "-C", str(ROOT), "show", f"{ADDENDUM_COMMIT}:{ADDENDUM_FILE}"],
                          capture_output=True, check=True).stdout
    when = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%ad", "--date=iso-strict", ADDENDUM_COMMIT],
                          capture_output=True, text=True, check=True).stdout.strip()
    dest = T / "docs" / f"analysis_plan_addendum_4x_as_committed_{ADDENDUM_COMMIT}.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(blob)
    info = {"file": dest.name, "commit": ADDENDUM_COMMIT, "committed": when,
            "sha256": hashlib.sha256(blob).hexdigest(), "bytes": len(blob)}
    write(T / "docs" / "analysis_plan_addendum_4x_as_committed.sha256", f"{info['sha256']}  {dest.name}\n")
    return info


def virginia_sentence(ready: pd.DataFrame) -> str:
    """Where the Virginia rows come from (Tim's addendum, 2026-11-28); every count from the panel."""
    sc = ready[ready.state == "Virginia"].drop_duplicates(["storm_key", "fips"])
    laura = ready[(ready.doc_id == "DOC-366524A1") & (ready.state == "Virginia")]
    one = sc[sc.n_reports_county == 1]
    if not (set(one.fips) == set(laura.fips) and len(one) == len(laura) and len(one) * 2 > len(sc)):
        raise SystemExit("DATASHEET.md: the Virginia sentence no longer matches the panel")
    return (f"- **Virginia rows.** {len(one)} of Virginia's {len(sc)} storm-counties come from one restored report, "
            "Laura's of 2020-08-29 (DOC-366524A1), the only Laura report that prints Virginia (the FCC added Virginia "
            "to Laura's reporting area on 2020-08-26, DA 20-962, and removed it on 2020-08-29, DA 20-988), so each is "
            "listed in a single report (`n_reports_county` = 1); a sensitivity without single-report storm-counties is "
            "in `docs/sensitivity_single_report_counties.csv`.")


def copy_docs(T: Path) -> None:
    for name in ("analysis_plan.md", "analysis_plan_addendum_v2.md", "decisions.md", "data_sources.md",
                 "literature.md", "update_procedure.md", "external_validation.md", "restructure_plan.md",
                 "analysis_plan_addendum_4x.md", "scoping_4x.md", "roadmap_modules.md", "dirs_activations.csv", "changes_4_0_0_results.csv",
                 "external_review_2026-11-27.zip", "sensitivity_single_report_counties.csv",
                 "manual_downloads_needed.csv", "scoping_earlier_years.md", "storm_inventory.csv", "STORM_COVERAGE.md",
                 "gap_audit_2026-11-28.md", "wireline_psap_spec.md", "wireline_psap_inventory.csv",
                 "extraction_agreement.csv"):
        copy(ROOT / "docs" / name, T / "docs" / name)
    # 5.0.0: the cable/wireline and PSAP module (steps 25 to 27), with the second extraction it is checked against
    for f in sorted((ROOT / "data" / "modules").rglob("*.csv")):
        copy(f, T / "data" / "modules" / f.relative_to(ROOT / "data" / "modules"))
    # Part A (2026-11-28): the citations log, at the path Tim gave (data/raw/ is ignored in the private project)
    copy(ROOT / "data" / "raw" / "why_citations_2026-11-28.csv", T / "data" / "raw" / "why_citations_2026-11-28.csv")
    # Part B (2026-11-28) and M12: the cause-quality checks and sensitivity tables, steps 20, 21 and 24
    for f in sorted((ROOT / "data" / "derived").glob("*.csv")):
        copy(f, T / "data" / "derived" / f.name)
    copy(ROOT / "examples" / "quickstart.ipynb", T / "examples" / "quickstart.ipynb")
    copy(ROOT / "ruff.toml", T / "ruff.toml")


def deviations_md(T: Path) -> None:
    step11 = importlib.import_module("11_build_page")
    text = (ROOT / "docs" / "decisions.md").read_text(encoding="utf-8")
    lines = ["# Deviations from the analysis plan", "",
             "Generated by `code/src/14_data_repo.py` from `docs/decisions.md`: every entry marked DEVIATION, then every "
             "entry marked CORRECTION, in the log's order and wording. The full log is `docs/decisions.md`.", "",
             "## Deviations", "", "| Date | Deviation | Reason |", "|---|---|---|"]
    lines += [f"| {d} | {w} | {y} |" for d, w, y in step11.deviations(text)]
    lines += ["", "## Corrections", "", "With, since 3.2.1, the entries a correction refers to (\"the entry ... above\").",
              "", "| Date | Correction | Reason |", "|---|---|---|"]
    lines += [f"| {d} | {w} | {y} |" for _, d, w, y in step11.audit_rows(text, "corrections")]
    write(T / "DEVIATIONS.md", "\n".join(lines) + "\n")


# --------------------------------------------------------------------------------------------- data package --
def schema(fields, primary_key, missing=("",)) -> dict:
    out = []
    for name, typ, desc, unit, limit in fields:
        f = {"name": name, "type": typ, "description": desc}
        if unit:
            f["unit"] = unit
        if limit:
            f["limitations"] = limit
        if typ == "string" and name == "fips":
            f["constraints"] = {"pattern": "^[0-9]{5}$", "required": True}
        if name == "eaglei_pct_out":  # 4.0.0: null unless eaglei_mcc_flag is ok
            f["constraints"] = {"minimum": 0, "maximum": 100}
        if typ == "boolean":
            f["trueValues"], f["falseValues"] = ["True"], ["False"]
        if typ == "datetime":
            f["format"] = "any"
        out.append(f)
    return {"fields": out, "primaryKey": primary_key, "missingValues": list(missing)}


CONTEXT_NOTE = ("Exploratory (addendum 4.x-1, v3.2.0): a descriptive context table; no published result reads it, "
                "and no association with cell outages has been computed.")
CABLE_FIELDS = [
    ("storm_key", "string", "NHC ID and DIRS activation date (the manifest row's storm).", "", ""),
    ("nhc_id", "string", "National Hurricane Center storm ID.", "", ""),
    ("storm", "string", "Storm name.", "", ""),
    ("doc_id", "string", "FCC EDOCS document ID of the report.", "", ""),
    ("report_date", "date", "Report date.", "", ""),
    ("area", "string", "What the figure covers: 'disaster area' (the whole reporting area, or a sentence naming "
     "several states), a state's postal code (a state row, or a sentence naming one state), or 'none printed'.", "",
     "The FCC's area changes during a storm; compare figures only within one area."),
    ("subscribers_out", "integer", "Cable and wireline subscribers out of service, as printed.", "subscribers",
     "Blank where the report prints 'None' or no figure. Subscribers, not people or premises; not allocated to "
     "counties. No total is added up from state rows."),
    ("printed", "string", "The figure as printed in the report.", "", ""),
    ("form", "string", "How it is printed: sentence, code table (the module's state table), name list (state names "
     "on one line, figures on the next) or colon list ('State: N'; both the module's state list), or none (no figure; "
     "area 'none printed').", "", ""),
    ("source", "string", "pdf: since 5.0.0 every figure is the module's reading of the report PDF (until 4.0.1, txt or "
     "pdf: which file step 17 read).", "", ""),
    ("previous_day_printed", "integer", "The previous-day figure the report prints ('up/down from N yesterday').",
     "subscribers", "Only where printed."),
    ("previous_report_value", "integer", "The previous report's figure for the same storm and area.", "subscribers", ""),
    ("previous_day_check", "string", "match, mismatch or 'no previous figure for this area' (blank where no "
     "previous-day figure is printed).", "", "A mismatch is flagged, never corrected."),
    ("from_excluded_report", "boolean", "The report is excluded from the cell-site panel (its cable figure is kept).",
     "", ""),
]
FEMA_IA_FIELDS = [
    ("storm_key", "string", "NHC ID and DIRS activation date.", "", ""),
    ("storm", "string", "Storm name.", "", ""),
    ("fips", "string", "County FIPS code.", "", ""),
    ("ia_declared", "boolean", "Individual Assistance or IHP declared for the county under the storm's declarations "
     "(iaProgramDeclared or ihProgramDeclared).", "", ""),
    ("fema_disasters_ia", "string", "The major-disaster numbers summed over ('; '-separated).", "", ""),
    ("ihp_valid_registrations", "integer", "RI-IHP v2 totalValidRegistrations.", "registrations",
     "Blank where no IA was declared; 0 where declared with no record. Applicants' damaged-dwelling counties as "
     "OpenFEMA gives them; tribal-area and statewide rows are not in any county (context/fema_ia_set_aside.csv)."),
    ("ihp_referrals", "integer", "RI-IHP v2 ihpReferrals.", "registrations", "As above."),
    ("ihp_eligible", "integer", "RI-IHP v2 ihpEligible.", "registrations", "As above."),
    ("renters_valid_registrations", "integer", "Housing Assistance Renters v2 validRegistrations.", "registrations",
     "As above."),
    ("renters_inspected", "integer", "Housing Assistance Renters v2 totalInspected.", "registrations", "As above."),
    ("renters_approved", "integer", "Housing Assistance Renters v2 approvedForFemaAssistance.", "registrations",
     "As above."),
    ("ihp_amount_usd", "number", "RI-IHP v2 ihpAmount.", "US dollars (nominal)", "As above. Not adjusted for inflation."),
]
FEMA_ASIDE_FIELDS = [
    ("dataset", "string", "OpenFEMA dataset.", "", ""),
    ("disasterNumber", "integer", "FEMA disaster number.", "", ""),
    ("state", "string", "State as OpenFEMA gives it.", "", ""),
    ("county", "string", "County or area name as OpenFEMA gives it.", "", ""),
    ("set_aside", "string", "Why the rows are not in the county table: outside the disaster's states, statewide, or "
     "tribal area (spans counties; no single county is assigned).", "", ""),
    ("valid_registrations", "integer", "Valid registrations in those rows.", "registrations", ""),
]
HAZARD_FIELDS = [
    ("storm_key", "string", "NHC ID and DIRS activation date.", "", ""),
    ("storm", "string", "Storm name.", "", ""),
    ("fips", "string", "County FIPS code.", "", ""),
    ("surge_flag", "boolean", "Any NCEI Storm Surge/Tide event in the county in the storm's window.", "", ""),
    ("flood_flag", "boolean", "Any Flood or Flash Flood event.", "", ""),
    ("wind_flag", "boolean", "Any Hurricane (Typhoon), Tropical Storm or High Wind event.", "", ""),
    ("damage_property_usd", "integer", "Property damage of the county (C) events.", "US dollars (nominal)",
     "County events only; zone events' damage is in the zone columns."),
    ("damage_crops_usd", "integer", "Crop damage of the county (C) events.", "US dollars (nominal)",
     "County events only."),
    ("zone_damage_property_usd_unallocated", "integer", "Property damage of the zone (Z) events that cover the county: "
     "each event's whole figure, not divided among the zone's counties.", "US dollars (nominal)",
     "NEVER sum across counties: the same dollars appear in every county of the zone (see zone_n_counties)."),
    ("zone_damage_crops_usd_unallocated", "integer", "Crop damage of the zone events that cover the county, "
     "undivided.", "US dollars (nominal)", "NEVER sum across counties."),
    ("zone_n_counties", "integer", "Counties covered by those zone events (from bp16ap26.dbx).", "counties",
     "1 means the zone figures belong to this county alone; more means they are shared."),
    ("n_events", "integer", "NCEI events used.", "events", ""),
    ("ncei_episode_ids", "string", "NCEI episode IDs used ('; '-separated).", "", ""),
]
HAZARD_SUMMARY_FIELDS = [
    ("storm_key", "string", "NHC ID and DIRS activation date.", "", ""),
    ("storm", "string", "Storm name.", "", ""),
    ("window_start", "date", "DIRS activation date minus 2 days.", "", ""),
    ("window_end", "date", "Last report plus 2 days.", "", ""),
    ("events_used", "integer", "NCEI events matched to the storm's panel counties.", "events", ""),
    ("zone_events_unmapped", "integer", "Zone events in the storm's states whose zone is not in bp16ap26.dbx.",
     "events", ""),
    ("zone_events_name_differs", "integer", "Zone events set aside because their NCEI zone name names none of the "
     "counties bp16ap26.dbx gives the zone (renumbered zones, place-named zones, misspellings).", "events", ""),
]


def hazard_set_aside() -> int:
    return int(pd.read_csv(OUTPUT / "hazard_ncei_storm_summary.csv").zone_events_name_differs.sum())


def context_resources() -> list:
    def res(name, path, title, desc, fields, key):
        return {"name": name, "path": f"data/analysis/context/{path}", "profile": "tabular-data-resource",
                "format": "csv", "mediatype": "text/csv", "encoding": "utf-8", "title": title,
                "description": f"{desc} {CONTEXT_NOTE}", "schema": schema(fields, key)}
    return [
        res("dirs_cable_wireline", "dirs_cable_wireline.csv", "Cable and wireline subscribers out, per DIRS report",
            "One row per report and area, from the reports' Cable Systems and Wireline section, with the "
            "previous-day check. Kept for continuity: since 5.0.0 code/src/17_cable_wireline.py builds it from the main "
            "table, data/modules/wireline_psap/cable_wireline.csv (the module's checked extraction, which also has "
            "at_least), with the same rows and figures; until 4.0.1 step 17 read the reports itself and missed three "
            "reports' figures and 16 previous-day figures (corrected in 5.0.0; ERRATA.md). results.json chapter_3 "
            "cable_wireline_subs_out_at_peak reads it where a peak report prints the figure by state only.", CABLE_FIELDS,
            ["storm_key", "doc_id", "area", "form"]),
        res("fema_ia_county_storm", "fema_ia_county_storm.csv", "FEMA Individual Assistance by storm and county",
            "One row per storm and panel county, from OpenFEMA RI-IHP v2 and Housing Assistance Renters v2. "
            "This product uses the Federal Emergency Management Agency's OpenFEMA API, but is not endorsed by FEMA. "
            "Built by code/src/16_fema_ia.py.", FEMA_IA_FIELDS, ["storm_key", "fips"]),
        res("fema_ia_set_aside", "fema_ia_set_aside.csv", "OpenFEMA rows not placed in a county",
            "Counted here instead of the county table. Built by code/src/16_fema_ia.py.", FEMA_ASIDE_FIELDS,
            ["dataset", "disasterNumber", "state", "county"]),
        res("hazard_ncei_county_storm", "hazard_ncei_county_storm.csv", "NCEI Storm Events hazard by storm and county",
            "One row per storm and panel county: surge, flood and wind flags and damage from NOAA NCEI Storm Events "
            "(details files c20261119; zones mapped with NWS bp16ap26.dbx). The NCEI files are not redistributed. "
            "Built by code/src/18_hazard_ncei.py.", HAZARD_FIELDS, ["storm_key", "fips"]),
        res("hazard_ncei_storm_summary", "hazard_ncei_storm_summary.csv", "NCEI matching summary by storm",
            "Window, events used and zone events not mapped. Built by code/src/18_hazard_ncei.py.",
            HAZARD_SUMMARY_FIELDS, ["storm_key"]),
    ]


V = "validation"
VALIDATION_FIELDS = {  # 4.0.0 (Tim's item 12): every validation table documented
    "validation_dirs": ("Validation of every report in scope", "One row per report: its status, what confirmed its rows "
                        "and every failure and flag. Written by code/src/04_validate_dirs.py.", ["doc_id"], [
        ("doc_id", "string", "FCC EDOCS document ID of the report.", "", ""),
        ("storm", "string", "Storm of the report, as in the manifest (Ida for the reports Ida and Nicholas share).",
         "", "Added in 4.0.0."),
        ("status", "string", "ok, flagged, known_fcc_inconsistency, excluded or fail (fail stops the build).", "", ""),
        ("n_rows", "integer", "County rows parsed.", "rows", ""),
        ("second_reading", "string", "What confirmed every row: pdf_plain_text (the PDF's plain text, independent of "
         "the parse, which used the .txt or the PDF's table cells), or, where the parse itself used plain PDF text, "
         "txt, pdfium (PDFium's text) or pdf_cells (both pdfplumber readings), joined by \"and\".", "",
         "Added in 4.0.0."),
        ("fcc_multiple_causes_note", "boolean", "The report prints the FCC's note that a site can be out for more than "
         "one cause.", "", ""),
        ("computed_pct_out", "number", "Sites out over sites served, from the county rows.", "percent", ""),
        ("stated_pct_out", "number", "The report's printed headline share of sites out.", "percent",
         "Blank where none is printed."),
        ("pct_out_used", "number", "The share used: always computed from the rows.", "percent", ""),
        ("sites_unattributed", "integer", "Sum over rows of sites out with no cause given.", "cell sites",
         "Blank where the report prints no causes."),
        ("sites_overattributed", "integer", "Sum over rows of causes in excess of sites out.", "cell sites",
         "Blank where the report prints no causes."),
        ("failures", "string", "Why the report fails, if it does; ';'-separated.", "", ""),
        ("flag_reasons", "string", "Known FCC inconsistencies and flags; ';'-separated.", "", "")]),
    "validation_summary": ("Cause attribution by report (the table the page cites)", "One row per report: county rows "
                           "and how their causes compare with sites out. n/a where the report prints no causes. "
                           "Column names without spaces since 4.0.0.", ["report"], [
        ("report", "string", "Storm, date and DOC ID.", "", ""),
        ("rows", "integer", "County rows.", "rows", ""),
        ("rows_causes_exact", "integer", "Rows whose causes sum to sites out.", "rows", "n/a: no causes printed."),
        ("rows_causes_short_by_1", "integer", "Rows whose causes fall short of sites out by 1.", "rows", ""),
        ("rows_causes_short_by_more", "integer", "Rows whose causes fall short by more than 1.", "rows", ""),
        ("rows_causes_exceed_out", "integer", "Rows whose causes exceed sites out.", "rows", ""),
        ("sites_with_no_cause", "string", "Sites out with no cause, \"N of M\" sites out.", "", "")]),
    "excluded_reports": ("Excluded reports", "manifest/excluded_reports.csv with each report's status and failures "
                         "(empty in 4.0.0: every report in scope passes).", ["doc_id"], [
        ("doc_id", "string", "FCC EDOCS document ID.", "", ""), ("storm_name", "string", "Storm.", "", ""),
        ("report_date", "date", "Report date.", "", ""), ("reason", "string", "Why it is excluded.", "", ""),
        ("decided_on", "date", "When the exclusion was decided.", "", ""),
        ("status", "string", "Its validation status.", "", ""), ("failures", "string", "Its failures.", "", "")]),
    "area_status_counts": ("County rows by area status, per report", "Counts of each report's rows inside the storm's "
                           "notice area, inside under a spelling variant, outside it, or in the table but not the "
                           "report's list.", ["doc_id"], [
        ("doc_id", "string", "FCC EDOCS document ID.", "", ""),
        ("inside", "integer", "Rows inside the notice area.", "rows", ""),
        ("inside_spelling_variant", "integer", "Rows inside under a checked spelling variant.", "rows", ""),
        ("outside_notice_area", "integer", "Rows outside the notice area (kept, flagged).", "rows", ""),
        ("table_not_in_list", "integer", "Rows in the table but not the report's county list.", "rows", ""),
        ("confirmed_by_second_reading", "boolean", "Every row confirmed by the second reading.", "", "")]),
}
EXTERNAL_COMMON = [("id", "string", "Figure ID.", "", ""), ("where", "string", "Page and paragraph in the source.", "", ""),
                   ("status", "string", "match, consistent, differs, or shown, not scored.", "", ""),
                   ("explanation", "string", "Why a figure differs, where it does.", "", "")]
EXTERNAL_FIELDS = {
    "external_validation_fcc_2017": ("External check: the FCC's 2017 season report", ["id"], [
        "id", "storm", "where", "fcc_text", "report_date", "doc_id", "area", "county", "measure", "fcc_value", "ours",
        "ours_detail", "printed_in_report", "source", "status", "explanation"]),
    "external_validation_fcc_michael": ("External check: the FCC's Hurricane Michael report", ["id"], [
        "id", "where", "fcc_text", "report_date", "doc_id", "area", "county", "measure", "fcc_value", "ours",
        "ours_detail", "status", "explanation"]),
    "external_validation_olukola": ("External check: Olukola et al. (2026), Helene", ["id"], [
        "id", "storm", "figure", "where", "theirs", "ours", "status", "explanation"]),
    "external_validation_fcc_21_99": ("External check: FCC 21-99 on Ida", ["id"], [
        "id", "where", "fcc_text", "doc_id", "report_date", "state", "measure", "fcc_value", "ours", "ours_detail",
        "status", "explanation"]),
}
EXTERNAL_WORDS = {"storm": "Storm.", "fcc_text": "The source's figure, as printed.", "report_date": "Matching DIRS "
                  "report date.", "doc_id": "Matching DIRS report.", "area": "State or area (';'-separated).",
                  "county": "County, where the figure is for one.", "measure": "How the figure is tested.",
                  "fcc_value": "The source's value (text: some are ranges or words).", "ours": "Our value.",
                  "ours_detail": "Our counts behind the value.", "printed_in_report": "What the daily report prints.",
                  "source": "Where our value comes from.", "figure": "What is compared.",
                  "theirs": "Their value.", "state": "State."}


def validation_resources() -> list:
    def res(name, title, desc, key, fields, missing=("",)):
        return {"name": name, "path": f"data/analysis/{V}/{name}.csv", "profile": "tabular-data-resource",
                "format": "csv", "mediatype": "text/csv", "encoding": "utf-8", "title": title, "description": desc,
                "schema": schema(fields, key, missing)}
    out = [res(n, t, d, k, f, ("", "n/a") if n == "validation_summary" else ("",))
           for n, (t, d, k, f) in VALIDATION_FIELDS.items()]
    common = {f[0]: f for f in EXTERNAL_COMMON}
    for n, (title, key, cols) in EXTERNAL_FIELDS.items():
        fields = [common[c] if c in common else (c, "date" if c == "report_date" else "string", EXTERNAL_WORDS[c], "", "")
                  for c in cols]
        out.append(res(n, title, "One row per figure the source gives in its text; see docs/external_validation.md. "
                       "Values are text, since some figures are ranges or words.", key, fields))
    return out


# M3 (review, 2026-11-28): every 4.0.0 table outside data/analysis gets a resource and a codebook section
DERIVED_RESOURCES = {
    "data/derived/cause_carryover_check.csv": (
        "Cause carry-over check", "Counties listed in both storms of a pair (Laura then Delta, Sally then Zeta, Helene "
        "then Milton): the earlier storm's last report listing the county against the later storm's first. Written by "
        "code/src/21_cause_quality_check.py. Descriptive; no causal claim."),
    "data/derived/cause_quality_flags.csv": (
        "Cause-coding flags by storm and state", "anomalous or ok, with the reason; code/src/21_cause_quality_check.py."),
    "data/derived/cause_shares_sensitivity.csv": (
        "Pooled cause shares with and without Delta and Zeta", "Chapter 5's pooled shares (percent of site-reports), "
        "reproduced, then without the two flagged storms; code/src/21_cause_quality_check.py."),
    "data/derived/delta_zeta_pdf_check.csv": (
        "Delta and Zeta county rows read again from the PDFs", "Every county row of DOC-367454A1 and DOC-367895A1 "
        "re-read with poppler's pdftotext and compared with the panel; code/src/21_cause_quality_check.py (needs "
        "pdftotext)."),
    "data/derived/external_headline_check.csv": (
        "Our numbers against figures the FCC states in text", "One row per figure; match y, n or partial, each mismatch "
        "explained; code/src/24_external_headline_check.py."),
    "data/derived/sensitivity_helene_milton_overlap.csv": (
        "Sensitivity display without the Helene-Milton overlap counties", "The plan's display, run late (M12, "
        "2026-11-28): chapters 3, 4, 7 and 8 with and without the counties listed in both storms' reports; "
        "code/src/20_overlap_sensitivity.py. Values are text (some are intervals or 'no median')."),
    "data/raw/why_citations_2026-11-28.csv": (
        "Citations log for the page's 'Why this happens' layer", "One row per claim: the source, the quote that "
        "supports it and its status. The quotations are the sources' own words and are not covered by this dataset's "
        "licence."),
    "docs/storm_inventory.csv": (
        "Storm coverage inventory", "Every DIRS activation listed by the FCC or in the stored files, with its status; "
        "code/src/23_storm_inventory.py."),
    "docs/dirs_activations.csv": (
        "DIRS activations read from the FCC's storm pages", "Written by code/src/19_activations.py from the stored "
        "pages; an input to step 23."),
    "docs/sensitivity_single_report_counties.csv": (
        "Sensitivity display: storm-counties listed in a single report", "code/src/22_single_report_sensitivity.py. "
        "Values are text (some are intervals)."),
    "docs/changes_4_0_0_results.csv": (
        "Every results.json value that changed in 4.0.0", "One row per changed value, before and after."),
    "docs/manual_downloads_needed.csv": (
        "Documents to be downloaded by hand", "Requests refused or not made under the access rules, by part."),
}


# M8 (review, 2026-11-28): the same sentence in the DATASHEET and the README
# 5.0.0 (Part B): the cable/wireline and PSAP module. Every field described, so the codebook explains each one.
_W = "data/modules/wireline_psap"
_REPORT = {"doc_id": "The FCC report's document ID (EDOCS), as in code/manifest/dirs_reports.csv.",
           "storm": "Storm name, as in the manifest.", "report_date": "The report's date (YYYY-MM-DD), as in the manifest."}
_CABLE = {**_REPORT,
          "geography": "As printed: 'disaster area' (a figure for the whole reporting area, or for several named states "
                       "together), a two-letter state code (a state table row, a state list item, or a sentence naming "
                       "one state), or 'none printed' (the section prints no figure).",
          "states_named": "For a 'disaster area' figure whose sentence names several states, their codes joined with "
                          "';'; else empty.",
          "subscribers_out": "Cable and wireline subscribers out of service, as printed (commas removed). Empty where "
                             "the report prints 'None' or no figure. Subscribers out as reported in aggregate; not "
                             "attributable to any provider; never allocated to counties.",
          "printed": "The figure exactly as printed (for example '7,184,909' or 'None').",
          "at_least": "y if printed as 'at least N' (2017 reports), a lower bound; else n.",
          "form": "sentence, state table, state list or statement only (no figure).",
          "previous_day_printed": "The previous day's figure the report prints for this geography ('down from N "
                                  "yesterday'); empty if none. Checked in checks.csv, never corrected.",
          "shared_report": "Empty unless the report is shared by two storms (Ida and Nicholas, from 2021-09-15): then "
                           "which storm the figure is given to and why, by the cell-site rule (a state whose every "
                           "county in the report is one storm's goes to that storm; otherwise it stays with the "
                           "report's own storm, covering both, and is not split)."}
_PSAP = {**_REPORT,
         "geography": "A two-letter state code where the report gives the state (a heading, 'in Louisiana', or a state "
                      "after every PSAP named; PR and VI for Puerto Rico and the U.S. Virgin Islands), else 'disaster "
                      "area'.",
         "status": "The printed status, mapped to: down; rerouted with location; rerouted without location; rerouted, "
                   "location not stated; operational without location; operational without location or number; "
                   "operational with location; and, for statements that none are affected, down, rerouted (any) or "
                   "affected (any) with psaps 0. Location means automatic location information (ALI).",
         "psaps": "PSAPs (911 call centres) in this status: the printed count where one is printed for this row, else "
                  "the number of PSAPs named; 0 for a statement that there are none.",
         "count_basis": "printed (a count printed for this row), named (counted from the names listed) or none "
                        "statement.",
         "psaps_named": "The PSAPs named for this row, as printed, joined with '; ' (public agencies; no provider is "
                        "named).",
         "previous_day_printed": "The previous day's count printed for this row; empty if none.",
         "note": "partially re-routed, a secondary PSAP, evacuated, or a reroute in place before the storm, as printed."}
_TOTALS = {**_REPORT,
           "geography": "As in psap_status.csv; 'disaster area' for a total over every state the report covers.",
           "scope": "What the total counts: affected (any) for 'a total of N PSAPs affected', rerouted (any) for 'N "
                    "PSAPs in <state> have their 911 calls rerouted', or one status, for a count printed for several "
                    "states at once.",
           "printed_total": "The total as printed (number words converted).",
           "previous_day_printed": "The previous day's total as printed ('same as yesterday' gives the same number; "
                                   "'up from none yesterday' gives 0); empty if none."}
MODULE_RESOURCES = {
    f"{_W}/cable_wireline.csv": (
        "Cable and wireline subscribers out of service, per report", "One row per report and geography as printed in "
        "the reports' 'Cable Systems and Wireline (Combined)' section, read from the PDFs by "
        "code/src/25_wireline_psap.py. Subscribers out as reported in aggregate; not attributable to any provider; no "
        "county figures exist and none is estimated. The main cable/wireline table: since 5.0.0 "
        "data/analysis/context/dirs_cable_wireline.csv is built from it by step 17 and kept for continuity.",
        _CABLE),
    f"{_W}/psap_status.csv": (
        "PSAPs (911 call centres) by status, per report", "One row per report, geography and status as printed in the "
        "reports' '911 Services' section; code/src/25_wireline_psap.py. A PSAP the reports never name is not "
        "'unaffected': PSAP status comes from 911 service providers' filings and the FCC's contacts with state 911 "
        "administrators and PSAPs.", _PSAP),
    f"{_W}/dirs_footprint_changes.csv": (
        "Counties added and dropped between consecutive reports", "Per storm (keyed as the panel keys it, so the shared "
        "Ida and Nicholas reports give each storm its own counties), each county that a report adds to or drops from "
        "the previous report's county table, with both reports' dates and documents; code/src/29_footprint_eaglei.py. "
        "A dropped county is censored, not recovered.",
        {"storm_key": "NHC ID and DIRS activation date.", "storm": "Storm name.",
         "previous_doc_id": "The earlier report's FCC document ID.", "previous_report_date": "Its date.",
         "doc_id": "The later report's FCC document ID: the source of the change.", "report_date": "Its date.",
         "change": "added (in this report, not the previous one) or dropped (the reverse).",
         "state": "State.", "county": "County as printed.", "fips": "5-digit county FIPS code."}),
    f"{_W}/eaglei_matched_to_dirs_area.csv": (
        "EAGLE-I customers out over each report's counties", "One row per report and storm: EAGLE-I customers (meters) "
        "out summed over exactly that report's counties of the storm at its as-of time, zero-filled first (EAGLE-I omits "
        "zero rows; a county with EAGLE-I records but none within 30 minutes counts 0), with the counties that have no "
        "EAGLE-I coverage counted and listed, never filled; code/src/29_footprint_eaglei.py. No EAGLE-I release covers "
        "2026, so Isaias has no sum.",
        {"storm_key": "NHC ID and DIRS activation date.", "storm": "Storm name.", "doc_id": "FCC document ID.",
         "report_date": "Report date.", "as_of_utc": "The report's as-of time (UTC), as matched by step 6.",
         "counties": "Counties in the report's cell-site table for this storm.",
         "counties_matched": "Counties with an EAGLE-I record within 30 minutes of the as-of time.",
         "counties_zero_filled": "Counties with EAGLE-I records but none within 30 minutes, counted as 0.",
         "counties_no_coverage": "Counties EAGLE-I does not cover (or no release), left out of the sum.",
         "counties_low_coverage": "Counties whose state's EAGLE-I coverage is low or unknown (step 6's flag).",
         "customers_out": "EAGLE-I customers out, summed over the matched and zero-filled counties; empty with no "
                          "release.",
         "eaglei_release": "True if an EAGLE-I release covers the report's year.",
         "no_coverage_fips": "The FIPS codes of the counties left out, joined with '; '.",
         "area_includes_out_of_scope": "The report's area includes places outside the ten study states.",
         "report_shared_by_storms": "The report is one of the FCC's combined reports for two storms."}),
    f"{_W}/psap_printed_totals.csv": (
        "PSAP totals as printed", "Every printed PSAP total the rows can be checked against (checks.csv); "
        "code/src/25_wireline_psap.py.", _TOTALS),
    f"{_W}/unparsed.csv": (
        "911 sentences not read", "Sentences of the 911 section that the extraction rules do not read (a status no "
        "category fits, or a sentence that changes an earlier one); left out of psap_status.csv, never guessed.",
        {**_REPORT, "section": "911 (the section the sentence is in).", "sentence": "The sentence as printed."}),
    f"{_W}/second_extraction_comparison.csv": (
        "First extraction against the second, field by field", "Step 25's rows against step 26's "
        "(code/src/26_wireline_psap_second.py: written separately from the same spec, docs/wireline_psap_spec.md, "
        "reading the PDFs with a different library); code/src/27_wireline_psap_check.py.",
        {"table": "Which module table.", "doc_id": _REPORT["doc_id"], "key": "The row's key within the report "
         "(geography and status, form or scope).", "field": "The field compared, or (row) for a row in one "
         "extraction only.", "first": "Step 25's value.", "second": "Step 26's value.",
         "result": "match, differs, first only or second only."}),
    f"{_W}/checks.csv": (
        "Checks against printed figures", "Each cable previous-day figure against the previous report; each printed "
        "PSAP total against its rows; each printed PSAP count against the names listed; each total's previous-day "
        "figure against the previous report; code/src/27_wireline_psap_check.py.",
        {"check": "Which check.", "doc_id": _REPORT["doc_id"], "storm": _REPORT["storm"],
         "report_date": _REPORT["report_date"], "key": "The geography (and status or scope) checked.",
         "printed": "The figure as printed.", "found": "What the module's rows give.",
         "result": "match, differs, or no earlier figure to check against."}),
    f"{_W}/fcc_inconsistencies.csv": (
        "Checks that differ, with what reading the report found", "Every row of checks.csv that differs: an FCC "
        "inconsistency, logged and never corrected, or a sentence the rules do not read; "
        "code/src/27_wireline_psap_check.py.",
        {"check": "As in checks.csv.", "doc_id": _REPORT["doc_id"], "storm": _REPORT["storm"],
         "report_date": _REPORT["report_date"], "key": "As in checks.csv.", "printed": "As in checks.csv.",
         "found": "As in checks.csv.", "result": "differs.", "reading": "What reading the report found."}),
    f"{_W}/external_check.csv": (
        "The module against figures the FCC states in text", "Each FCC narrative figure on cable/wireline subscribers "
        "or PSAPs that the project already holds (the 2017 season report, DOC-353805A1), against the module; "
        "code/src/27_wireline_psap_check.py.",
        {"id": "Figure ID.", "source": "The FCC document and page.", "fcc_text": "The FCC's words.",
         "fcc_value": "The FCC's figure.", "module": "What the module gives, and from which report.",
         "match": "y, n or partial.", "explanation": "Why they differ, where they do."}),
    **{f"{_W}/second_extraction/{n}": (
        f"Second extraction: {n}", "The module's second extraction (code/src/26_wireline_psap_second.py), coded "
        "separately from the same spec (docs/wireline_psap_spec.md, which defines every column) and reading the PDFs "
        "with a different library; compared with the first in second_extraction_comparison.csv. The first "
        "extraction's tables are the module's published values.")
       for n in ("cable_wireline.csv", "psap_status.csv", "psap_printed_totals.csv", "unparsed.csv")},
    "docs/wireline_psap_inventory.csv": (
        "What each report prints on cable/wireline and PSAPs", "One row per in-scope report: whether its cable/wireline "
        "section prints a figure and at what geography (never by county), whether its 911 section prints PSAP status "
        "and in what form, the totals it prints, and the layout notes the parser needs; "
        "code/src/25_wireline_psap.py.",
        {"doc_id": _REPORT["doc_id"], "storm": _REPORT["storm"], "nhc_id": "The storm's NHC ID.",
         "report_date": _REPORT["report_date"], "cable_printed": "y if a cable/wireline figure is printed.",
         "cable_geography": "total, state, total and state, or none.", "cable_form": "The printed forms.",
         "cable_total_printed": "Each sentence figure as printed, with its geography.",
         "psap_printed": "y if the report prints PSAP status.",
         "psap_form": "counts by status, names by status, printed total, or none-affected statements only.",
         "psap_geography": "The geographies the PSAP status is printed for.",
         "psap_totals_printed": "The printed totals, with geography and scope.",
         "layout_notes": "What the parser needs to know about this report's layout.",
         "as_of_time": "The time of the report's 'as of' line, as printed ('not printed' if there is none).",
         "as_of_zone": "The time zone printed with it (EDT, EST), or 'not printed'.",
         "cause_columns": "Where sites out by cause are printed: county rows (cause columns in the county tables), "
                          "state total only, or none.",
         "backup_column": "The states whose county table has a 'Cell Sites Up but On Back-up Power' column, or none.",
         "cable_wording": "How the cable/wireline section defines its figure: R1 'users who get service from cable "
                          "system or wireline providers', R2 'may include the loss of telephone, television, and/or "
                          "Internet services', R3 'This includes the loss of ...', or none.",
         "broadcast_printed": "The Broadcast section's station counts as printed (its sentences, spaces normalised, "
                              "without the lists of station call signs)."}),
}


PROVIDERS_SENTENCE = ("The derived and analysis files (`data/analysis/`, `data/derived/`, the panel and "
                      "`datapackage.json`) name no providers. The FCC source documents in `data/input/` are "
                      "redistributed unmodified as public-domain government works; some of them name providers, and "
                      "nothing derived from them carries those names.")


def unread_activations() -> str:
    """M7: the activations in the inventory whose pages were not read, so their reporting areas are unconfirmed."""
    inv = pd.read_csv(ROOT / "docs" / "storm_inventory.csv", dtype=str, keep_default_na=False)
    # Atlantic: the storm's name and year are in NHC's HURDAT2 (the Atlantic best-track file, in data/input/nhc)
    hurdat = (RAW / "nhc" / NHC_FILES[0]).read_text(encoding="utf-8")
    atlantic = {(m[2].strip().upper(), m[1]) for m in re.finditer(r"^AL\d\d(\d{4}),\s*([A-Z -]+),", hurdat, re.M)}
    x = inv[(inv.status == "pending manual download") & (inv.in_region == "unknown")
            & inv.year.astype(int).between(2017, 2026)]
    x = x[[(e.split()[-1].upper(), y) in atlantic for e, y in zip(x.event, x.year)]]
    names = [f"{e.event.replace('Hurricane ', '').replace('Tropical Storm ', '')} {e.year}" for e in x.itertuples()]
    if not names:
        return ""
    return (f"{len(names)} Atlantic activations in 2017-2026 ({_and_list(names)}) have not been read, so their "
            "reporting areas are unconfirmed (`docs/storm_inventory.csv`).")


def _infer_type(s: pd.Series) -> str:
    v = s[s != ""]
    if len(v) and v.str.fullmatch(r"-?\d+").all():
        return "integer"
    if len(v) and v.str.fullmatch(r"-?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?").all():
        return "number"
    return "string"


def derived_resources(T: Path) -> list:
    out = []
    for path, (title, desc, *described) in {**DERIVED_RESOURCES, **MODULE_RESOURCES}.items():
        d = pd.read_csv(T / path, dtype=str, keep_default_na=False)
        about = described[0] if described else {}  # 5.0.0: the module's tables describe every field
        if about and set(about) != set(d.columns):
            raise SystemExit(f"{path}: field descriptions {sorted(about)} do not match the columns {list(d.columns)}")
        fields = [(c, _infer_type(d[c]), about.get(c, "See the resource description."), "", "") for c in d.columns]
        # a module's files are named by their path under data/modules/ (the second extraction repeats the file names)
        name = (path[len("data/modules/"):-len(".csv")].replace("/", "_") if path.startswith("data/modules/")
                else Path(path).stem).lower().replace("-", "_")
        out.append({"name": name, "path": path, "profile": "tabular-data-resource",
                    "format": "csv", "mediatype": "text/csv", "encoding": "utf-8", "title": title,
                    "description": desc, "schema": {k: v for k, v in schema(fields, []).items() if k != "primaryKey"}})
    return out


def report_counts() -> tuple[list, int, int]:
    """(rows of the reconciliation table, sum of storms.csv n_reports, reports used): manifest to reports used."""
    m = pd.read_csv(MANIFEST_CSV, dtype=str, keep_default_na=False)
    v = pd.read_csv(OUTPUT / "validation_dirs.csv", dtype=str, keep_default_na=False)
    used = pd.read_csv(PROCESSED / "dirs_county_day.csv", usecols=["doc_id"], dtype=str).doc_id.unique()
    storms = pd.read_csv(PROCESSED / "storms.csv", dtype=str, keep_default_na=False)
    oos = m[m.status == "out_of_scope"]
    excluded = v[v.status == "excluded"]
    outside = sorted(set(v.doc_id) - set(excluded.doc_id) - set(used))
    out_rows = m.set_index("doc_id").loc[outside]
    if len(m) - len(oos) != len(v) or len(v) - len(excluded) - len(outside) != len(used):
        raise SystemExit("report counts do not reconcile")
    rows = [("In the manifest (`code/manifest/dirs_reports.csv`)", len(m), "every FCC report listed from the FCC's "
             "storm pages (Nicholas's rows are in two of Ida's reports)"),
            ("Out of scope", len(oos), "; ".join(f"{r.storm_name} {r.report_date} ({r.doc_id})" for r in
                                                 oos.itertuples()) + ": outside the study area (Puerto Rico; "
             "Dorian's also the U.S. Virgin Islands); not parsed"),
            ("Validated (step 4)", len(v), "parsed and checked"),
            ("Excluded", len(excluded), "; ".join(f"{r.doc_id}" for r in excluded.itertuples()) or "none"),
            ("Outside the study states", len(outside), "; ".join(f"{r.storm_name} {r.report_date} ({d})" for d, r in
                                                                 zip(outside, out_rows.itertuples())) +
             ": county rows only outside the ten study states"),
            ("Used (in `dirs_county_day.csv`)", len(used), "")]
    return rows, int(pd.to_numeric(storms.n_reports).sum()), len(used)


def report_counts_md() -> list:
    rows, n_sum, n_used = report_counts()
    val = pd.read_csv(OUTPUT / "validation_dirs.csv", dtype=str, keep_default_na=False)
    no_head = val[val.stated_pct_out == ""]
    return ["| Step | Reports | Which |", "|---|---|---|", *[f"| {a} | {n} | {w} |" for a, n, w in rows], "",
            f"In `storms.csv`, `n_reports` sums to {n_sum}, not {n_used}: DOC-375778A1 and DOC-375808A1 are shared by "
            "Ida and Nicholas and counted for both.",
            "",
            f"Counts used across this repository and the page: {len(val)} reports in scope (validated); {n_used} of "
            f"them have county rows in the study states (the panel); {len(val) - len(no_head)} print a headline percent "
            "of sites out (" + ", ".join(f"{x.storm}'s {x.doc_id}" for x in no_head.itertuples())
            + " prints none), the base of the headline checks; and the per-storm counts sum to "
            f"{n_sum} (the shared reports above)."]


def key_names(text: str) -> str:
    """Chapter numbers to results.json key names (4.0.0, Tim's item 13: the datasheet names keys)."""
    for a, b in (("chapters 3 to 6", "`chapter_3` to `chapter_6`"),
                 ("chapters 8 and 13", "`chapter_8` and `v2_5_network_redundancy`"),
                 ("chapter 7's zone shares, chapter 12)", "`chapter_7`'s zone shares, `v2_3_power_cell_timing`)"),
                 ("chapters 7, 8 and 13", "`chapter_7`, `chapter_8` and `v2_5_network_redundancy`")):
        if a not in text:
            raise SystemExit(f"key_names: '{a}' not found; update the mapping")
        text = text.replace(a, b)
    return text


def page_keys(text: str) -> str:
    """The page's chapter numbers in the shared related-work text, as results.json keys (page chapter 4 is
    chapter_5, page chapter 12 is chapter_9; README, Page chapters and results.json keys)."""
    for a, b in (("(chapter 4 and the methods)", "(`chapter_5` and the methods)"),
                 ("chapter 12 describes the periods", "`chapter_9` describes the periods")):
        if a not in text:
            raise SystemExit(f"page_keys: '{a}' not found; update the mapping")
        text = text.replace(a, b)
    return text


def second_reading_counts() -> dict:
    v = pd.read_csv(OUTPUT / "validation_dirs.csv", dtype=str, keep_default_na=False)
    return v.second_reading.value_counts().to_dict()


def datapackage(T: Path, plan: dict) -> dict:
    a = T / "data" / "analysis"
    panel_cols = list(pd.read_csv(a / "dirs_county_day.csv", nrows=0).columns)
    storm_cols = list(pd.read_csv(a / "storms.csv", nrows=0).columns)
    bdc_cols = list(pd.read_csv(T / "data" / "input" / "bdc" / "bdc_county_provider_counts.csv", nrows=0).columns)
    ready_cols = list(pd.read_csv(a / "panel_analysis_ready.csv", nrows=0).columns)
    dates = pd.read_csv(a / "dirs_county_day.csv", usecols=["report_date"]).report_date
    for cols, fields, name in ((panel_cols, PANEL_FIELDS, "panel"), (storm_cols, STORM_FIELDS, "storms"),
                               (bdc_cols, BDC_FIELDS, "bdc"), (ready_cols, ANALYSIS_READY_FIELDS, "analysis-ready")):
        if cols != [f[0] for f in fields]:
            raise SystemExit(f"{name}: documented fields {[f[0] for f in fields]} differ from the file's {cols}")
    pkg = {
        # "data-package", not "tabular-data-package": results.json, the parquet and the plan file are not tables
        "profile": "data-package", "name": REPO_NAME, "title": TITLE, "version": VERSION,
        "created": CREATED, "homepage": PAGE_URL,
        "description": ("County-by-report panel of FCC Disaster Information Reporting System (DIRS) cell-site outages "
                        f"for {N_STORMS} Atlantic hurricanes and tropical storms in ten Gulf and Southeast states, 2017-2026, "
                        "checked against each report's printed totals, with the inputs and code that rebuild it."),
        "keywords": ["hurricanes", "cell sites", "telecommunications outages", "FCC DIRS", "disaster resilience",
                     "power outages", "EAGLE-I", "Gulf Coast"],
        "contributors": [{"title": "Timothy D. Spivey", "role": "author",
                          "path": f"https://orcid.org/{AUTHOR['orcid']}"}],
        "licenses": [{"name": "CC-BY-4.0", "title": "Creative Commons Attribution 4.0 International (data)",
                      "path": "https://creativecommons.org/licenses/by/4.0/"},
                     {"name": "MIT", "title": "MIT License (code)", "path": "https://opensource.org/license/mit"}],
        "temporalCoverage": f"{dates.min()}/{dates.max()}", "spatialCoverage": "Texas, Louisiana, Mississippi, Alabama, "
        "Florida, Georgia, South Carolina, North Carolina, Tennessee, Virginia (United States), county level",
        "resources": [
            {"name": "dirs_county_day", "path": "data/analysis/dirs_county_day.csv", "profile": "tabular-data-resource",
             "format": "csv", "mediatype": "text/csv", "encoding": "utf-8",
             "title": "FCC DIRS cell-site outages by county and report",
             "description": f"One row per county per FCC DIRS report in use ({N_REPORTS} reports, {N_STORMS} storms).",
             "schema": schema(PANEL_FIELDS, ["storm_key", "doc_id", "fips"])},
            {"name": "storms", "path": "data/analysis/storms.csv", "profile": "tabular-data-resource",
             "format": "csv", "mediatype": "text/csv", "encoding": "utf-8", "title": "Storm table",
             "description": "One row per storm with a DIRS activation in scope, including storms with no usable report.",
             "schema": schema(STORM_FIELDS, ["storm_key"])},
            {"name": "panel_analysis_ready", "path": "data/analysis/panel_analysis_ready.csv",
             "profile": "tabular-data-resource", "format": "csv", "mediatype": "text/csv", "encoding": "utf-8",
             "title": "Analysis-ready panel: the county-report panel with every covariate the analysis uses",
             "description": "The rows of dirs_county_day.csv, in the same order, joined with EAGLE-I power outages "
                            "and coverage flags, exposure and wind zone, day 0, SVI 2022, ACS 2022 and the BDC "
                            "provider counts and chapter 13 group. Built by code/src/12b_analysis_ready.py; load it "
                            "with load_panel() in code/src/load.py. Counts are integers; other numbers are written "
                            "to 10 significant digits.",
             "schema": schema(ANALYSIS_READY_FIELDS, ["storm_key", "doc_id", "fips"])},
            {"name": "panel_analysis_ready_parquet", "path": "data/analysis/panel_analysis_ready.parquet",
             "profile": "tabular-data-resource", "format": "parquet", "mediatype": "application/vnd.apache.parquet",
             "title": "Analysis-ready panel (Parquet)",
             "description": "The same table as panel_analysis_ready.csv, with its types (UTC datetimes, nullable "
                            "integers) and full float precision. A missing float is NaN, which frictionless reads as "
                            "the text nan, so nan is a missing value here (4.0.0).",
             "schema": schema(ANALYSIS_READY_FIELDS, ["storm_key", "doc_id", "fips"], ("", "nan"))},
            {"name": "bdc_county_provider_counts", "path": "data/input/bdc/bdc_county_provider_counts.csv",
             "profile": "tabular-data-resource", "format": "csv", "mediatype": "text/csv", "encoding": "utf-8",
             "title": "Broadband provider counts by county and BDC release (counts only)",
             "description": "Derived from FCC Broadband Data Collection public data; no provider is named or identified.",
             "schema": schema(BDC_FIELDS, ["release", "fips"])},
            *context_resources(),
            *validation_resources(),
            *derived_resources(T),
            {"name": "results", "path": "data/analysis/results.json", "format": "json", "mediatype": "application/json",
             "title": "Every number on the page",
             "description": "Chapter results with intervals, n and method, written by code/src/10_analysis.py "
                            "(chapters 1-9) and 12_v2_analysis.py (chapters 10-14); floats to 10 significant "
                            "digits."},
            {"name": "datasheet", "path": "DATASHEET.md", "format": "md", "mediatype": "text/markdown",
             "title": "Datasheet for the dataset",
             "description": "Motivation, composition, collection, preprocessing, uses (and uses not supported), known "
                            "limitations, distribution and maintenance, following Gebru et al.'s Datasheets for "
                            "Datasets; every number generated from results.json or the data."},
            {"name": "analysis_plan_as_committed", "path": f"docs/{plan['file']}", "format": "md",
             "mediatype": "text/markdown", "title": "Analysis plan as committed",
             "description": f"Committed {plan['committed']} (commit {plan['commit']}); SHA-256 {plan['sha256']}.",
             "hash": f"sha256:{plan['sha256']}"},
            {"name": "analysis_plan_addendum_4x_as_committed", "path": f"docs/{plan['addendum_4x']['file']}",
             "format": "md", "mediatype": "text/markdown", "title": "Analysis plan addendum 4.x-1 as committed (v3.2.0)",
             "description": f"Committed {plan['addendum_4x']['committed']} (commit {plan['addendum_4x']['commit']}), "
                            "before any NCEI or OpenFEMA file was downloaded and before any of its quantities was "
                            f"computed; SHA-256 {plan['addendum_4x']['sha256']}.",
             "hash": f"sha256:{plan['addendum_4x']['sha256']}"},
        ],
    }
    for r in pkg["resources"]:
        if r["format"] == "parquet":  # frictionless reads Parquet through pyarrow and cannot check bytes or hash
            r["description"] += f" SHA-256 {sha256(T / r['path'])}; {(T / r['path']).stat().st_size} bytes."
            # since 3.2.1 also as a field; frictionless does not check a Parquet hash, so the build and
            # code/tests/test_datapackage.py check every resource's hash themselves. A "bytes" field fails frictionless
            # validation for Parquet (it reads the size as None; 4.0.0, 2026-11-27), so the byte count stays in the
            # description, and test_datapackage.py checks it there
            r["hash"] = "sha256:" + sha256(T / r["path"])
            continue
        if "hash" not in r:
            r["hash"] = "sha256:" + sha256(T / r["path"])
        r["bytes"] = (T / r["path"]).stat().st_size
    write(T / "datapackage.json", json.dumps(pkg, indent=2, ensure_ascii=False) + "\n")
    return pkg


def codebook_report_notes() -> list:
    """(a) Which reports carry county-level cause columns; (b) the reporting-regime boundaries (v3.2.0)."""
    from config import REGIMES
    p = pd.read_parquet(PROCESSED / "panel.parquet",
                        columns=["storm", "storm_key", "dirs_activation_date", "doc_id", "out_damage", "out_transport",
                                 "out_power", "on_backup_power", "rule_period_label"])
    p["cause"] = p[["out_damage", "out_transport", "out_power"]].notna().all(axis=1)
    rows = []
    for key, g in p.groupby("storm_key", sort=False):
        rows.append((g.dirs_activation_date.iloc[0], g.storm.iloc[0], g.doc_id.nunique(),
                     g[g.cause].doc_id.nunique(), len(g), int(g.cause.sum()),
                     g[g.on_backup_power.notna()].doc_id.nunique()))
    rows.sort(key=lambda r: str(r[0]))
    L = ["## County-level cause columns, by storm", "",
         "Which reports print sites out by cause (damage, transport, power) on each county row, as parsed into "
         "`dirs_county_day.csv`. Reports without them print state totals only, or no causes at all. (Olukola et al. "
         "2026 describe causes as state-level; in these reports, from 2019 on, they are printed per county.)", "",
         "| Storm | DIRS activation | Reports | Reports with county causes | County rows | Rows with causes | "
         "Reports with backup power |", "|---|---|---|---|---|---|---|"]
    L += [f"| {st} | {str(d)[:10]} | {n} | {nc} | {r:,} | {rc:,} | {b} |" for d, st, n, nc, r, rc, b in rows]
    first = p.drop_duplicates("storm_key")
    L += ["", "## Reporting-regime boundaries", "",
          "The rule periods in `rule_period` (by DIRS activation date) and which storms fall in each:", "",
          "| Period | From | To | Storms |", "|---|---|---|---|"]
    for label, a, b in REGIMES:
        names = sorted(first[first.rule_period_label == label].storm)
        L.append(f"| {PERIOD_DISPLAY.get(label, label)} | {a} | {b if b < '2099' else 'open'} | "
                 f"{', '.join(names) or 'none in scope'} |")
    L += ["", "- **Mandatory DIRS (FCC 24-5).** The rule itself took effect April 11, 2024 (Federal Register "
          "2024-07402), with compliance deferred; the order allowed compliance no earlier than November 30, 2024. The "
          "Federal Register notice 2025-00495 (90 FR 6839) was published on "
          "January 21, 2025 and reads: \"Effective February 20, 2025. Compliance with 47 CFR 4.18 ... is required as of "
          "February 20, 2025.\" No storm in scope has a DIRS activation in that period.",
          "- **FCC 26-34.** 47 CFR 4.18 is the mandatory DIRS reporting rule itself. The Federal Register publication "
          "2026-13155 (91 FR 39516, June 30, 2026) reads: \"Effective June 30, 2026, except for amendatory instruction 3 "
          "(47 CFR 4.18), which is delayed indefinitely.\" In force from June 30, 2026 (amendatory instruction 2): "
          "daily reports from facilities-based providers even when nothing changed, no DIRS final report, and no "
          "reporting by providers without their own facilities (FCC 26-34, paras. 26 and 41). Delayed (instruction 3): "
          "the restated list of what each provider type reports and new paragraph (c), public safety voice and "
          "broadband networks, after Paperwork Reduction Act review and a Public Notice, not before November 30, 2026 "
          "(para. 52). The streamlined filing itself (a dynamic form, fewer fields, finer location) waits for changes "
          "to DIRS announced by a further Public Notice (para. 41); none was found in the Federal Register through "
          "2026-12-13 (federalregister.gov, docket PS 21-346, searched 2026-12-13: after the rule itself, only two "
          "notices of petitions for reconsideration, 91 FR 64872 and its correction 91 FR 66069, October 2026, and no "
          "notice setting an effective date; the FCC's own site refuses automated requests and was not checked). So "
          "the stored label "
          "\"Streamlined DIRS (FCC 26-34)\" overstates what was in force when Isaias 2026, the only storm after the "
          "date, was reported (October 2026); it is shown here as \"" + PERIOD_DISPLAY["Streamlined DIRS (FCC 26-34)"]
          + "\". The stored label is kept in `results.json`, the panel and every published file in 5.0.0 as well "
          "(Tim's decision, 2026-12-13): it is a published value in every P3 row, changing it is not one of this "
          "release's corrections, and the displayed wording above says what was in force.",
          "- **Layout.** Every storm from Barry (2019) on, including Isaias, prints cause columns on county rows; "
          "backup-power columns appear from Ian (2022) on (and in a few earlier reports, table above). Isaias's "
          "reports carry the same county-row columns as 2024's (cause and backup power, table above).", ""]
    return L


def cable_corrections_md() -> list:
    """5.0.0 (Tim's decision, 2026-12-13): the corrections to the cable and wireline figures, each with its report, the
    PDF line, old and new value and why step 17 missed it; from manifest/errata.csv, as ERRATA.md is."""
    t = pd.read_csv(ERRATA, dtype=str, keep_default_na=False)
    t = t[(t.version == "5.0.0") & t.correction.str.contains("cable table|peak cable figure")]
    L = ["## Corrections to the cable and wireline figures (5.0.0)", "",
         "`data/analysis/context/dirs_cable_wireline.csv` and `results.json` chapter_3 as released in 4.0.1, against "
         "the report PDFs. Each row: the report (doc_id) and the line it prints, the value before and after, and why "
         "step 17's own extraction (used until 4.0.1) missed it. The same rows are in `ERRATA.md` and the CHANGELOG.",
         "", "| Report and PDF line | Before | After | Why |", "|---|---|---|---|"]
    L += [f"| {r.what} | {r.before} | {r.after} | {r.why} |" for r in t.itertuples()]
    return L + [""]


def codebook_md(T: Path, pkg: dict) -> None:
    L = ["# Codebook", "", "Generated from `datapackage.json` by `code/src/14_data_repo.py`; edit the package, not this "
         "file. Missing values are empty cells. Every variable's limitation is in the last column.", ""]
    for r in pkg["resources"]:
        if "schema" not in r:
            continue
        s = r["schema"]
        L += [f"## `{r['path']}`", "", r["description"], "",
              f"Primary key: {', '.join('`' + k + '`' for k in s.get('primaryKey', [])) or 'none'}. Missing value code: "
              "empty cell.", "",
              "| Variable | Type | Unit | Description | Limitations |", "|---|---|---|---|---|"]
        for f in s["fields"]:
            L.append(f"| `{f['name']}` | {f['type']} | {f.get('unit', '')} | {f['description']} | "
                     f"{f.get('limitations', '')} |")
        L.append("")
    L += cable_corrections_md()
    L += ["## Cleaning levels (`clean_rows`)", "",
          "`clean_rows(panel, level)` in `code/src/load.py` (since 3.1.0) drops rows of the analysis-ready panel at one "
          "of two levels; it never changes a value. The main analysis uses every row except as noted; the flags behind "
          "each report's status are in `data/analysis/validation/validation_dirs.csv`.", "",
          "| Level | Drops | Why |", "|---|---|---|"]
    L += [f"| `{k}` | {v['drops']} | {v['why']} |" for k, v in load.CLEAN_LEVELS.items()]
    L += [""]
    L += ["## Report counts", "", "From the manifest to the reports in `dirs_county_day.csv` (4.0.0):", "",
          *report_counts_md(), ""]
    L += codebook_report_notes()
    L += ["## `data/analysis/results.json`", "",
          "Nested JSON, one key per chapter (`chapter_1` to `chapter_9`, then `v2_1_public_record_misses`, "
          "`v2_2_backup_power`, `v2_3_power_cell_timing`, `v2_5_groups`, `v2_5_network_redundancy`, `v2_1_1_report_card`). Each number is "
          "stored with its interval (`ci_low`, `ci_high`), `n`, `unit` and `method` where it has them. Floats are "
          "written to 10 significant digits (since 2.2.0). The README maps each page section and figure to its key "
          "and script.", "",
          f"Intervals: {BOOTSTRAP_NOTE}", "",
          "### Page chapters and results.json keys", "",
          "The page numbers its chapters 1 to 12 (since November 25, 2026); the keys of `results.json` keep their "
          "original numbering and did not change. Dated entries in `docs/decisions.md` use the chapter numbers the "
          "page had when they were written (the last column).", "", *chapter_table(), ""]
    write(T / "CODEBOOK.md", "\n".join(L))


# ------------------------------------------------------------------------------------------- text files --
def dois() -> tuple:
    """(concept DOI, the latest archived version's DOI), from step 11, where each was checked on its Zenodo record."""
    s11 = importlib.import_module("11_build_page")
    return s11.CONCEPT_DOI, s11.VERSION_DOI


def version_dois() -> dict:
    """{version: DOI} for every archived version (step 11's record; a new version has none until it is released)."""
    return dict(importlib.import_module("11_build_page").VERSION_DOIS)


KEYWORDS = ["FCC DIRS", "cell site outages", "hurricanes", "telecommunications resilience", "power outages", "EAGLE-I",
            "disaster recovery", "public records"]  # Tim's list, 2026-11-25 (CITATION.cff, then .zenodo.json from it)
SUBJECTS = ROOT / "manifest" / "subjects.csv"
RELATED = ROOT / "manifest" / "related_identifiers.csv"  # each verified before it was added (the verified column)
ZENODO_USE_NOTE = ("The counts are descriptive associations, not causal estimates, and cell sites out do not measure "
                   "people without service; see DATASHEET.md for supported uses and limitations.")  # Tim, 2026-11-25


def summary_text(markdown: bool = False) -> str:
    """The README's summary paragraph (also the Zenodo description)."""
    title = "*When the Network Goes Dark*" if markdown else "When the Network Goes Dark"
    code = (lambda x: f"`{x}`") if markdown else (lambda x: x)
    return (f"The data and code behind the page {title} ({PAGE_URL}): a county-by-report panel of "
            f"FCC DIRS cell-site outages for {N_STORMS} storms in ten Gulf and Southeast states, 2017-2026, each report "
            "checked against its printed totals, joined to power outages (EAGLE-I), storm tracks (NHC), social "
            "vulnerability (CDC/ATSDR SVI) and broadband provider counts (FCC BDC). Every number on the page is in "
            f"{code('data/analysis/results.json')}, and {code('run_all.py')} rebuilds it and the panel from "
            f"{code('data/input/')}.")


def zenodo_metadata(cff_text: str) -> dict:
    """.zenodo.json (v3.1.1), built from CITATION.cff and manifest/related_identifiers.csv. Zenodo uses .zenodo.json
    instead of CITATION.cff when a release is archived (help.zenodo.org, GitHub integration), so the deposit's type
    is set here: upload_type dataset."""
    import yaml
    cff = yaml.safe_load(cff_text)
    rel = pd.read_csv(RELATED, dtype=str, keep_default_na=False)
    if (rel.verified == "").any():
        raise SystemExit("related_identifiers.csv: every identifier needs its verification note")
    lic = {"CC-BY-4.0": "CC-BY-4.0"}[cff["license"]]
    return {
        "upload_type": "dataset",
        "title": cff["title"],
        "creators": [{"name": f"{a['family-names']}, {a['given-names']}",
                      "orcid": a["orcid"].removeprefix("https://orcid.org/")} for a in cff["authors"]],
        "description": summary_text() + " " + ZENODO_USE_NOTE,
        "keywords": list(cff["keywords"]),
        "license": lic,
        "access_right": "open",
        "version": str(cff["version"]),
        "publication_date": str(cff["date-released"]),
        "related_identifiers": [{"identifier": x.identifier, "relation": x.relation, "scheme": x.scheme,
                                 "resource_type": x.resource_type} for x in rel.itertuples()],
        "subjects": subjects(),
    }


def subjects() -> list[dict]:
    """Subjects from a registered vocabulary (v3.2.0, the F-UJI fix): Library of Congress Subject Headings, each URI
    checked on id.loc.gov (manifest/subjects.csv, with its verification note)."""
    s = pd.read_csv(SUBJECTS, dtype=str, keep_default_na=False)
    if (s.verified == "").any() or not s.identifier.str.startswith("http://id.loc.gov/authorities/subjects/sh").all():
        raise SystemExit("subjects.csv: every subject needs an id.loc.gov URI and its verification note")
    return [{"term": x.term, "identifier": x.identifier, "scheme": x.scheme} for x in s.itertuples()]


def zenodo_json(T: Path) -> None:
    meta = zenodo_metadata((T / "CITATION.cff").read_text(encoding="utf-8"))
    write(T / ".zenodo.json", json.dumps(meta, indent=2, ensure_ascii=False) + "\n")


def module_datasheet_line(T: Path) -> str:
    """5.0.0: the cable/wireline and PSAP module, what it counts, at what geography, its limits and its gaps."""
    w = T / "data" / "modules" / "wireline_psap"
    cable = pd.read_csv(w / "cable_wireline.csv", dtype=str, keep_default_na=False)
    psap = pd.read_csv(w / "psap_status.csv", dtype=str, keep_default_na=False)
    inv = pd.read_csv(T / "docs" / "wireline_psap_inventory.csv", dtype=str, keep_default_na=False)
    cmp_ = pd.read_csv(w / "second_extraction_comparison.csv", dtype=str, keep_default_na=False)
    chk = pd.read_csv(w / "checks.csv", dtype=str, keep_default_na=False)
    unparsed = pd.read_csv(w / "unparsed.csv", dtype=str, keep_default_na=False)
    fields = cmp_[cmp_.field != "(row)"]
    with_fig = inv[inv.cable_printed == "y"]
    no_fig = inv[inv.cable_printed == "n"]
    by_state = inv[inv.cable_geography.str.contains("state")]
    return (
        "- **Also in the dataset: cable/wireline and PSAP outages (5.0.0, `data/modules/wireline_psap/`).** Two other "
        "things the same FCC reports print, read from their PDFs as printed: cable and wireline subscribers out of "
        f"service ({len(cable)} rows; {len(with_fig)} of {len(inv)} reports print a figure, for "
        f"{with_fig.storm.nunique()} of {inv.storm.nunique()} storms; {len(by_state)} print it by state, the rest for "
        f"the whole reporting area; no report prints it by county, and none is estimated), and the status of Public "
        f"Safety Answering Points (911 call centres: {len(psap)} rows, every one of the {len(inv)} reports, by "
        "status as printed, by state where the report gives it). Subscribers out as reported in aggregate; not "
        "attributable to any provider. A PSAP the reports never name is not 'unaffected'. Every value is as "
        "printed: no imputation, no total the FCC did not print. Checks: a second extraction, coded separately and "
        f"reading the PDFs with a different library, agrees on {int((fields.result == 'match').sum())} of "
        f"{len(fields)} fields ({int((cmp_.field == '(row)').sum())} rows in one extraction only, each read against "
        f"the report); of {len(chk)} checks against printed figures, {int((chk.result == 'differs').sum())} differ "
        "and are logged, not corrected (`fcc_inconsistencies.csv`). Gaps: "
        f"{len(no_fig)} report{'s' if len(no_fig) != 1 else ''} print no cable/wireline figure "
        f"({', '.join(sorted(set(no_fig.storm)))}); {len(unparsed)} 911 sentences the rules do not read are listed in "
        "`unparsed.csv`; PSAP status from 911 service providers' filings and the FCC's contacts, not a census of "
        "PSAPs. What each report prints: `docs/wireline_psap_inventory.csv`. No finding is drawn from the module in "
        "this release; the analyses it could support are pre-registered, not run (`docs/analysis_plan.md`, addendum "
        "of 2026-12-02). Since 5.0.0 `data/analysis/context/dirs_cable_wireline.csv` is built from the module's "
        "`cable_wireline.csv`, the main table, and kept for continuity; where a storm's peak report prints the cable "
        "and wireline figure by state only, `results.json` chapter_3 gives the sum of those state figures "
        "(`cable_peak_basis`).")


def datasheet_md(T: Path) -> None:
    """DATASHEET.md (v3.1.1), following Gebru et al. (2021), Datasheets for Datasets: assembled from the README,
    CODEBOOK, SOURCES, the decision log and ERRATA, with every number from results.json or the data."""
    step11 = importlib.import_module("11_build_page")
    ext = importlib.import_module("15_external_validation")
    r = json.loads((OUTPUT / "results.json").read_text(encoding="utf-8"))
    h1 = r["chapter_1"]["headlines"]
    v = lambda k: h1[k]["value"] if isinstance(h1[k], dict) else h1[k]  # noqa: E731
    storms = pd.read_csv(PROCESSED / "storms.csv", dtype=str)
    ready = load.load_panel(PROCESSED / f"{load.NAME}.parquet")
    status = r["chapter_1"]["validation"]["status_counts"]
    excluded = pd.read_csv(OUTPUT / "excluded_reports.csv", dtype=str, keep_default_na=False)
    evt = pd.read_csv(ext.OUT_CSV, dtype=str, keep_default_na=False)
    ev = ext.summary(evt)
    ms = michael_summary()
    compared = ev["n"] - ev["no panel field"]
    agree = ev["match"] + ev["match after truncation"] + ev["consistent"]
    t90 = r["chapter_4"]["headlines"]["n_storms_reaching_90pct_restored"]
    last = r["v2_1_public_record_misses"]["headlines"]
    sc = ready.drop_duplicates(["storm_key", "fips"]).censoring.value_counts()
    within = r["chapter_9"]["red_flags"]["4_denominators_jump_or_move_over_10pct"]["within_storm"]
    shift = max(abs(x - 1) for x in within.values() if x is not None)
    nc = r["chapter_5"]["headlines"]["not_collected"]
    nc_years = sorted({storms.set_index("storm_key").dirs_activation_date[x["storm_key"]][:4] for x in nc})
    first_cause_year = min(storms.dirs_activation_date[~storms.storm_key.isin([x["storm_key"] for x in nc])].str[:4])
    first_cause_storm = min(r["chapter_5"]["storms"], key=lambda s: s["storm_key"][4:8] + s["storm_key"])["storm"]
    cov = ready.eaglei_coverage_flag.value_counts()
    cov_unknown_years = sorted(ready[ready.eaglei_coverage_flag == "coverage_unknown"].report_date.dt.year.unique())
    no_release = sorted(ready[ready.eaglei_coverage_flag == "no_eaglei_release"].storm.unique())
    inputs = pd.read_csv(T / "data" / "input" / "INPUTS.csv", dtype=str, keep_default_na=False)
    dirs_when = inputs[inputs.path.str.startswith("data/input/dirs/")].retrieved_utc.str[:10]
    if (dirs_when == "").any():
        raise SystemExit("INPUTS.csv: a DIRS report has no retrieval time")
    strict = load.clean_rows(ready, "strict")
    act = importlib.import_module("19_activations")
    sr = second_reading_counts()
    concept, _ = dois()
    years = f"{v('first_report')[:4]}-{v('last_report')[:4]}"
    L = [
        "# Datasheet: When the Network Goes Dark (data and code)", "",
        f"Version {VERSION}. Following the sections of Gebru et al. (2021), \"Datasheets for Datasets\" "
        "(Communications of the ACM 64(12)). Generated by `code/src/14_data_repo.py` from the README, `CODEBOOK.md`, "
        "`SOURCES.md`, `docs/decisions.md` and `ERRATA.md`; every number comes from `data/analysis/results.json` or the "
        "data, so it changes when they do.", "",
        "## Motivation", "",
        "- **Purpose.** To put the FCC's daily Disaster Information Reporting System (DIRS) cell-site reports for Gulf "
        "and Southeast hurricanes side by side, checked line by line, so that how much of the network goes dark, how "
        "fast it comes back, what is reported to take it down and who waits longest can be described across storms. "
        "The FCC publishes the reports one PDF at a time, storm by storm, in layouts that change between years.",
        f"- **Created by** {AUTHOR['given']} {AUTHOR['family']} (ORCID {AUTHOR['orcid']}), Threshold Data Sciences, for "
        f"the page *When the Network Goes Dark* ({PAGE_URL}).",
        f"- **Funding and interests.** {step11.FUNDING_AND_INTERESTS}",
        f"- **Related releases searched.** {step11.NOVELTY}",
        "- **Extraction agreement (5.0.0, `docs/extraction_agreement.csv`).** Before reconciliation, the panel as published "
        "in v3.2.1 and the independent re-extraction of 2026-11-27 (`docs/external_review_2026-11-27.zip`, its own "
        "pdftotext extractor and scripts, rerun unchanged with poppler's pdftotext; the rerun reproduces the archive's "
        "comparison table exactly) agree on every compared field: 55,337 of 55,337 fields over 10,051 county rows "
        "(sites served, out, percent, and the cause and backup columns where the layout prints them), 0 "
        "disagreements per 10,000 (zero in 55,337: a 95% upper bound of about 0.54 per 10,000), with the same result in "
        "every report year and every layout. It covers the rows in the v3.2.1 panel only, not the four reports that "
        "version excluded and 4.0.0 restored. The re-extraction was done by an AI review agent, not by a person: it "
        "is an independent code path, not a hand-keyed sample, which is still planned. Rebuilt by the private "
        "project's tools/extraction_agreement.py.",
        "- **Subject headings in the archive.** `.zenodo.json` lists Library of Congress Subject Headings as subjects "
        "(term, identifier and scheme, each URI checked on id.loc.gov; `code/manifest/subjects.csv`). Version 4.0.1 "
        "lost them on import: its Zenodo record (10.5281/zenodo.24757924) and its DataCite record carry the keywords, "
        "each as its own subject, but none of the four headings (read from both public APIs, 2026-12-13). The "
        "headings are kept in the same form for 5.0.0, and the minted record is to be checked after the release.",
        "- **Related work.** " + page_keys(" ".join(f"{c} {d}" for c, d in step11.related_work_items())), "",
        "## Composition", "",
        f"- **Instances.** One row per county per FCC DIRS report: {n0(v('n_county_days'))} county-report rows "
        f"(`data/analysis/dirs_county_day.csv`) from the {v('n_reports_used')} of {v('n_reports_in_scope')} reports "
        f"in scope that have county rows in the study states, for {v('n_storms')} storms (Report counts, below), "
        f"{n0(v('n_counties'))} counties in ten states, reports dated {v('first_report')} to {v('last_report')}. "
        f"`storms.csv` has one row per storm in scope ({len(storms)}, including any with no usable report).",
        virginia_sentence(ready),
        f"- **Fields.** Cell sites served and out, sites out by cause (damage, transport, power) where the FCC printed "
        f"them, sites on backup power where printed, and the report's validation status. The analysis-ready panel "
        f"(`panel_analysis_ready.csv` and `.parquet`) has the same {n0(len(ready))} rows and {ready.shape[1]} columns, "
        "adding power outages, exposure, day 0, SVI, ACS and broadband provider counts. Every variable: `CODEBOOK.md`.",
        f"- **Is it a sample?** No: it covers every activation the inclusion rule admits among those whose FCC pages "
        f"were read, {years}, and every one of their reports. {unread_activations()} **Inclusion rule.** {act.INCLUSION_RULE} {act.SUBSET_SENTENCE} The inventory of activations "
        "known here, with each one's dates, geography, reports, table columns and decision, is "
        "`docs/dirs_activations.csv`; later extensions are planned as separate modules (`docs/roadmap_modules.md`).",
        f"- **Report counts.** From the manifest to the reports used ({'none' if excluded.empty else len(excluded)} "
        "excluded):", "", *report_counts_md(), "",
        "- **Missing values.** Empty cells. Cause columns are missing where the FCC did not print them (below); backup "
        "power likewise; power outages are missing where EAGLE-I has no record or no release (below).",
        "- **People.** None. The data are county aggregates of cell sites; there are no individuals and no personal "
        "data.",
        # wording: Tim's instruction, 2026-11-25
        f"- **Providers.** {PROVIDERS_SENTENCE} Provider counts in `v2_5_groups` and "
        "`v2_5_network_redundancy` come from the FCC's "
        "Broadband Data Collection; raw BDC data is not redistributed.",
        module_datasheet_line(T),
        "- **Confidential data.** None: every input is public (`SOURCES.md`).", "",
        "## Collection process", "",
        f"- **DIRS reports.** The FCC's Communications Status Reports (text file and PDF) for each storm, listed by hand "
        f"from the FCC's storm pages (linked from its Past Response Efforts page) and downloaded from docs.fcc.gov "
        f"{span(dirs_when)}, one request at a time, each saved unmodified with its URL, "
        "retrieval time and SHA-256 (`data/input/INPUTS.csv`). The FCC's DIRS notices give each storm's reporting area.",
        "- **Other sources.** ORNL/DOE EAGLE-I power outages (figshare version 4), NOAA NHC HURDAT2 and best track, "
        "CDC/ATSDR SVI 2022, Census ACS 2022 and county files, OpenFEMA declarations and FCC Broadband Data Collection "
        "provider counts; each with its terms and access date in `SOURCES.md`.",
        "- **Who collected it.** The author, with code written with the help of an AI coding assistant "
        "(`AI_ASSISTANCE.md`); every decision is logged with its date and reason in `docs/decisions.md`.",
        f"- **Timeframe.** Reports from {v('first_report')} to {v('last_report')}.",
        # the page's own wording about the committed plan (no stronger claim), Tim's instruction, 2026-11-25
        f"- **Analysis plan.** {step11.PLAN_SENTENCE} It is not blind to some figures, which the plan lists. Every "
        "deviation from it is in `DEVIATIONS.md`.", "",
        *REGIME_TIMELINE, "",
        "## Preprocessing and cleaning", "",
        "- Each report is parsed from its text file or, when that is incomplete, its PDF; county rows must sum to "
        "the report's printed state and overall totals, or the report is flagged or excluded with its reason. Every "
        "county row is checked against a second reading: "
        f"in {sr.get('pdf_plain_text', 0)} reports, the PDF's plain text, which is independent of the parse (the parse "
        "used the .txt or the PDF's table cells); in the "
        f"{sum(n for k, n in sr.items() if k != 'pdf_plain_text')} reports whose parse itself used plain PDF text, "
        "where that reading would not be independent, the .txt "
        f"({sr.get('txt', 0)}) or PDFium's text ({sr.get('pdfium', 0)}) instead. "
        "`validation/validation_dirs.csv` names the reading for each report (`second_reading`). Counties are matched to "
        "FIPS codes with a checked exception list.",
        "- Validation of the reports in scope: " + ", ".join(f"{n0(n)} {step11._status_label(k, n)}" for k, n in status.items())
        + " (`data/analysis/validation/`). The known FCC inconsistencies are printed figures that disagree with the report's own rows or totals, each checked against the PDF and kept as printed, with "
        "the figure computed from the rows used.",
        reconciliation_rates(r),
        f"- External check: the FCC's own 2017 season report gives {ev['n']} county or state figures for Harvey and "
        f"Irma; {agree} of the {compared} comparable figures agree, and in the other {ev['differs']} the season report "
        "differs from the daily reports themselves (`docs/external_validation.md`).",
        f"- External checks added in 3.2.0 (exploratory): the FCC's report on Hurricane Michael (May 2019) gives "
        f"{ms['n']} figures in its text; {ms['ok']} of the {ms['scored']} that can be tested match or are consistent, "
        f"{ms['differs']} differ{'s' if ms['differs'] == 1 else ''} ({ms['differs_ids']}; explained in "
        f"`docs/external_validation.md`), and {ms['shown']} statements with no number are shown beside our series. "
        f"Olukola et al. (2026) extracted Helene from the same reports independently: the {ms['olukola_matches']} "
        "match exactly. " + step11.extra_checks_sentence(),
        "- Second extraction (2026-11-27): the published v3.2.1 panel was checked with an extractor, scripts and "
        "sample separate from this project's code (pdftotext text, a seeded stratified sample), reporting 0 "
        "mismatches over its 10,051 rows. The second extraction and the pre-release reviews were run by AI review "
        "agents, not people; nothing has been peer reviewed, and a hand-keyed validation sample is planned. Rerun against this version (all 11,296 rows, with the "
        "restored ones): no field mismatch; the three rows its rebuild step cannot find were read and match "
        "(`docs/external_validation.md`; scripts in `docs/external_review_2026-11-27.zip`).",
        "- Context tables added in 3.2.0 (`data/analysis/context/`): cable and wireline subscribers out per report, "
        "FEMA Individual Assistance and NCEI Storm Events hazard by storm and county. Descriptive only, under "
        "addendum 4.x-1; the NCEI files themselves are not redistributed.",
        "- No outage count is imputed. Two fields are filled where the report is silent: `as_of_utc` (12:00 Eastern, "
        "marked by `as_of_imputed`) and `pct_out` (computed, marked by `pct_printed` = False). Raw inputs are kept "
        "unmodified in `data/input/`; `run_all.py` rebuilds the panel, `results.json`, `data/analysis/`, "
        "`data/derived/` and four tables in `docs/` (`dirs_activations.csv`, `storm_inventory.csv`, "
        "`STORM_COVERAGE.md`, `sensitivity_single_report_counties.csv`) from them, and the tests check the rebuild against the published "
        "files. It does not rebuild: `docs/changes_4_0_0_results.csv` (written at release time by comparing "
        "results.json with the previous release's, which is not in this tree); `docs/manual_downloads_needed.csv` and the "
        "citations log `data/raw/why_citations_2026-11-28.csv` (hand-kept records); the NCEI context tables unless the "
        "NCEI files, which are not redistributed, are supplied (NCEI_RAW_DIR); and the Delta/Zeta PDF re-read in step 21 "
        "unless poppler's pdftotext is installed.",
        "- Headline values that changed are listed, with before, after and why, in `ERRATA.md`; every changed "
        "`results.json` value is in `docs/changes_4_0_0_results.csv`.", "",
        "## Uses", "",
        "- **Intended.** Describing how much of the cell network the FCC's reports show out in hurricanes, how fast it "
        "is reported back, what causes the reports give, and how that co-moves with power outages, exposure and "
        "social vulnerability; reproducing or extending the page; studying the FCC's public record itself.",
        "",
        "**Uses not supported:**", "",
        f"- **Not a measure of service availability or of people without service.** {step11.FCC_CAVEAT_SENTENCE}",
        "- **Not carrier or provider performance.** The counts combine all providers that report; no provider can be "
        "seen or compared.",
        "- **Not causal estimates.** Every result is an association: what happened together, not what caused what.",
        "- **Not a hazard or impact measure for the cell-site results.** The 3.2.0 context tables (cable and wireline, "
        "FEMA Individual Assistance, NCEI hazard) are descriptive; no association with cell outages has been computed, "
        "and any such use needs its own committed plan.",
        f"- **Not proof that {step11.RULES_NEW} did or didn't work.** "
        + step11.rules_wording(r["chapter_9"]["page_text"]["headline"]),
        "",
        "**Known limitations:**", "",
        f"- **Zone-to-county mapping (context hazard table).** The NWS zone-to-county file of 16 April 2026 "
        "(bp16ap26.dbx) is used for every storm, because the files in force for earlier storms are no longer "
        f"published. A check on zone names guards against renumbered zones ({hazard_set_aside()} zone events set "
        "aside), but some zone-to-county mapping error may remain.",
        f"- **Reporting ends before recovery is complete.** Only {t90['value']} of {t90['n']} storms with a report "
        f"after their peak reached 90% restored before their reports ended, and in "
        f"{'all ' + str(last['n_storms']) if last['n_storms_with_sites_out_at_last_report'] == last['n_storms'] else str(last['n_storms_with_sites_out_at_last_report']) + ' of ' + str(last['n_storms'])}"
        f" storms the FCC's last report still "
        f"showed sites out ({n0(last['sites_out_at_last_reports_headline']['value'])} in total).",
        f"- **Censoring.** A county that leaves the reports while still out is censored, not recovered: "
        f"{n0(sc.get('left_reports_while_out', 0))} of {n0(sc.sum())} storm-counties left the reports while out and "
        f"{n0(sc.get('out_at_last_report', 0))} were still out at their storm's last report.",
        f"- **Changing denominators.** The FCC's reporting area, and so the sites served, changes during a storm; over "
        f"the counties every report of a storm lists, sites served move by up to {100 * shift:.0f}% within a storm. "
        "Report counts and percents together.",
        f"- **Cause columns missing before {first_cause_year}.** {_and_list([x['storm'] for x in nc])} "
        f"({', '.join(nc_years)}) print no cause columns; they are left out of every cause share, not counted as zero.",
        f"- **EAGLE-I coverage gaps.** EAGLE-I counts electricity meters, and its coverage varies: of the county-reports, "
        f"{n0(cov.get('ok', 0))} have coverage marked ok, {n0(cov.get('low_coverage', 0))} low coverage (the state's "
        f"covered share below 0.75), {n0(cov.get('coverage_unknown', 0))} no published coverage (reports in "
        f"{', '.join(str(y) for y in cov_unknown_years)}), and {n0(cov.get('no_eaglei_release', 0))} no EAGLE-I release "
        f"yet ({_and_list(no_release)}).",
        "- " + why_layer().cause_field_limitations(r, first_cause_storm, first_cause_year,
                                                    r["chapter_5"]["fcc_multiple_causes_note_text"]).strip(),
        "- " + why_layer().cause_sensitivity_line(r).strip().replace("**Sensitivity.** Without Delta and Zeta",
                                                                    "**Cause shares without Delta and Zeta.** Without them"),
        *part_c_limitations(ready),
        f"- **The county bootstrap.** {key_names(BOOTSTRAP_NOTE)} (Chapters are named by their `results.json` keys; "
        "the README maps them to the page's chapters.)",
        f"- **Flags.** Most reports carry at least one flag, most of them benign; `clean_rows(level=\"strict\")` keeps "
        f"{strict.storm_key.nunique()} of {ready.storm_key.nunique()} storms. Use it as a sensitivity check.", "",
        "## Distribution", "",
        f"- On GitHub ({GITHUB}) and archived on Zenodo; cite the concept DOI ({concept}) for the work and a version DOI "
        "for specific numbers (`CITATION.cff`, README).",
        "- Data: CC BY 4.0 (`LICENSE-DATA.md`); code: MIT (`LICENSE`); third-party inputs keep their own terms "
        "(`SOURCES.md`). The EAGLE-I year files and raw BDC files are not redistributed (README, Data availability).", "",
        "## Maintenance", "",
        f"- **Maintainer.** {AUTHOR['given']} {AUTHOR['family']} (ORCID {AUTHOR['orcid']}).",
        f"- **Contact.** {step11.CONTACT_EMAIL}",
        "- **Updates.** Once a year, after each hurricane season, when EAGLE-I's release covering that season is out "
        "(usually February to April); each season's analysis plan is committed before its reports are read "
        "(`docs/update_procedure.md`). Reports are collected and archived at each update.",
        "- **Reporting an error.** The \"Report a data error\" issue form (storm, report DOC, county, what is wrong, "
        "evidence); see `CONTRIBUTING.md`.",
        "- **Corrections.** Made in the code or a checked table, never by hand in a published file; logged in "
        "`docs/decisions.md`; listed in `ERRATA.md` with before, after and why.",
        f"- **Versions.** {POLICY_TEXT}. Each version is archived with its own DOI.",
        f"- **If maintenance stops.** Every released version stays archived on Zenodo and citable: the concept DOI "
        f"({concept}) resolves to the latest version, and each version DOI to its own files.",
        "- **Contributions.** Welcome through issues and pull requests (`CONTRIBUTING.md`); they are applied to the "
        "working project and the repository is regenerated.", ""]
    text = "\n".join(L)
    stray = re.findall(r"\b[Cc]hapters? \d+", text)
    if stray:
        raise SystemExit(f"DATASHEET.md: chapter numbers instead of results.json keys: {stray}")
    write(T / "DATASHEET.md", text)


def span(dates: pd.Series) -> str:
    lo, hi = dates.min(), dates.max()
    return f"on {lo}" if lo == hi else f"between {lo} and {hi}"


def _and_list(items: list) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def n0(x) -> str:
    return f"{x:,.0f}"


def citation_cff(T: Path) -> None:
    concept, _ = dois()
    ids = "".join(f'''  - type: doi
    value: "{doi}"
    description: "Version {ver}"
''' for ver, doi in version_dois().items())
    write(T / "CITATION.cff", f"""cff-version: 1.2.0
message: "If you use these data or code, please cite them as below. Use the concept DOI for the work in general and the version DOI for specific numbers."
type: dataset
title: "{TITLE}"
version: {VERSION}
date-released: {RELEASE_DATE}
doi: "{concept}"
identifiers:
  - type: doi
    value: "{concept}"
    description: "Concept DOI: all versions (resolves to the latest)"
{ids}license: CC-BY-4.0
authors:
  - family-names: "{AUTHOR['family']}"
    given-names: "{AUTHOR['given']}"
    orcid: "https://orcid.org/{AUTHOR['orcid']}"
url: "{PAGE_URL}"
repository-code: "https://github.com/ts2427/{REPO_NAME}"
keywords:
{"".join(f"  - {k}" + chr(10) for k in KEYWORDS)}abstract: >-
  A county-by-report panel of FCC Disaster Information Reporting System (DIRS) cell-site outages for {N_STORMS} Atlantic
  storms in ten Gulf and Southeast states, 2017-2026, checked against each report's printed totals, with the public
  inputs and the code that rebuild the panel and every number on the page "When the Network Goes Dark".
  Data are CC BY 4.0; code is MIT.
""")


def changelog_5_0_0(T: Path) -> str:
    """The [5.0.0] entry (Tim's prompt of 2026-12-02, Part C): Added for the module, Fixed for Part A, the correction to
    the tagged [4.0.1] entry, and the two CI fixes merged after v4.0.1 (docs/open_items.md)."""
    w = T / "data" / "modules" / "wireline_psap"
    cable = pd.read_csv(w / "cable_wireline.csv", dtype=str, keep_default_na=False)
    psap = pd.read_csv(w / "psap_status.csv", dtype=str, keep_default_na=False)
    inv = pd.read_csv(T / "docs" / "wireline_psap_inventory.csv", dtype=str, keep_default_na=False)
    subj = pd.read_csv(SUBJECTS, dtype=str, keep_default_na=False)
    fixes = pd.read_csv(ERRATA, dtype=str, keep_default_na=False)
    fixes = fixes[(fixes.version == "5.0.0")]
    corr = "\n".join(f"- {r.what}: {r.before} -> {r.after}. {r.why}" for r in fixes.itertuples())
    return f"""## [{VERSION}] - {RELEASE_DATE}

Major: corrections to published values, with the planned 4.1.0 additions in the same release (Tim's decision of
2026-12-13). The released `data/analysis/context/dirs_cable_wireline.csv` was wrong against the report PDFs in three
reports and left 16 printed previous-day figures blank; since this version step 17 builds it from the module's checked
extraction (`data/modules/wireline_psap/cable_wireline.csv`, the main table; the context file is kept for
continuity). Where a storm's peak report prints the cable and wireline figure by state only, `results.json` chapter_3
`cable_wireline_subs_out_at_peak` is now the sum of the printed state figures (for Nicholas, whose peak report is
shared with Ida, the Texas figure only: every Texas county in it is Nicholas's, and the Louisiana figure covers both
storms and stays with Ida), with a new field `cable_peak_basis`.
Nothing else under `data/analysis/` or `data/derived/` changes (the version guard's snapshot for major version 5 lists
every file's hash); the citations log changes in the rows listed under Fixed (documentation only). Every correction,
with its report, the PDF line, before and after, and why, is below, in `ERRATA.md` and in `CODEBOOK.md`.

### Corrections
{corr}

### Added
- `data/modules/wireline_psap/`: cable and wireline subscribers out of service ({len(cable)} rows; {(inv.cable_printed ==
  "y").sum()} of {len(inv)} reports print a figure, for the whole reporting area or by state, never by county) and the
  status of Public Safety Answering Points, the 911 call centres ({len(psap)} rows: every report, by status and state as
  printed), read from the stored report PDFs by `code/src/25_wireline_psap.py`. New files only. Each value as printed:
  no imputation, no total the FCC did not print; subscribers out as reported in aggregate, not attributable to any
  provider. Checked by a second extraction coded separately (`code/src/26_wireline_psap_second.py`, a different PDF
  library, the same spec: `docs/wireline_psap_spec.md`), compared row by row, and against every printed total and
  previous-day figure (`code/src/27_wireline_psap_check.py`); FCC inconsistencies are logged in
  `fcc_inconsistencies.csv`, never corrected. Datapackage resources with schemas, a codebook section for each table,
  and a DATASHEET paragraph on what is counted, at what geography, the limits and the gaps.
- `docs/wireline_psap_inventory.csv`: what each report prints on cable/wireline and PSAPs, in what form and at what
  geography, with the layout notes the parser needs; since 5.0.0 also each report's as-of time and zone as printed,
  where it prints causes (county rows or none), which states' tables have a backup-power column (first: Laura
  2020-08-25, then Delta 2020-10-10, then every report from Ian 2022 on), the cable definition's wording (R1, R2, R3)
  and its broadcast counts as printed (`code/src/report_layout.py`).
- `data/modules/wireline_psap/dirs_footprint_changes.csv` (step 29): per storm, the counties added and dropped between
  consecutive reports, with each report's date and document.
- `data/modules/wireline_psap/eaglei_matched_to_dirs_area.csv` (step 29): EAGLE-I customers out over each report's
  counties at its as-of time, zero-filled, with uncovered counties counted and listed.
- `results.json` `v5_0_cable_power_lag` (step 30), Exploratory: the cable/wireline and power recovery lag, as
  pre-registered in `docs/analysis_plan.md` (addendum of 2026-12-13, committed before it was run); shown on the Explore
  page as small multiples, each series as a percent of its own peak. No existing key changes.
- `results.json`: `report_shared_by_storms: true` on every figure of Nicholas, whose reports are all shared with Ida
  (an added field), and the page marks those rows.
- `docs/extraction_agreement.csv`: cell-level agreement between the panel and the independent re-extraction of
  2026-11-27, before reconciliation (DATASHEET).
- Step 28 (`code/src/28_cable_sweep.py`): every stored report PDF's cable section read again with poppler's pdftotext
  and compared with the module; any difference stops the build.
- The module table's `shared_report` column: in the shared Ida and Nicholas reports, the Texas figure is Nicholas's
  and the Louisiana figure stays with Ida, by the rule the cell-site figures follow.
- `docs/analysis_plan.md`, addendum of 2026-12-02: two analyses the module could support (wireline and cell outages
  moving together; PSAP disruption by wind zone), proposed and not run. No finding is drawn from the module in 5.0.0.
- `.zenodo.json` subjects: {len(subj)} Library of Congress Subject Headings, each checked on id.loc.gov
  (`code/manifest/subjects.csv`): {", ".join(subj.term)}. Two are new (Telecommunication systems, Emergency
  management). The access right stays "open", and keywords stay a list of separate terms. Metadata only.

### Fixed
- Data & methods page: the external-validation link points at this version (it pointed at v3.2.0); the context-table
  link stays at v3.2.0 and its text says why ("the version that added the context tables"). A site test now fails if
  any repository link on the three pages targets another version, unless it is on a commented allowlist. Page only.
- Data & methods page: the peaks table's cable and wireline column shows the sum of the printed state figures where
  the peak report prints by state only, marked, with a note (see Corrections; it said "not printed" for Ida and
  Nicholas in 4.0.1).
- Finding 5's share image shows each storm's county count beside its bar, as the page does, so a high share over few
  counties (Beryl's, over 6) is not misread. Page only.
- `data/raw/why_citations_2026-11-28.csv` (documentation only): A41's quotation marks its omissions with " ... "
  instead of joining two passages with a semicolon; A41, R04, R07 and R08 are trimmed to faithful excerpts of 25 words
  or fewer (R01, R03 and R05 stay longer: no shorter excerpt supports the whole claim; reasons in the private tool that
  writes the log); R02, R10, R11 and R13 now give their retrieval time from `code/manifest/downloads.csv`, and R07 to
  R09 the first download's time, as every other row does.
- The page's Dataset JSON-LD lists the subject headings as schema.org DefinedTerms (in `about` and `keywords`) and each
  keyword as its own term. Page only.

### Corrections to earlier entries
- [4.0.1] said `docs/dirs_activations.csv` changed for three Pacific-basin events (Lane 2018, Hilary 2023, Lowell 2026).
  All six changed: Lane, Hilary, Lowell, Mawar, Bavi and Sinlaku. Its "not 'pending manual download'" did not match the
  earlier rows either: in 4.0.0, Lane, Hilary and Lowell read "Not in the panel: no county rows in the ten study states
  are known (page not read; pending manual download)", and Mawar, Bavi and Sinlaku "Territories (or the Pacific),
  outside the ten study states; planned territorial module". The [4.0.1] entry is left as tagged.

### Version history (documentation only)
- Versions archived under the concept DOI 10.5281/zenodo.24477809, with the storms in use: 2.0.0 and 2.1.0, 21
  storms; 3.0.0 to 4.0.1 (and the superseded 3.1.0-docs), 22. The 22nd, Nate (2017), was added in 3.0.0, when its one
  report was restored (see [3.0.0]).

### CI: Windows job uses poppler
- The Windows CI job installs poppler's pdftotext (26.09.0, pinned by SHA-256) and logs `pdftotext -v` on both
  systems; step 21 and its reproduction test stop with "step 21 needs poppler's pdftotext; found xpdf <version>"
  instead of writing or comparing a different `delta_zeta_pdf_check.csv`. Merged after v4.0.1; no data change.

### CI: Ubuntu job runs the PDF re-read
- The Ubuntu CI job had no `pdftotext`, so the Delta/Zeta PDF re-read was skipped there, not passed. It now installs
  `poppler-utils` and logs `pdftotext -v`; CI sets `PDFTOTEXT_REQUIRED=1`, so the test fails rather than skips if
  `pdftotext` is missing (a local run without one still skips, with the message), and a last step posts the test's
  outcome per system as an annotation. Merged after v4.0.1; no data change.

"""


def changelog(T: Path) -> None:
    ext = importlib.import_module("15_external_validation")
    ev = ext.summary(pd.read_csv(ext.OUT_CSV, dtype=str, keep_default_na=False))
    n_changed = len(pd.read_csv(ROOT / "docs" / "changes_4_0_0_results.csv", dtype=str))  # M4
    unreleased = (f"""## [Unreleased]

### Added
- The version {VERSION} DOI ({version_dois()[VERSION]}) in `CITATION.cff` and the README, added after the release.
  Documentation only.

""" if VERSION in version_dois() else "")
    write(T / "CHANGELOG.md", f"""# Changelog

This project follows [Semantic Versioning](https://semver.org/) (since 4.0.0, stated exactly): {POLICY_TEXT}.

{unreleased}{changelog_5_0_0(T)}## [4.0.1] - {RELEASE_DATE_4_0_1}

Presentation only: the report page is restructured into three pages (story, explore, methods), with confidence ratings,
research questions and per-finding share pages; coverage text and dirs_activations.csv corrected for the six
Pacific-basin events; two citation attributions clarified (the FCC Michael report's statements rest on single provider
filings). No data value changes. Every `results.json` value and every file under `data/` is the same as in 4.0.0, apart
from two rows of the citations log (the version guard and the reproduction tests compare them).

### Changed (no value changes)
- The page builder (`code/src/11_build_page.py`) also writes the story page's text and every value it states, each with
  the `results.json` or `data/derived/` path it comes from, and the story charts' data; the full page text moves, as it
  was, to the Data & methods page.
- The page's storm-coverage summary counts the six Pacific-basin activations as out of scope for region, apart from the
  other hazards, and repeats Mawar's note that its public reports stopped at the Guam governor's request.
- `docs/dirs_activations.csv`: the reason for Lane (2018), Hilary (2023) and Lowell (2026) matches
  `docs/storm_inventory.csv` (Pacific basin, outside the study region), not "pending manual download".
- `data/raw/why_citations_2026-11-28.csv`, claims A09 and A20: two quotations from the FCC's Hurricane Michael report
  (paragraphs 30 and 31) are attributed to the report citing one provider's filing (footnotes 58 and 61), not to the
  FCC's own finding. Their quotations, sources and status do not change.

## [4.0.0] - {RELEASE_DATE_4_0_0}

Corrections from reviews of v3.2.1 and of this release before it was published (2026-11-27, and two rounds on
2026-11-28), run by AI review agents, not people (`AI_ASSISTANCE.md`; nothing has been peer reviewed), and a search of
the wider public FCC record. **Published numbers change**, so this is a major version: headline values, and every value
printed on the page that changed, are in `ERRATA.md`; every changed `results.json` value ({n_changed:,}) is in
`docs/changes_4_0_0_results.csv`. The FCC's reports were not re-keyed: a second extraction of all 10,051 v3.2.1 rows,
run by an AI review agent with its own extractor and scripts, found no transcription error; the changes come from
reports wrongly excluded, a parser gap, an interval method and documentation errors.

### Fixed (published values change)
- Four reports were excluded by this project's own checker, not by FCC errors, and are restored: Laura 2020-08-28,
  08-29 and 08-30 (DOC-366519A1, DOC-366524A1, DOC-366526A1) and Helene 2024-10-04 (DOC-406197A1). The second reading
  now confirms a row split across two or three lines of the PDF's plain text (\"SAN ... AUGUSTINE\"), and the parser
  reads county names with a backquote (Prince George`s, Queen Anne`s, St. Mary`s). The recorded reason for
  DOC-366524A1, that the FCC's Maryland rows do not add up, was wrong: its 24 rows sum to the printed 6,522; the
  parser had skipped three of them.
- Helene 2024-10-03 (DOC-406144A1), a one-cell FCC total misprint (Florida transport printed 1, its row 0), is a known
  FCC inconsistency using the row sums, as Harvey 2017-09-04 and 09-05 are, instead of an exclusion. No report in
  scope is excluded now.
- Harrison County, Texas, in the reports Ida and Nicholas share (DOC-375778A1, DOC-375808A1) is keyed to Nicholas:
  a row in a state only the second storm's notice covers takes the second storm's key.
- `eaglei_pct_out` is blank wherever `eaglei_mcc_flag` is not ok (415 rows exceeded 100%, up to 296,546%), and the
  schema constrains it to 0-100. No result used it.
- Laura 2020-09-01 (DOC-366601A1): its printed time (\"September1, 2020 at 12:00 p.m.\") is read, so
  `as_of_imputed` is False.
- The page's chapter 3 (`chapter_4`), the median time to 50% restored: its storm-bootstrap interval had no upper end
  (643 of 2,000 draws had no finite median, because of the one censored storm, Nicholas). Each draw now places every
  censored storm above every observed time (the worst case), and the method strings say so: 2 (from 2, no upper limit)
  becomes 2 (1.98 to 3.0). The point value does not change; the time to 90% restored still has no median and no
  interval (14 of 20 storms censored).

### Fixed (no value changes)
- State-code total lines (\"GA - 13083 1293 9.88% ...\", Helene 2024-09-28) are read; the note that this report
  prints no Georgia total is removed (its Georgia rows reconcile to it).
- The second reading is described as independent only where it is: where a report's parse used the PDF's plain text,
  its rows are confirmed by the .txt or by PDFium's text instead (`second_reading` in `validation_dirs.csv`).

### Added
- `county_name_census` (the 2020 Census county name for each FIPS) in the panel and the analysis-ready panel.
- `docs/dirs_activations.csv` (an inventory of DIRS activations 2016-2026 known here), `docs/roadmap_modules.md`
  (later extensions as separate modules), a report-count reconciliation (README, `CODEBOOK.md`, `DATASHEET.md`),
  every validation table documented in `datapackage.json` and `CODEBOOK.md` (a `storm` column in
  `validation_dirs.csv`; no spaces in `validation_summary.csv`'s headers), and the Parquet resource's byte count.
- The second extraction (run by an AI review agent, as above) and an E&E News comparison for Michael, in
  `docs/external_validation.md`.
- A version guard: `code/snapshots/` (the SHA-256 of every published file and a frozen `results.json`) and
  `code/tests/test_version_guard.py`.
- `run_all.py` empties `build/` first and stamps the run; the reproduction tests read `WTNGD_BUILD` and fail on a
  stale or partial build. `01_check_manifest.py` fails on any report not confirmed, and runs first.
- The page's \"Why this happens\" layer (`code/src/why_layer.py`) and its citations log,
  `data/raw/why_citations_2026-11-28.csv`: each claim with its source, address, retrieval time, the quotation that
  supports it and its status (85 claims: 71 verified, 6 softened, 3 pending manual download, 3 refused, 2 dropped).
- `data/derived/` (new files; no existing value changes): `cause_quality_flags.csv` (Delta's and Zeta's cause fields
  flagged \"anomalous\"), `cause_carryover_check.csv` (the counties listed in both storms' reports, for Laura to
  Delta, Sally to Zeta and Helene to Milton), `delta_zeta_pdf_check.csv` (their rows re-read from the PDFs),
  `cause_shares_sensitivity.csv` (the pooled cause shares with and without Delta and Zeta),
  `sensitivity_helene_milton_overlap.csv` (the plan's Helene-Milton overlap display, run late and logged as a
  deviation in `DEVIATIONS.md`) and `external_headline_check.csv` (our numbers beside figures the FCC states in text,
  with each mismatch explained). The single-report sensitivity (the storm-counties listed in a single report, and the
  Virginia rows of DOC-366524A1) is in `docs/sensitivity_single_report_counties.csv`.
- `docs/storm_inventory.csv` (52 events from the FCC's DIRS listings, with what this dataset holds for each) and
  `docs/STORM_COVERAGE.md`; the gap audit, `docs/gap_audit_2026-11-28.md` (what was searched, found and not found); and
  `docs/manual_downloads_needed.csv` (sources that refused automated requests, to be downloaded by hand).
- An analysis plan addendum, proposed and not yet run (`docs/analysis_plan.md`, \"Addendum — proposed, not yet run
  (2026-11-28)\").
- Steps 19 to 24 run in `run_all.py` (the activation inventory, the overlap display, the cause-quality checks, the
  single-report sensitivity, the storm inventory and the external headline check), and the reproduction tests compare
  their outputs byte for byte.
- `datapackage.json` documents the new tables: the six in `data/derived/`, the citations log, `storm_inventory.csv`,
  `dirs_activations.csv`, `sensitivity_single_report_counties.csv`, `changes_4_0_0_results.csv` and
  `manual_downloads_needed.csv`.
- `ERRATA.md`'s generated section: every value printed on the page that changed in 4.0.0, found by code
  (`code/src/errata_check.py`), with a test that fails if one is missing.
- The one-version-switch test (`test_one_version_switch` in `code/tests/test_review_fixes_4_0_0.py`): the page's data
  version, `CITATION.cff`, `.zenodo.json` and the site's repository links name the same release, and no link targets a
  branch.

### Changed (documentation)
- The datasheet gives a contact and the disclosure, which the README and the page share: \"Unfunded work on public
  data. The views are the author's alone.\" It names chapters by their `results.json` keys.
- The versioning policy is stated exactly (top of this file).
- The regulatory timeline (DATASHEET, CODEBOOK, README): FCC 24-5's rule took effect on April 11, 2024, with compliance
  required from February 20, 2025; FCC 26-34 is in effect from June 30, 2026, except its revised reporting list (47 CFR
  4.18), which is delayed.
- The cause-field limitations (DATASHEET): the carry-over check reported plainly; Delta's and Zeta's high damage shares
  remain unexplained.
- One report count: 178 reports in scope, with a note for 174 (those with county rows in the study states), 176 (the
  per-storm sum; Ida and Nicholas share two reports) and 177 (those that print a headline percent).
- `AI_ASSISTANCE.md`: the author set the questions, the ground rules and the analysis plan, and made or approved the
  analytical decisions; the second extraction and the pre-release reviews were run by AI review agents, not people;
  nothing has been peer reviewed, and a hand-keyed validation sample is planned.
- `LICENSE-DATA.md`'s scope covers `data/derived/`, the tables in `docs/` and the citations log (except the quotations
  in it, which are the sources' own words).
- DATASHEET corrections: the reconciliation pass rates, the Virginia rows, the reporting-regime limitations, what
  `run_all.py` does not rebuild and why, and the second extraction and the reviews named as the work of AI review
  agents.
- The release procedure (`docs/update_procedure.md`, section 6): every archived file cites the concept DOI with the
  version number, and the version DOI, minted by Zenodo at the release, is set only in the site.
- The storm inventory (`docs/storm_inventory.csv`, step 23): the six Pacific-basin activations (Super Typhoons Bavi,
  Sinlaku and Mawar; Hurricane Lane; Tropical Storm Hilary; Hurricane Lowell) are out of scope, outside the
  Gulf/Southeast study region, and not pending a manual download; Mawar keeps its note that public reports stopped at
  the Guam governor's request. Their pages leave `docs/manual_downloads_needed.csv`, `docs/STORM_COVERAGE.md` and the
  gap audit list the five Atlantic events still pending (Matthew, Henri, Lee, Ernesto, Sandy), and
  `code/tests/test_storm_inventory.py` keeps a typhoon or Pacific storm from being pending or a candidate module.

## [3.2.1] - 2026-11-27

Launch fixes from a review run by AI review agents (`AI_ASSISTANCE.md`). **No published number changes**: every
value in `data/analysis/` and `data/input/` is the same as in 3.2.0 (the reproduction test compares them).

### Fixed
- CI on `main` failed on both platforms after the 3.2.0 DOI commit (e0a4885): `code/tests/test_build_page.py` still
  pinned the 3.1.1 DOI. The test now reads the version DOI from `CITATION.cff`.
- `data/analysis/results.json` is strict JSON: the 30 `NaN` values (`chapter_9.storms`: `t50`, `t90` and `t90_best`
  where a storm never reached the threshold) are written as `null`, and the file is written with LF line endings on
  every platform (Windows builds wrote CRLF, so its hash depended on the platform). A format fix, not a number change:
  every value is the same.
- `datapackage.json`: hashes updated; the Parquet resource also carries its hash as a field. Frictionless does not
  check a Parquet hash, so the build and `code/tests/test_datapackage.py` check every resource's hash.
- The page's audit trail shows each `docs/decisions.md` entry word for word; it had cut names and, with them, words
  from eight entries. `DEVIATIONS.md` lists, with the corrections, the entries a correction refers to.

### Changed (documentation)
- The README and `DATASHEET.md` take the page's corrected citations (APA 7, each checked against its DOI or official
  page; Reed and Wang's full title, Du's initial and volume) and the reworded rule-period label for P3 ("Mandatory DIRS,
  with FCC 26-34 in effect from 2026-06-30; its revised reporting list, 47 CFR 4.18, not yet in effect"; the stored
  label is unchanged until the next major version).
- The version 3.2.0 DOI (10.5281/zenodo.24542647) in `CITATION.cff` and the README, added after its release.

## [3.2.0] - 2026-11-25

Adds context tables, external checks and documentation. No published value changes: every file published in
3.1.1 under `data/analysis/` and `data/input/` is byte for byte the same, `results.json` included (the reproduction
test compares them). The new tables are exploratory, under analysis plan addendum 4.x-1
(`docs/{ADDENDUM_FILE.split('/')[-1]}`, committed on its own as
`docs/analysis_plan_addendum_4x_as_committed_{ADDENDUM_COMMIT}.md` with its SHA-256 before any of its sources was
downloaded or any value computed); the page describes them and draws no new finding from them.

### Fixed
- Step 3 read the cable and wireline figure of Hurricane Michael's reports of October 21 to 24, 2018 from a summary
  paragraph ("fell from 103,811 to 56,334 over the last three days"); it now reads the report's Cable Systems and
  Wireline section first, giving 56,334, 55,006, 50,387 and 45,506, with a test for this pattern. The figure is in no
  published file (the panel files have no cable and wireline column), so no published value changes; the new
  `context/dirs_cable_wireline.csv` has the section figures.

### Added
- `data/analysis/context/dirs_cable_wireline.csv` (step 17): cable and wireline subscribers out per report and area,
  read from the reports' Cable Systems and Wireline section in all four printed forms, including the state rows of
  Michael, Florence, Barry, Dorian, Zeta, Ida and Ian, with a check of each printed previous-day figure against the
  previous report.
- `data/analysis/context/fema_ia_county_storm.csv` and `fema_ia_set_aside.csv` (step 16): FEMA Individual Assistance
  by storm and county from OpenFEMA RI-IHP v2 and Housing Assistance Renters v2 (inputs in `data/input/fema_ia/`).
- `data/analysis/context/hazard_ncei_county_storm.csv` and `hazard_ncei_storm_summary.csv` (step 18): NCEI Storm Events
  surge, flood and wind flags by storm and county; damage from county events, and damage from zone events in separate
  `zone_..._unallocated` columns with `zone_n_counties` (never to be summed across counties; a rule changed after a
  value was seen, logged as a deviation). Zones mapped with NWS `bp16ap26.dbx` (`data/input/nws/`). The NCEI files are
  not redistributed; the reproduction test compares these tables only when they are supplied.
- External checks (step 15b; `docs/external_validation.md`, `data/analysis/validation/`): the FCC's report on
  Hurricane Michael (DOC-357387A1), {michael_summary()['n']} figures; Olukola et al. (2026), Helene and Irma: the Helene
  peak (4,562 sites out) and sites in the reporting area (37,717) and Irma's peak (4,370) match an independent
  extraction exactly; FCC 21-99's Ida figures (699 sites out for power, 354 for damage and transport, from
  DOC-375367A1), which match the report's Louisiana totals and our county rows.
- `CODEBOOK.md`: which reports carry county-level cause columns, by storm, and the reporting-regime boundaries.
- Related work and a statement of what is new, in the README and `DATASHEET.md`; the datasheet's limitations add the
  zone-to-county mapping.
- `.zenodo.json`: subjects from the Library of Congress Subject Headings, each URI checked on id.loc.gov
  (`code/manifest/subjects.csv`), and two related identifiers (Du 2024; StEER PRJ-3709).
- `docs/scoping_4x.md`: the sources considered, with what was and was not verified.

### Not changed
- The high-water-mark columns planned in the scoping are left out: both USGS sources (STN and the ScienceBase
  catalog) refused automated requests (HTTP 403). To be revisited in 4.x.

## [3.1.1] - 2026-11-25

Documentation and metadata only. No file under `data/` changes, and no number.

### Added
- `.zenodo.json`: the Zenodo archive's metadata, written by the build from `CITATION.cff` (title, creator with ORCID,
  licence CC-BY-4.0, keywords, version, date) and the README's summary, with upload type dataset and the related
  identifiers in `code/manifest/related_identifiers.csv`, each checked before it was added (the table says how and
  when): the page (isDocumentedBy); Olukola et al. 2026, Brelsford et al. 2024, EAGLE-I on figshare (version 4, the
  files used), FCC 22-50, DA 25-74, FCC 26-34 and the FCC's 2017 season report (references); the FCC's Past Response
  Efforts page (isDerivedFrom). Zenodo uses `.zenodo.json` instead of `CITATION.cff` when it archives a release.
  `code/tests/test_zenodo_json.py` validates it against Zenodo's legacy deposit schema (saved in `code/tests/schemas/`
  with its source and SHA-256) and checks it against `CITATION.cff`; `CONTRIBUTING.md` explains it.
- `DATASHEET.md`, following Gebru et al.'s "Datasheets for Datasets": motivation, composition, collection,
  preprocessing, uses (with uses not supported and known limitations), distribution and maintenance, every number
  generated from `results.json` or the data. Linked from the README and the page's methods, and listed in
  `datapackage.json`.
- The version 3.1.0 DOI (10.5281/zenodo.24534469) in `CITATION.cff` and the README, added after its release.
- The page was restructured (November 25, 2026) and numbers its chapters 1 to 12; a table in the README and
  `CODEBOOK.md` maps each page chapter to its `results.json` key (the keys are unchanged) and to its earlier number.

### Changed
- Keywords (`CITATION.cff`, `.zenodo.json`): FCC DIRS, cell site outages, hurricanes, telecommunications resilience,
  power outages, EAGLE-I, disaster recovery, public records.
- `ERRATA.md` is for readers: one row per change to a published number, by version (what changed, before and after,
  why), from the CORRECTION entries that changed published data (`code/manifest/errata.csv`, checked word for word
  against `docs/decisions.md`). Process corrections stay in `docs/decisions.md` only.
- Dependabot proposes updates to the GitHub Actions only: CI installs from `requirements.lock`, so pip update pull
  requests would pass without testing the new versions (`CONTRIBUTING.md`, Updating packages).
- README: the page's wording on what the FCC's counts measure replaces "A site out is a site out", and a note says
  how much `clean_rows(level="strict")` keeps.

### Note on Zenodo record 24536066
- A release published too early, under the tag "3.1.1" on an earlier documentation commit (a024407), was archived
  by Zenodo as record 24536066 (10.5281/zenodo.24536066). It holds that commit's snapshot: its data are identical to
  3.1.0, and it has neither `.zenodo.json` nor `DATASHEET.md`. Version 3.1.1 is the release under the tag `v3.1.1`.
  The decision log records this as a correction to the release process; no data changed.

## [3.1.0] - 2026-11-25

Usability and maintenance. No published number changes: `dirs_county_day.csv`, `storms.csv`, the validation tables
and `results.json` are as in 3.0.0 (the reproduction test compares them), and the analysis-ready panel differs only by
its new column.

### Added
- External validation against the FCC's own summary, the 2017 Atlantic Hurricane Season Impact on Communications
  report (DOC-353805A1, August 2018; now in `data/input/rules/`). Every county or state figure it gives for Harvey and
  Irma ({ev["n"]}) is transcribed with its page in `code/manifest/external_fcc_2017_report.csv` and compared with the
  matching report by the new step `code/src/15_external_validation.py`: {ev["match"]} match, {ev["match after truncation"]}
  match once the FCC's dropped decimals are allowed for, {ev["consistent"]} is consistent with a figure given in words,
  {ev["differs"]} differ and {ev["no panel field"]} cannot be compared (switching centers, PSAPs, broadcast stations,
  providers' filings). Every difference is explained or marked as not explained, and none points to an error in the
  panel. Table: `data/analysis/validation/external_validation_fcc_2017.csv` and `docs/external_validation.md`; summary
  in the README and the page's methods. No data were changed because of it.
- `days_since_day0` in the analysis-ready panel: the documented name for `days_since_landfall` (same values), since
  day 0 is not always a landfall. `days_since_landfall` stays as a deprecated alias until 4.0.0.
- `clean_rows(panel, level="standard" | "strict")` in `code/src/load.py`, documented in `CODEBOOK.md` (Cleaning
  levels): which rows each level drops and why.
- `examples/quickstart.ipynb`: loads the panel and rebuilds two headline figures, the recovery curves with the
  median time to 50% restored (chapter 4) and the pooled cause shares (chapter 5), checking each against
  `results.json`. CI runs it with nbmake.
- `CONTRIBUTING.md`; a "Report a data error" issue form (`.github/ISSUE_TEMPLATE/data_error.yml`: storm, report DOC,
  county, what is wrong, evidence); `ERRATA.md`, generated from the CORRECTION entries of `docs/decisions.md`.
- CI: a monthly scheduled run (the 1st of each month), a ruff lint step (`ruff.toml`: pyflakes and the pycodestyle
  error and warning rules) and the notebook check. Dependabot (`.github/dependabot.yml`) proposes updates to the
  Actions and the Python packages weekly.
- `docs/restructure_plan.md`: the package layout planned for 4.0.0. No file is split or moved in this release.

### Changed
- `load_panel()` parses `report_date` and `dirs_activation_date` as dates (pandas datetime64, no time zone), from
  the CSV and the Parquet alike; they were text. Comparisons with "YYYY-MM-DD" strings still work; string methods on
  those two columns no longer do.
- Every GitHub Action is pinned to a commit SHA, at its current release: checkout v7.0.1, setup-python v7.1.0 and
  upload-artifact v7.0.2 (from v4, v5 and v4; they run on Node.js 24, which GitHub-hosted runners support). None of
  their breaking changes touches this workflow, and CI confirms the build artifacts still upload.
- `requirements.txt` adds matplotlib (already a dependency), nbmake, ipykernel and ruff; `requirements.lock` is
  regenerated, and no version already pinned changes.
- Lint fixes, with no change in behavior: unused imports and variables removed, a constant moved below the imports,
  a lambda given a name, one ambiguous variable renamed, f-strings without placeholders made plain strings.
- The version 3.0.0 DOI ({version_dois().get("3.0.0", "")}) in `CITATION.cff` and the README (added after its
  release).

### Note on the 3.0.0 archive
- The 3.0.0 archive on Zenodo ({version_dois().get("3.0.0", "")}) holds a decision log (`docs/decisions.md`) that
  predates two wording fixes made on main after the release: the display-rounding correction entry now names only
  Nicholas's site-days lost (114 to 115), and the word "correction" in a notes entry is in lower case, so that entry is
  no longer listed among the page's corrections. Main also adds a log entry for the 3.0.0 release itself. No number
  differs. This release's archive carries the fixed log.

## [3.0.0] - 2026-11-24

A major version, as this file's rule requires, because published numbers change. Two parts: corrections to how
the FCC's reports and notices were read, which change published numbers, and engineering hardening, which changes
no finding.

### Correction: Harvey Sep 4-5, 2017 table layout

The Harvey correction, and the corrections that followed from rechecking every report and notice after it: two
restored reports (Harvey Sep 3 and Nate, 2017), the reporting areas read from the FCC's notices (several storms),
and one county name.

- The FCC's Harvey reports for Sep 3, 4 and 5, 2017 print the previous day's sites out and % out before today's. The
  parser had read the previous day as the report's own figures, and put today's count and % into the damage and
  transport columns. It now detects the two-day header and reads today's columns. Tests from the reports' own text:
  `code/tests/test_two_day_layout.py`.
- Two parser misses had kept four Harvey reports' totals from being read, so they were never reconciled: Sep 3-5
  print "Total" rather than "TOTAL", and in Aug 28 the page-footer pattern took "TOT" from the TOTAL line after it
  (any three capitals counted as a time zone). Both are fixed. A sweep of every report, in its text and its PDF,
  finds no other total line left unread; against the 2.1.0 parser only these four Harvey reports change. No report
  is flagged `no_printed_totals` any more (three reports in use had been, all through these misses).
- Two new checks stop the build, for every report: a count that is not a whole number, and a previous-day column
  that differs from the previous day's report for the same county. Only Harvey Sep 3-5 print a previous-day column,
  and every one matches.
- With their totals read, Sep 4 and Sep 5 print a Texas total of 4,200 sites served over county rows that add up to
  4,199 (the same rows as Sep 3, which prints 4,199). Recorded as checked FCC inconsistencies
  (`code/manifest/known_fcc_inconsistencies.csv`, kind `state_total`; the rows' sum is used, the printed value kept);
  the reports' status is `known_fcc_inconsistency`, which outranks a flag.
- Restored after the parser fix: Harvey Sep 3, 2017, whose Matagorda and San Patricio rows are broken in both its
  text and its PDF, is kept because a new rule counts a row as confirmed (and flags it) when the next report's
  previous-day column reprints it exactly, as Sep 4 does for all 13 of Sep 3's counties. Nate, Oct 9, 2017, which
  prints no headline %, is kept because a missing headline is now a flag (`headline_missing`), not an exclusion,
  where the rows are confirmed and the printed totals reconcile. Nate joins the peak tables; with one report it is
  left out of the recovery summaries, as Nicole is. Its BDC release (the earliest, as for every storm before 2022)
  is added to `storm_releases.json` from the saved release list, with no new download.
- Notice areas: the reader of the FCC's DIRS notices had glued text onto some county names ("Wharton Note that
  ...", "York Washington D.C: ...", "Baton Rouge (East)", footnote digits, a sentence read as a name, two names with
  no comma), so those counties counted as outside the storm's reporting area. Fixed, with tests from the real
  notices (`code/tests/test_notices.py`) and one checked correction (`code/manifest/notice_name_corrections.csv`).
  Every notice county name in the study states now matches a Census county (ignoring spacing and punctuation) or a
  listed FCC misspelling. Reports
  with counties outside the notice area go from 16 to 9; validation from 134 flagged and 36 ok to 126 and 44. No
  headline result changes.
- County names: a name broken across lines in Harvey Sep 3's table ("MATAGORD A") takes the spelling of the
  report's own county list ("MATAGORDA"). A build check requires every county name in the panel to match its
  report's list, a checked spelling variant (`code/manifest/county_spelling_variants.csv`: three misspellings in
  the FCC's lists) or, for a county in the table but not the list, its Census name.
- Counts: storms {N_STORMS_210} to 22, reports in use 167 to 169, excluded reports 7 to 5.
- Numbers that change (2.1.0, then 3.0.0): the median peak share 10.3% to 9.8%; Harvey's site-days lost 1,474 to
  1,424 and its share restored by its last report 74.8% to 74.0%; the median site-days lost 2,124 to 2,099; sites
  still out in the FCC's last report 1,883 in 21 storms to 1,887 in 22 (Harvey 70 to 73); the power vs. cell order
  (cell first 158 to 159, undetermined 148 to 147); chapter 7's and chapter 8's model estimates move slightly
  (inside 64 knots 47.9 to 48.4; SVI Q4 interval 0.90 to 1.46 becomes 0.90 to 1.45); validation counts and the
  chapter 14 report card; and figures counted over storm-counties (chapter 9's P0 row, the map's county-reports,
  chapter 7's calibration table). Every per-storm bootstrap interval is also recomputed with the stable seed below.
  The main changes are in
  `docs/decisions.md` (2026-11-24) and on the page's Corrections list; `data/analysis/results.json` holds every
  value. No finding's wording changes.
- A displayed number that is an exact half now rounds up, as the page's rule states (it had been stored just below
  the half): Nicholas's site-days lost 114 to 115. (Harvey's site-days lost is now 1,424 after the correction, and
  Irma's peak interval is recomputed with the stable seed.)

### Engineering hardening (no change to findings)
- Each storm's bootstrap seed is a stable hash of the global seed, the analysis stream and the storm key, not its
  position in date order, so adding or removing a storm never changes another storm's numbers
  (`code/tests/test_storm_seeds.py`). This recomputes every per-storm interval once (chapters 3 to 6); no estimate
  changes.
- `results.json`: every float is written to 10 significant digits, so last-bit differences between platforms' math
  libraries do not show. Apart from the correction above, every number is within a relative 1e-9 of 2.1.0. The
  reproduction test and the version 1 results test compare numbers with a relative tolerance of 1e-8 (with an
  absolute floor of 1e-12 for values that are zero up to floating-point noise) and text exactly (the version 1
  test's SHA-256 fingerprints are replaced by a snapshot of the values, `code/tests/snapshots/v1_results.json`). The panel, storm and validation CSVs are still compared byte for byte.
- Counts are written as integers (42, not 42.0) in `dirs_county_day.csv` (sites_served, sites_out, the three cause
  columns, on_backup_power, out_unattributed, out_overattributed), `storms.csv` (n_reports, n_counties) and
  `validation/validation_dirs.csv` (sites_unattributed, sites_overattributed); `datapackage.json` types them as
  integers. `out_overattributed` no longer has -0.0 values (they are 0); the codebook note about -0.0 is removed.
- `datapackage.json` validates with frictionless (0 errors): `created` is a full ISO 8601 date-time and the profile
  is `data-package` (results.json, the Parquet file and the plan file are not tables). Checked as a build step and by
  `code/tests/test_datapackage.py`; `frictionless` added to `requirements.txt`.
- New: `data/analysis/panel_analysis_ready.csv` and `.parquet`, the county-report panel (same rows and order as
  `dirs_county_day.csv`) joined with every covariate the analysis uses (EAGLE-I values and coverage flags, exposure,
  wind zone, day 0, SVI, ACS, and the BDC release, provider counts and chapter 13 group). Written by the new step
  `code/src/12b_analysis_ready.py`; documented in `datapackage.json` and `CODEBOOK.md`; loaded with `load_panel()` in
  the new `code/src/load.py`.
- New: continuous integration (`.github/workflows/ci.yml`): on every push, on ubuntu-latest and windows-latest with
  Python 3.13, install the locked environment, run the tests, validate `datapackage.json`, run `run_all.py`, then run
  the reproduction tests. CI badge in the README.
- New: `requirements.lock`, every package including dependencies pinned with SHA-256 hashes (uv pip compile,
  universal), alongside `requirements.txt`.
- Every test that needs `build/` skips with a reason ("run python run_all.py first") on a fresh clone; two tests that
  looked for build outputs in the wrong folder (and so always skipped here) now find them.
- Warnings: NumPy's 'generic' timedelta deprecation (steps 6 and 8) is fixed, and the expected 'invalid value
  encountered in subtract' from bootstrap draws that never reach a threshold (inf - inf inside NumPy's percentile
  interpolation; the bound is reported as none, as before) is no longer printed.
- A methods note wherever intervals appear (README, `CODEBOOK.md`, and the page's captions, How to read it and
  methods): the county bootstrap treats counties within a storm as independent, so those intervals may be somewhat
  narrow. A note on the method, not a change to any result.
- `storms.csv` is written by step 9; `run_all.py` no longer writes it separately.
- Documentation: `CODEBOOK.md` names the interval fields `ci_low` and `ci_high` (it said `lo` and `hi`); the 2.1.0
  entry below gives version 2.0.0's DOI (it had given 2.1.0's); the version 2.1.0 DOI
  ({version_dois().get("2.1.0", "")}) is in `CITATION.cff` and the README.

## [2.1.0] - 2026-11-23

### Added
- Chapter 14, "How complete are the FCC's public reports?" (exploratory: a descriptive summary of the existing
  validation results; addendum entry V2.1-1, committed before it was computed). For each storm and each year:
  reports with cause columns, causes short of or above sites out, headline mismatches, missing state totals, counties
  in the table but not the county list, counties outside the notice area, the backup-power column, and excluded
  reports, each with its denominator, plus a one-line summary per year. New key `v2_1_1_report_card` in
  `results.json`, written by `code/src/12_v2_analysis.py report_card` from the validation outputs; no new data.
- The Zenodo DOIs (concept {dois()[0]}; version 2.0.0: {version_dois()["2.0.0"]}) in `CITATION.cff` and the README, with a DOI
  badge and a How to cite section.
- `docs/update_procedure.md`: how a new season and a new version are added and released.

### Changed
- `code/src/11_build_page.py` (the page builder, not run by `run_all.py`): chapter 14; the page's How to cite box,
  Dataset metadata and Reproduce it links; the site's old code folder is replaced by a pointer to this repository.

### Unchanged
- Every input, the panel, the storm table, the validation tables, and every other key of `results.json`.

## [2.0.0] - 2026-11-23

First release of this repository. The analysis is version 2 of the page.

### Added
- Version 2 analyses (chapters 10-13): sites still out in the FCC's last report, sites on backup power, power vs. cell
  timing, network redundancy from FCC Broadband Data Collection provider counts; the county lookup and the map.
- Inputs with provenance (`data/input/INPUTS.csv`), `datapackage.json`, `CODEBOOK.md`, `SOURCES.md`,
  `DEVIATIONS.md`, `CITATION.cff`, and `run_all.py`, which rebuilds the panel and `results.json` from `data/input`.
- The analysis plan as committed, with its SHA-256.

### Unchanged
- Every version 1 result (chapters 1-9); a test fails if one changes.

## [1.0.0] - 2026-11-22

Version 1 of the page (chapters 1-9) and the panel, published with the page's code snapshot.
""")


def licenses(T: Path) -> None:
    write(T / "LICENSE", """MIT License

Copyright (c) 2026 Timothy D. Spivey

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
""")
    write(T / "LICENSE-DATA.md", """# Data license

The author's data in this repository (everything in `data/analysis/`, `data/derived/` and `data/modules/`, the tables in `docs/`
(`docs/*.csv`), the citations log `data/raw/why_citations_*.csv` except the quotations in it, which are the sources'
own words, the derived files in `data/input/` marked "derived" or "modified" in `data/input/INPUTS.csv`,
`datapackage.json` and `CODEBOOK.md`) are licensed under the
Creative Commons Attribution 4.0 International license (CC BY 4.0):
https://creativecommons.org/licenses/by/4.0/ (legal code: https://creativecommons.org/licenses/by/4.0/legalcode).

Attribute: Timothy D. Spivey, "When the Network Goes Dark" data, version """ + VERSION + """ (2026). See `CITATION.cff`.

The third-party inputs in `data/input/` keep their own terms, listed with the exact attribution for each in
`SOURCES.md`. U.S. federal government works (FCC, Census, NOAA/NHC, CDC/ATSDR, FEMA) are in the public domain in the
United States; EAGLE-I files are CC BY 4.0 from ORNL/DOE.

The code (`code/`, `run_all.py`) is under the MIT License in `LICENSE`.

---

The full legal code follows, unmodified, as published by Creative Commons at
https://creativecommons.org/licenses/by/4.0/legalcode.txt (retrieved 2026-11-23; SHA-256 in
`code/manifest/downloads.csv`).

```text
""" + (RAW / "licenses" / "cc-by-4.0-legalcode.txt").read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n")
          + "\n```\n")


def ai_statement(T: Path) -> None:
    write(T / "AI_ASSISTANCE.md", """# AI assistance

The code and documentation in this repository were written with the help of an AI coding assistant (Claude Code,
by Anthropic) working under the author's direction. The author set the questions, the ground rules and the analysis
plan, and made or approved the analytical decisions; a few classification and data-handling choices were made by the
assistant and are marked as such in `docs/decisions.md`, which records who proposed and who chose each one.

The second extraction and the pre-release reviews were run by AI review agents, not people; nothing has been peer
reviewed, and a hand-keyed validation sample is planned.

Every number in `data/analysis/` is generated by the code here from the public inputs in `data/input/`, and
`code/tests/test_reproduction.py` checks that the code reproduces the published files. The assistant had no access to
any non-public data.
""")


def sources_md(T: Path, idx: pd.DataFrame) -> None:
    def when(prefix):
        w = idx[idx.path.str.startswith(prefix) & (idx.retrieved_utc != "")].retrieved_utc
        if not len(w):
            return ""
        return (f"{w.min()[:10]}" + ("" if w.min()[:10] == w.max()[:10] else f" to {w.max()[:10]}")
                + f" (UTC; first file {w.min()[11:16]} UTC)")

    def span(prefix):
        w = idx[idx.path.str.startswith(prefix) & (idx.retrieved_utc != "")].retrieved_utc.sort_values()
        return f"{w.iloc[0]} to {w.iloc[-1]}" if len(w) else ""

    dirs = idx[idx.path.str.startswith("data/input/dirs/")]
    n_docs = dirs.doc_id.nunique()
    nhc = idx.set_index("path").loc["data/input/nhc/hurdat2-1851-2025-092326.txt"]
    eag = ", ".join(EAGLEI_FILES)
    text = f"""# Sources and attribution

Every input file, with its URL, retrieval time (UTC) and SHA-256, is listed in `data/input/INPUTS.csv`. Downloads
followed one rule: approved sources only, one request at a time at least 3 seconds apart, a generic User-Agent, and
no retry after a refusal.

## FCC Disaster Information Reporting System (DIRS)

Federal Communications Commission, Public Safety and Homeland Security Bureau. *Communications Status Report for
Areas Impacted by* [storm], {n_docs} reports, 2017-2026, each cited by its EDOCS DOC number and date in
`data/input/INPUTS.csv` and `code/manifest/dirs_reports.csv` (https://docs.fcc.gov/public/attachments/DOC-<number>.pdf
and .txt). Retrieved {when('data/input/dirs/')}. U.S. government work; public domain in the United States.
The FCC's DIRS notices (activation, area changes, deactivation) are in `data/input/notices/`.

Every report from 2018 on carries this caveat: "The number of cell site outages in a specific area does not
necessarily correspond to the availability of wireless service to consumers in that area." The 2017 reports carry no
such caveat, but the same limit applies.

Rules cited for dates: FCC 22-50 (Mandatory Disaster Response Initiative, adopted June 27, 2022;
`data/input/rules/FCC-22-50A1_Rcd.pdf`), compliance from May 1, 2024 per the FCC's MDRI page
(https://www.fcc.gov/node/254876, accessed November 23, 2026; the formal compliance notice was not retrieved);
FCC 24-5 and DA 25-74 (mandatory DIRS from February 20, 2025; Federal Register 2025-00495); FCC 26-34 (adopted
May 20, 2026; Federal Register 2026-13155, 91 FR 39516, June 30, 2026; `data/input/rules/FCC-26-34A1.txt`).

## FCC Broadband Data Collection (counts only)

FCC Broadband Data Collection public data (National Broadband Map, https://broadbandmap.fcc.gov/data-download) were
obtained through the FCC's Public Data API under the FCC API terms of service accepted for the account, and are used
for provider counts only; no provider is named and the files are not redistributed. What is published here is
`data/input/bdc/bdc_county_provider_counts.csv` (counts by county and release, derived by `code/src/06e_bdc_counties.py`
and `06f_bdc_counts.py`) and the list of files used (`provider_summary_files.csv`, `storm_releases.json`).

## ORNL/DOE EAGLE-I

Brelsford, C., et al. (2024). A dataset of recorded electricity outages by United States county 2014-2022.
*Scientific Data*, 11, 271. https://doi.org/10.1038/s41597-024-03095-5.
Data: figshare, https://doi.org/10.6084/m9.figshare.24237376 (version 4, published 2026-02-25), files
eaglei_outages_2017.csv to eaglei_outages_2024.csv, {eag}; licence CC BY 4.0, read from the figshare record of
version 4 on 2026-11-22 (the record that holds these file IDs; `code/manifest/eaglei_files.csv`). The 2025 release
(https://doi.org/10.13139/ORNLNCCS/3012826) was not used.
Modified: aggregated to county at report times. `data/input/eaglei/eaglei_extract.parquet` keeps only the study
counties and storm windows; `MCC.csv` and `coverage_history.csv` are unmodified. The year files are not
redistributed. Retrieved {when('data/input/eaglei/')}.

## CDC/ATSDR Social Vulnerability Index

Centers for Disease Control and Prevention/ Agency for Toxic Substances and Disease Registry/ Geospatial Research,
Analysis, and Services Program. CDC/ATSDR Social Vulnerability Index 2022 Database United States.
https://www.atsdr.cdc.gov/placeandhealth/svi/data_documentation_download.html Accessed on {when('data/input/svi/')}.

## OpenFEMA

This product uses the Federal Emergency Management Agency's OpenFEMA API, but is not endorsed by FEMA. The Federal
Government or FEMA cannot vouch for the data or analyses derived from these data after the data have been retrieved
from the Agency's website(s).
Dataset: Disaster Declarations Summaries v2, https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries, accessed
{span('data/input/fema/')} (UTC). Used as context only (`fema_declared`); no result uses it.

Datasets (v3.2.0): Registration Intake and Individuals Household Program (RI-IHP) v2,
https://www.fema.gov/api/open/v2/RegistrationIntakeIndividualsHouseholdPrograms, and Housing Assistance Program Data -
Renters v2, https://www.fema.gov/api/open/v2/HousingAssistanceRenters, one query per disaster number, accessed
{span('data/input/fema_ia/')} (UTC). Context only (`data/analysis/context/`); no result uses them.

## NOAA NCEI Storm Events (v3.2.0)

NOAA National Centers for Environmental Information, Storm Events Database, bulk details files
`StormEvents_details-ftp_v1.0_d2017_c20261119.csv.gz` to `..._d2026_c20261119.csv.gz`,
https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/, retrieved 2026-11-25 (SHA-256 of each in
`code/manifest/downloads.csv`). No licence or use statement was found on the pages read, so the files are not
redistributed; only the derived county table is published. The 2026 file holds events through August 2026.
Zones are mapped to counties with the NWS zone-county correlation file `bp16ap26.dbx`
(https://www.weather.gov/gis/ZoneCounty, `data/input/nws/`, retrieved {when('data/input/nws/')}; U.S. government work).

## FCC report on Hurricane Michael (v3.2.0)

FCC Public Safety and Homeland Security Bureau (2019). *October 2018 Hurricane Michael's Impact on Communications:
Preparation, Effect, and Recovery*. Report and Recommendations, PS Docket No. 18-339, DOC-357387A1,
https://docs.fcc.gov/public/attachments/DOC-357387A1.pdf (`data/input/rules/DOC-357387A1.pdf`). Used for the
external check in `docs/external_validation.md` only. U.S. government work.

## NOAA National Hurricane Center

Landsea, C. W., & Franklin, J. L. (2013). Atlantic hurricane database uncertainty and presentation of a new database
format. *Monthly Weather Review*, 141(10), 3576-3592. https://doi.org/10.1175/MWR-D-12-00254.1.
File: HURDAT2 Atlantic, `hurdat2-1851-2025-092326.txt` (1851-2025, NHC file version dated 2026-09-23 in its name),
{nhc.url}, retrieved {nhc.retrieved_utc[:10]}. Isaias 2026 (AL092026) best track from the NHC GIS archive,
`al092026_best_track.zip`. U.S. government work; public domain.

## U.S. Census Bureau

This product uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau.
American Community Survey 5-year estimates, 2018-2022 (households, population 65 and over, broadband subscription),
county level, from api.census.gov (the key is not stored; the logged URL has it redacted). 2020 county list
(`national_county2020.txt`), 2020 Gazetteer counties and the 2022 cartographic boundary file (1:500,000) from
www2.census.gov. Retrieved {when('data/input/census/')}.

## Software on the page

D3 7.9.0 and topojson-client 3.1.0 (ISC License), used by the page's map; not part of this repository.

## Related work cited on the page

Olukola et al. (2026), arXiv:2609.10944, is used on the page only as a check on Helene; its dataset is not
redistributed here.
"""
    write(T / "SOURCES.md", text)


# ---------------------------------------------------------------------------------------------- README --
PAGE_MAP = [  # page section (page order since the 2026-11-25 restructure), figures, results.json key, script
    ("Opening: Why this page exists, How to read it", "",
     "chapter_1, chapter_4, v2_1_public_record_misses, v2_2_backup_power, v2_3_power_cell_timing, "
     "v2_5_network_redundancy", "10_analysis.py, 12_v2_analysis.py"),
    ("Map: where cell sites were out", "storm map (hurricane-map.json)", "panel (dirs_county_day.csv)",
     "09_build_panel.py; map data written by 11_build_page.py"),
    ("The data", "", "chapter_1", "10_analysis.py"),
    ("1. Anatomy of a storm: Isaias", "fig-isaias-map: hurricane-isaias-map.csv; fig-isaias: hurricane-isaias-counties.csv",
     "chapter_2", "10_analysis.py (track: 07_nhc.py)"),
    ("2. How much goes dark", "fig-peaks: hurricane-peaks.csv", "chapter_3", "10_analysis.py"),
    ("3. How fast it comes back", "fig-curves: hurricane-recovery-curves.csv; fig-restored: hurricane-restored.csv",
     "chapter_4", "10_analysis.py"),
    ("4. Why sites go dark", "fig-causes: hurricane-causes.csv", "chapter_5", "10_analysis.py"),
    ("5. The power coupling (with Which comes back first: power or cell service?)",
     "fig-power-overlay: hurricane-power-overlay.csv; fig-power: hurricane-power-lags.csv",
     "chapter_6, v2_3_power_cell_timing", "10_analysis.py (EAGLE-I match: 06_eaglei.py); 12_v2_analysis.py v2_3"),
    ("6. Running on backup power", "", "v2_2_backup_power", "12_v2_analysis.py v2_2"),
    ("7. Exposure", "fig-zone: hurricane-wind-zone.csv; fig-distance: hurricane-distance.csv; "
     "fig-calibration (methods): hurricane-calibration.csv", "chapter_7", "10_analysis.py (exposure: 07_nhc.py)"),
    ("8. Social vulnerability", "fig-svi: hurricane-svi-wait.csv", "chapter_8", "10_analysis.py (SVI: 08_fema_svi_bdc.py)"),
    ("9. Mobile providers", "", "v2_5_groups, v2_5_network_redundancy",
     "12_v2_analysis.py v2_5_groups v2_5 (counts: 06e, 06f)"),
    ("10. Where the reports stop", "fig-coverage: hurricane-coverage-heatmap.csv", "chapter_1 (heatmap), "
     "v2_1_public_record_misses", "10_analysis.py; 12_v2_analysis.py v2_1"),
    ("11. How complete the reports are", "", "v2_1_1_report_card; validation/external_validation_fcc_2017.csv",
     "12_v2_analysis.py report_card (from the validation outputs); 15_external_validation.py"),
    ("12. Did the rules help?", "", "chapter_9", "10_analysis.py"),
    ("What it adds up to", "", "chapter_4 to chapter_9, v2_1_public_record_misses, v2_2_backup_power, "
     "v2_3_power_cell_timing, v2_5_network_redundancy, v2_1_1_report_card; validation/external_validation_fcc_2017.csv",
     "11_build_page.py (each number taken from its chapter; tested)"),
    ("Look up a county", "county lookup (hurricane-county-lookup.json)", "panel", "11_build_page.py"),
    ("Methods (with the Audit trail)", "validation tables", "chapter_1, validation/*.csv",
     "04_validate_dirs.py, 10_analysis.py, 15_external_validation.py"),
]
# results.json key of each page chapter block (11_build_page.PARTS gives the block, its page number and its title)
BLOCK_KEYS = {1: "chapter_1", 2: "chapter_2", 3: "chapter_3", 4: "chapter_4", 5: "chapter_5", 6: "chapter_6",
              7: "chapter_7", 8: "chapter_8", 9: "chapter_9", 10: "v2_1_public_record_misses", 11: "v2_2_backup_power",
              12: "v2_3_power_cell_timing", 13: "v2_5_network_redundancy", 14: "v2_1_1_report_card"}


def chapter_table() -> list:
    """Page chapters (numbered 1 to 12 since the 2026-11-25 restructure) and their results.json keys, which did not
    change, with each chapter's number on the page before. Generated from the page builder's chapter list."""
    step11 = importlib.import_module("11_build_page")
    rows = [("The data (unnumbered)", "chapter_1", "1. The question and the data (its heatmap is now in 10)")]
    for _, chapters in step11.PARTS:
        for num, title, block, _, exploratory in chapters:
            keys = BLOCK_KEYS[block] + (", v2_5_groups" if block == 13 else "")
            before = f"{block}"
            if block == 6:
                keys += ", v2_3_power_cell_timing"
                before = "6 (and 12, now a subsection)"
            if block == 10:
                keys = "v2_1_public_record_misses, chapter_1"
                before = "10 (its heatmap was in 1)"
            rows.append((f"{num}. {title}" + (" (Exploratory)" if exploratory else ""), keys, before))
    return (["| Page chapter | results.json key (unchanged) | Chapter number on the page before |", "|---|---|---|"]
            + [f"| {a} | `{b.replace(', ', '`, `')}` | {c} |" for a, b, c in rows])


RUN_ORDER = [
    ("01_check_manifest.py", "", "4.0.0: the report manifest; fails on any report whose status is not ok, excluded or "
                                 "out_of_scope"),
    ("02b_reporting_areas.py", "", "each storm's reporting area from the FCC notices (rewrites code/manifest tables; "
                                   "the test checks they are unchanged)"),
    ("03_parse_dirs.py", "", "parse every DIRS report (text first, PDF fallback) into county rows and totals"),
    ("04_validate_dirs.py", "", "reconcile county rows with each report's printed totals; validation tables"),
    ("05_fips.py", "", "county names to FIPS"),
    ("06_eaglei.py", "", "match EAGLE-I (from the published extract) to each report's as-of time"),
    ("07_nhc.py", "", "tracks, wind radii, distance to track, day 0"),
    ("08_fema_svi_bdc.py", "", "ACS, SVI and OpenFEMA declarations (from the stored files; no request is made)"),
    ("09_build_panel.py", "", "the panel, the storm table and dirs_county_day.csv"),
    ("25_wireline_psap.py", "", "5.0.0: the cable/wireline and PSAP module, first extraction, and its inventory, from "
                                "the stored report PDFs (to build/modules/wireline_psap and build/docs)"),
    ("26_wireline_psap_second.py", "", "5.0.0: the module's second extraction, coded separately (to "
                                       "build/modules/wireline_psap/second_extraction)"),
    ("27_wireline_psap_check.py", "", "5.0.0: the module's checks: the two extractions row by row, printed totals and "
                                      "previous-day figures, FCC narrative figures (to build/modules/wireline_psap)"),
    ("17_cable_wireline.py", "", "v3.2.0, rebuilt in 5.0.0: context/dirs_cable_wireline.csv from the module's checked "
                                 "table (no extraction of its own); before step 10, whose peak figure reads it"),
    ("28_cable_sweep.py", "", "5.0.0: the completeness sweep: every stored report PDF's cable section read again "
                              "with poppler's pdftotext and compared with the module; any mismatch stops the build"),
    ("10_analysis.py", "3 4 5 6 7 8 9", "chapters 3-9 to results.json"),
    ("10_analysis.py", "1 2", "chapters 1 and 2 (run second so results.json keeps the published key order)"),
    ("12_v2_analysis.py", "v2_1 v2_2 v2_3 v2_5_groups v2_5 report_card", "chapters 10-14 to results.json"),
    ("12b_analysis_ready.py", "", "the analysis-ready panel (CSV and Parquet): the panel with every covariate"),
    ("15_external_validation.py", "", "external check against the FCC's 2017 season report (Harvey and Irma figures)"),
    ("16_fema_ia.py", "", "v3.2.0: FEMA Individual Assistance by storm and county (from the stored OpenFEMA responses)"),
    ("18_hazard_ncei.py", "", "v3.2.0: NCEI hazard flags and damage by storm and county (skipped unless the NCEI "
                              "files are supplied: they are not redistributed)"),
    ("15b_external_michael_olukola.py", "", "v3.2.0: external checks against the FCC's Michael report and "
                                            "Olukola et al. (2026)"),
    ("19_activations.py", "", "4.0.0: the DIRS activation inventory, from the manifest, the parsed tables and the FCC "
                              "listing (to build/docs)"),
    ("20_overlap_sensitivity.py", "", "4.0.0: the plan's Helene-Milton overlap display, run late (to build/derived)"),
    ("21_cause_quality_check.py", "", "4.0.0: the cause-quality checks (Delta, Zeta; carry-over); the PDF re-read "
                                      "needs poppler's pdftotext and is skipped without it (to build/derived)"),
    ("22_single_report_sensitivity.py", "", "4.0.0: storm-counties listed in a single report (to build/docs)"),
    ("23_storm_inventory.py", "", "4.0.0: the storm coverage inventory, from stored files only (to build/docs)"),
    ("24_external_headline_check.py", "", "4.0.0: our numbers against figures the FCC states in text (to "
                                          "build/derived)"),
    ("29_footprint_eaglei.py", "", "5.0.0: per storm, the counties added and dropped between consecutive reports, and "
                                   "EAGLE-I customers out over each report's counties (to build/modules/wireline_psap)"),
    ("30_cable_power_lag.py", "", "5.0.0: Exploratory, pre-registered 2026-12-13: the cable/wireline and power recovery "
                                  "lag (results.json key v5_0_cable_power_lag)"),
]


# Part C (Tim's prompt, 2026-11-28): every sentence below is worded as the primary source supports; the sources and
# quotes are in data/raw/why_citations_2026-11-28.csv (claims C01 to C11)
REGIME_TIMELINE = [
    "- **Reporting regime timeline.** Before mandatory reporting, the FCC wrote that \"while the nation's large "
    "providers typically elect to voluntarily report in DIRS, smaller providers often do not\" (FCC 24-5, para. 9); "
    "the public reports of those years say their data were \"provided by the signatories to the Wireless Network "
    "Resiliency Framework Cooperative Agreement\" (for example Delta's report of October 10, 2020).",
    "- **FCC 24-5 (adopted January 25, 2024).** The Federal Register notice (2024-07402) reads: \"This rule is "
    "effective April 11, 2024. Compliance with 47 CFR 4.18 will not be required until the FCC has published a "
    "document in the Federal Register announcing the compliance date.\" The order set compliance at \"the later "
    "of\" 30 days after a Public Notice that OMB had completed its review, or November 30, 2024 (para. 36), and "
    "calls November 30, 2024 \"the effective date for mandated DIRS reporting\" (footnote 86): the earliest possible "
    "date, not the date reporting became mandatory.",
    "- **Compliance date: February 20, 2025.** OMB approved the information collection on December 5, 2024; DA 25-74 "
    "(January 21, 2025) \"announces February 20, 2025 as the effective date for\" providers \"to comply with new "
    "Disaster Information Reporting System (DIRS) requirements\", and the FCC's compliance guide (DA 25-255, "
    "March 24, 2025) says the rules \"became effective on February 20, 2025\". This dataset's rule periods use "
    "February 20, 2025.",
    "- **FCC 26-34 (adopted May 20, 2026).** The Federal Register notice (2026-13155) reads: \"Effective June 30, "
    "2026, except for amendatory instruction 3 (47 CFR 4.18), which is delayed indefinitely.\" From June 30, 2026: no "
    "DIRS final report (para. 26) and no DIRS reporting by providers that do not own or operate facilities in the "
    "activation area (para. 27), both effective on publication (para. 41). Pending: the revised list of what each "
    "provider reports and new paragraph (c) for public safety networks (amendatory instruction 3), which takes effect "
    "only after Paperwork Reduction Act review and a Public Notice, not earlier than 30 days after OMB completes its "
    "review or November 30, 2026 (para. 52).",
]


def part_c_limitations(ready) -> list:
    """The datasheet's added limitations; the as-of times are computed from the panel."""
    rep = ready.drop_duplicates("doc_id")
    et = pd.to_datetime(rep.as_of_utc, utc=True).dt.tz_convert("America/New_York")
    by_year = (pd.DataFrame({"year": rep.report_date.dt.year, "hm": et.dt.strftime("%H:%M")})
               .groupby("year").hm.agg(lambda s: ", ".join(f"{k} ({v})" for k, v in s.value_counts().items())))
    times = "; ".join(f"{y}: {v}" for y, v in by_year.items())
    return [
        "- **Possible structural breaks in sites served.** Reporting was voluntary through the 2024 season and "
        "mandatory from February 20, 2025, and from June 30, 2026 providers without their own facilities no longer "
        "report (above). Treat the step from 2024 to 2026 storms (no storm in scope falls between) as a possible break "
        "in who reports and so in sites served.",
        "- **Unbalanced county panels.** The reporting area expands and narrows during an activation, so a storm's "
        "counties and its sites served change from report to report (Changing denominators, above).",
        f"- **\"As of\" times differ across years.** Report as-of times, Eastern, with report counts: {times}.",
        "- **Portable cells are not counted.** The FCC's Hurricane Michael report says DIRS \"does not account for the "
        "supplemental coverage and capacity that providers bring in before and after the storm using deployable "
        "assets\" such as cells on wheels (footnote 20).",
        "- **Reports end at DIRS deactivation.** Providers' DIRS filings are \"presumptively confidential\" (DA "
        "25-255); the final report, due within 24 hours of deactivation, was never public and was eliminated from "
        "June 30, 2026 (FCC 26-34, para. 26).",
        "- **Customers and sites.** EAGLE-I counts electricity customers (meters) and DIRS counts cell sites, so the two "
        "are compared as shares, never as counts; EAGLE-I's covered share varies by state and year (EAGLE-I coverage "
        "gaps, above).",
        "- **County level only.** The data are county aggregates (ecological): they do not show which sites failed or "
        "who lost service.",
        "- **Licences of other measurement data.** Ookla's open data are licensed \"Creative Commons "
        "Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)\" (its README and its AWS registry "
        "entry, read 2026-11-28), which cannot be merged into this CC BY 4.0 release. OpenCelliD's licence was not "
        "read (its site's robots.txt disallows automated access; pending manual download); it should be checked before "
        "any use. Any future use of either stays a separately licensed layer.",
    ]


def reconciliation_rates(r: dict) -> str:
    """County-to-state reconciliation pass rates (Part F, 2026-11-28), from step 4's table and the report card."""
    val = pd.read_csv(OUTPUT / "validation_dirs.csv", dtype=str, keep_default_na=False)
    off = val[val.flag_reasons.str.contains("printed total", regex=False)]
    rc = r["v2_1_1_report_card"]["all_reports"]
    hm, miss = rc["headline_mismatch"], rc["missing_state_total"]
    return (f"- **Reconciliation pass rates.** In {len(val) - len(off)} of {len(val)} reports, every printed state and "
            f"overall total equals the sum of its county rows; in the other {len(off)} a printed total differs from the "
            f"FCC's own rows ({', '.join(f'{x.storm} {x.doc_id}' for x in off.itertuples())}), each checked against the "
            f"PDF and listed as a known FCC inconsistency. {miss['count']} of {miss['of']} reports lack a state total. "
            f"The printed headline percent matches the county rows, at its rounding, in {hm['of'] - hm['count']} of "
            f"{hm['of']} reports that print one (data/derived/external_headline_check.csv).")


def why_layer():
    return importlib.import_module("why_layer")


def step11_mod():
    return importlib.import_module("11_build_page")


def michael_summary() -> dict:
    m = pd.read_csv(OUTPUT / "external_validation_fcc_michael.csv", dtype=str, keep_default_na=False)
    o = pd.read_csv(OUTPUT / "external_validation_olukola.csv", dtype=str, keep_default_na=False)
    scored = m[m.status != "shown, not scored"]
    return {"n": len(m), "scored": len(scored), "ok": int(scored.status.isin(["match", "consistent"]).sum()),
            "differs": int((scored.status == "differs").sum()), "shown": len(m) - len(scored),
            "differs_ids": ", ".join(scored[scored.status == "differs"].id),
            "olukola_matches": olukola_matches(o)}


def olukola_matches(o: pd.DataFrame) -> str:
    """'peak (4,562 sites out, 28 September 2024) and sites in the reporting area (37,717, 12.1% out)', from the
    table; stops if either is not a match."""
    x = o.set_index("id")
    if not (x.loc["O1", "status"] == "match" and x.loc["O2", "status"] == "match"):
        raise SystemExit("Olukola O1 or O2 no longer matches: rewrite the README and datasheet wording")
    served, pct = x.loc["O2", "theirs"].split()
    return (f"peak ({int(x.loc['O1', 'theirs']):,} sites out, 28 September 2024) and sites in the reporting area "
            f"({int(served):,}, {pct.strip('()')} out)")


def context_section() -> list:
    c = pd.read_csv(PROCESSED / "dirs_cable_wireline.csv", dtype=str, keep_default_na=False)
    f = pd.read_csv(PROCESSED / "fema_ia_county_storm.csv", dtype=str, keep_default_na=False)
    h = pd.read_csv(PROCESSED / "hazard_ncei_county_storm.csv", dtype=str, keep_default_na=False)
    checks = c.previous_day_check.value_counts()
    return ["## Context tables (3.2.0)", "",
            "Exploratory, under addendum 4.x-1: descriptive tables added in 3.2.0. No association with cell outages "
            "has been computed. Variables: `CODEBOOK.md`.", "",
            f"- `data/analysis/context/dirs_cable_wireline.csv`, kept for continuity (the main table since 5.0.0 is "
            f"`data/modules/wireline_psap/cable_wireline.csv`, from which step 17 now builds it; corrections in "
            f"`ERRATA.md`): cable and wireline subscribers out, {len(c):,} rows "
            f"from {c.doc_id.nunique()} reports, by area as printed (the whole disaster area, or state rows). Where a "
            f"report prints the previous day's figure it is checked against the previous report: "
            f"{checks.get('match', 0)} match, {checks.get('mismatch', 0)} do not (flagged, not corrected). "
            "`results.json` chapter_3 reads it for the peak figure where a peak report prints by state only.",
            f"- `data/analysis/context/fema_ia_county_storm.csv`: FEMA Individual Assistance by storm and county "
            f"({len(f):,} storm-counties, {int((f.ia_declared == 'True').sum())} with IA declared), from OpenFEMA "
            "RI-IHP v2 and Housing Assistance Renters v2; rows that name no single county (tribal areas, statewide, "
            "other states) are counted in `fema_ia_set_aside.csv`.",
            f"- `data/analysis/context/hazard_ncei_county_storm.csv`: surge, flood and wind flags and damage by storm "
            f"and county ({len(h):,} storm-counties), from NOAA NCEI Storm Events. Damage from county events is in "
            "`damage_property_usd` and `damage_crops_usd`; damage from zone events is in the `zone_..._unallocated` "
            "columns, undivided, with `zone_n_counties`, and must never be summed across counties. "
            "`hazard_ncei_storm_summary.csv` "
            "gives each storm's window and the zone events not mapped. The NCEI files are not redistributed (no "
            "licence or use statement was found), so the reproduction test compares this table only when they are "
            "supplied (`NCEI_RAW_DIR`). No high-water marks: both USGS sources refused automated requests.", ""]


def external_validation_section() -> list:
    ext = importlib.import_module("15_external_validation")
    t = pd.read_csv(ext.OUT_CSV, dtype=str, keep_default_na=False)
    ev = ext.summary(t)
    ms = michael_summary()
    L = ["## External validation", "",
         f"The FCC's own summary of the season, *2017 Atlantic Hurricane Season Impact on Communications* "
         f"(DOC-353805A1, August 2018), gives {ev['n']} county or state figures for Harvey and Irma. Each is "
         f"transcribed with its page (`code/manifest/external_fcc_2017_report.csv`) and compared with the matching "
         f"report by `code/src/15_external_validation.py`: {ev['match']} match, {ev['match after truncation']} match "
         f"once the FCC's dropped decimals are allowed for, {ev['consistent']} is consistent with a figure given in "
         f"words, {ev['differs']} differ and {ev['no panel field']} cannot be compared (switching centers, PSAPs, "
         "broadcast stations, providers' filings). In each difference the season report departs from what the DIRS "
         "report prints or from the total its rows reconcile to, so none points to an error in the panel, and no data "
         "were changed because of the check. Every figure: `docs/external_validation.md` and "
         "`data/analysis/validation/external_validation_fcc_2017.csv`. The differences:", "",
         "| # | FCC figure | Report | FCC | Ours | Explanation |", "|---|---|---|---|---|---|"]
    for r in t[t.status == "differs"].itertuples():
        L.append(f"| {r.id} | {r.where}: {r.fcc_text} | {r.report_date or 'all'} | {r.fcc_value} | {r.ours} | "
                 f"{r.explanation} |")
    L += ["", f"Since 3.2.0, three more checks (`code/src/15b_external_michael_olukola.py`, exploratory). The FCC's report "
          f"on Hurricane Michael (DOC-357387A1, May 2019) gives {ms['n']} figures in its text: {ms['scored']} can be "
          f"tested, of which {ms['ok']} match or are consistent and {ms['differs']} differ{'s' if ms['differs'] == 1 else ''} "
          f"({ms['differs_ids']}, explained in `docs/external_validation.md`); {ms['shown']} are statements with no "
          "number to test and are shown beside our series. Olukola et al. (2026): the Helene "
          f"{ms['olukola_matches']} match an independent extraction exactly; the cause split is the comparison "
          "already on the page, and their North Carolina and Tennessee county-day counts equal ours. "
          + step11_mod().extra_checks_sentence() + " Tables: "
          "`data/analysis/validation/external_validation_fcc_michael.csv`, `external_validation_olukola.csv` and "
          "`external_validation_fcc_21_99.csv`."]
    return L + [""]


def strict_note() -> str:
    """How much of the panel each cleaning level keeps, from the analysis-ready panel."""
    p = load.load_panel(PROCESSED / f"{load.NAME}.parquet")
    n = p.storm_key.nunique()
    std, strict = load.clean_rows(p, "standard"), load.clean_rows(p, "strict")
    return (f"`clean_rows(level=\"strict\")` keeps {strict.storm_key.nunique()} of {n} storms ({strict.doc_id.nunique()} of "
            f"{p.doc_id.nunique()} reports, {len(strict):,} of {len(p):,} rows), because most reports carry at least one "
            f"flag, most of them benign; `standard` keeps {std.storm_key.nunique()} of {n} ({len(std):,} rows). Use strict "
            "as a sensitivity check rather than as the main sample.")


def readme(T: Path, idx: pd.DataFrame, plan: dict) -> None:
    def size(prefix):
        b = idx[idx.path.str.startswith(prefix)].bytes.sum()
        return f"{b / 1e6:,.1f} MB"

    avail = [
        ("FCC DIRS reports (PDF and text)", "data/input/dirs/", "FCC", "Public domain (U.S. government)", "yes",
         size("data/input/dirs/")),
        ("FCC DIRS notices", "data/input/notices/", "FCC", "Public domain", "yes", size("data/input/notices/")),
        ("FCC orders cited for dates", "data/input/rules/", "FCC", "Public domain", "yes", size("data/input/rules/")),
        ("FCC storm-page document lists", "data/input/storm_pages/", "FCC (compiled list)", "Public domain", "yes",
         size("data/input/storm_pages/")),
        ("EAGLE-I extract, MCC, coverage", "data/input/eaglei/", "ORNL/DOE", "CC BY 4.0", "yes (extract modified)",
         size("data/input/eaglei/")),
        ("EAGLE-I year files 2017-2024", "not included (8.9 GB)", "ORNL/DOE via figshare", "CC BY 4.0",
         "no: download with code/src/06a_download_eaglei.py", "8.9 GB"),
        ("BDC provider counts", "data/input/bdc/", "FCC BDC (derived)", "CC BY 4.0 (counts)", "yes (counts only)",
         size("data/input/bdc/")),
        ("BDC provider-by-geography files", "not included", "FCC BDC", "FCC API terms", "no: provider-level files are "
         "not redistributed", ""),
        ("ACS 5-year 2022", "data/input/acs/", "Census Data API", "Public domain; API notice in SOURCES.md", "yes",
         size("data/input/acs/")),
        ("County lists, gazetteer, boundaries", "data/input/census/", "Census", "Public domain", "yes",
         size("data/input/census/")),
        ("SVI 2022", "data/input/svi/", "CDC/ATSDR", "Public domain; credit line in SOURCES.md", "yes",
         size("data/input/svi/")),
        ("OpenFEMA declarations", "data/input/fema/", "FEMA", "Public domain; disclaimer in SOURCES.md", "yes",
         size("data/input/fema/")),
        ("NHC HURDAT2 and Isaias best track", "data/input/nhc/", "NOAA/NHC", "Public domain", "yes",
         size("data/input/nhc/")),
        ("OpenFEMA Individual Assistance (3.2.0)", "data/input/fema_ia/", "FEMA",
         "OpenFEMA terms; disclaimer in SOURCES.md", "yes", size("data/input/fema_ia/")),
        ("NWS zone-county file (3.2.0)", "data/input/nws/", "NOAA/NWS", "Public domain", "yes",
         size("data/input/nws/")),
        ("NCEI Storm Events details 2017-2026 (3.2.0)", "not included (135 MB)", "NOAA/NCEI",
         "no licence or use statement found", "no: download the c20261119 files and set NCEI_RAW_DIR", "135 MB"),
    ]
    concept, version = dois()
    L = [f"# {TITLE}", "",
         f"[![DOI](https://zenodo.org/badge/DOI/{concept}.svg)](https://doi.org/{concept}) "
         f"[![CI]({GITHUB}/actions/workflows/ci.yml/badge.svg)]({GITHUB}/actions/workflows/ci.yml)", "",
         f"Version {VERSION} ({RELEASE_DATE}). Data: CC BY 4.0 (`LICENSE-DATA.md`). Code: MIT (`LICENSE`).", "",
         summary_text(markdown=True), "",
         "What the data can and cannot be used for, and their known limitations: `DATASHEET.md`.", "",
         "## Scope", "", importlib.import_module("19_activations").INCLUSION_RULE + " "
         + importlib.import_module("19_activations").SUBSET_SENTENCE + " Later extensions (Matthew 2016, the "
         "territories, other hazards) are planned as separate modules with their own versions, so the core numbers "
         "do not change when one is added (`docs/roadmap_modules.md`).", "",
         "### Report counts", "", *report_counts_md(), "",
         # the page's wording ("What the FCC's numbers measure"), since 3.1.0's documentation update
         f"Associations, not causes. {importlib.import_module('11_build_page').FCC_CAVEAT_SENTENCE} "
         "So the counts here describe the network, not how many people lost service.", "",
         f"{PROVIDERS_SENTENCE}", "",
         "## Which licence covers what", "",
         "| Part | Licence |", "|---|---|",
         "| `data/analysis/`, `data/derived/`, `data/modules/`, the tables in `docs/` (`docs/*.csv`), derived files in `data/input/` "
         "(marked in `INPUTS.csv`), `datapackage.json`, `CODEBOOK.md` | CC BY 4.0 |",
         "| `data/raw/why_citations_*.csv` | CC BY 4.0, except the quotations, which are the sources' own words |",
         "| `code/`, `run_all.py` | MIT |",
         "| Third-party inputs in `data/input/` | their own terms; see `SOURCES.md` |", "",
         "## Contents", "", "```",
         "data/input/      every input, with INPUTS.csv (source, URL, retrieval time, SHA-256)",
         "data/analysis/   dirs_county_day.csv (the panel), storms.csv, results.json, validation/,",
         "                 panel_analysis_ready.csv and .parquet (the panel with every covariate the analysis uses),",
         "                 context/ (3.2.0: cable and wireline, FEMA Individual Assistance, NCEI hazard)",
         "data/derived/    4.0.0 checks and sensitivity tables (steps 20, 21 and 24): cause carry-over and",
         "                 quality flags, the Delta/Zeta PDF re-read, the external headline check, the",
         "                 Helene-Milton overlap display",
         "data/modules/    5.0.0: wireline_psap/, cable and wireline subscribers out and PSAP (911 call centre) status",
         "                 as the reports print them, with the second extraction and the checks (steps 25 to 27)",
         "data/raw/        the citations log for the page's 'Why this happens' layer",
         "code/src/        numbered pipeline steps, load.py (load_panel(), clean_rows()); code/manifest/",
         "                 hand-made tables; code/tests/",
         "examples/        quickstart.ipynb: load the panel and rebuild two headline figures",
         ".github/         CI (lint, tests, the notebook and a full rebuild on Linux and Windows, on every push",
         "                 and monthly), Dependabot, the 'Report a data error' issue form",
         "docs/            analysis plan (as committed, with SHA-256), addendum, decision log, sources notes,",
         "                 update_procedure.md (how a new season and a new version are added and released),",
         "                 external_validation.md (the check against the FCC's 2017 season report),",
         "                 restructure_plan.md (the layout planned for 4.0.0), addendum 4.x-1 (as committed,",
         "                 with SHA-256) and scoping_4x.md (the sources considered for 3.2.0 and 4.0.0);",
         "                 tables (docs/*.csv): the storm inventory, the single-report sensitivity, every",
         "                 changed results.json value, the activations read and the manual downloads needed",
         "ERRATA.md        every change to a published number; CONTRIBUTING.md: how to report an error",
         "DATASHEET.md     the datasheet: motivation, composition, collection, uses not supported, known",
         "                 limitations, distribution and maintenance",
         ".zenodo.json     the Zenodo archive's metadata (built from CITATION.cff)",
         "run_all.py       one command: rebuild the panel and results.json into build/",
         "```", "",
         "## Analysis-ready panel", "",
         "`data/analysis/panel_analysis_ready.parquet` (and `.csv`) is `dirs_county_day.csv`, same rows and order, "
         "joined with every covariate the analysis uses: EAGLE-I power outages at each report's as-of time with its "
         "match and coverage flags, distance to the track, wind radii and chapter 7's wind zone, day 0 and days since "
         "day 0, SVI 2022, ACS 2022, and the storm's BDC release with its provider counts and chapter 13 group. "
         "Variables: `CODEBOOK.md`. To load it with its types:", "",
         "```python", "import sys", "sys.path.insert(0, \"code/src\")", "from load import load_panel",
         "from load import clean_rows",
         "p = load_panel()   # the Parquet if present, else the CSV, with the same types",
         "q = clean_rows(p, \"standard\")   # or \"strict\"", "```", "",
         "`report_date` and `dirs_activation_date` load as dates (since 3.1.0). `days_since_day0` is the days from the "
         "storm's day 0 to the report's as-of time; `days_since_landfall` is the same column under its old name, kept "
         "as a deprecated alias until 4.0.0. `clean_rows` drops rows at one of two levels and never changes a value:", "",
         "| Level | Drops | Why |", "|---|---|---|",
         *[f"| `{k}` | {v['drops']} | {v['why']} |" for k, v in load.CLEAN_LEVELS.items()], "",
         strict_note(), "",
         "`examples/quickstart.ipynb` loads the panel, rebuilds the recovery curves (with the median time to 50% "
         "restored) and the pooled cause shares with plain pandas, and checks both against `results.json`; CI runs it "
         "(`python -m pytest --nbmake examples/quickstart.ipynb`).", "",
         *external_validation_section(),
         *context_section(),
         "## Related work", "",
         f"{step11_mod().NOVELTY}", "",
         *[f"- {c} {d}" for c, d in step11_mod().related_work_items()], "",
         "## Analysis plan", "",
         f"The analysis plan was committed on November 22, 2026, in the project's private version-controlled "
         f"repository (commit {plan['commit']}, {plan['committed']}), before any recovery outcome was computed. The "
         f"plan file as committed is `docs/{plan['file']}`, SHA-256 `{plan['sha256']}` (git blob "
         f"`{plan['git_blob']}`), so it can be checked against later changes. It is not blind to some figures, which "
         "the plan lists. Deviations are in `DEVIATIONS.md`.", "",
         f"The 3.2.0 context tables follow addendum 4.x-1, committed on its own ({plan['addendum_4x']['committed']}, "
         f"commit {plan['addendum_4x']['commit']}) before any of their sources was downloaded or any of their values "
         f"computed: `docs/{plan['addendum_4x']['file']}`, SHA-256 `{plan['addendum_4x']['sha256']}`.", "",
         "## Data availability and provenance", "",
         "| Data | Location | Provider | Terms | Included | Size |", "|---|---|---|---|---|---|"]
    L += [f"| {a} | `{b}` | {c} | {d} | {e} | {f} |" if b.startswith("data/") else f"| {a} | {b} | {c} | {d} | {e} | {f} |"
          for a, b, c, d, e, f in avail]
    L += ["", "Exact attribution for each source: `SOURCES.md`. Variables: `CODEBOOK.md` and `datapackage.json`. "
          "How the code and documentation were made, including the AI assistance and who decided what: "
          "`AI_ASSISTANCE.md` and `docs/decisions.md`.", "",
          "## Computational requirements", "",
          ("- Python 3.13 (tested with 3.13.2 on Windows 11). Reproduced on Windows and Linux: CI rebuilds everything "
           "and runs the reproduction tests on windows-latest and ubuntu-latest with Python 3.13 on every push "
           "(badge above)." if CI_PASSED_ON_BOTH else
           "- Python 3.13 (tested with 3.13.2) on Windows 11; the code uses no platform-specific calls. CI runs the "
           "tests and a full rebuild on windows-latest and ubuntu-latest (badge above)."),
          "- Packages: `requirements.txt` (exact versions of the packages used) and `requirements.lock` (every "
          "package, including dependencies, pinned with SHA-256 hashes for Windows, Linux and macOS; generated with "
          "`uv pip compile requirements.txt --universal --generate-hashes --python-version 3.13 -o requirements.lock`). "
          "For an exact environment: `python -m pip install --require-hashes -r requirements.lock`.",
          "- Memory: about 4 GB. Disk: about 200 MB for the repository and `build/`.",
          "- Run time: 18.8 minutes for `run_all.py`, measured on the author's Windows 11 laptop on 2026-11-25 "
          "(most of it is parsing the reports in steps 3 and 17 and the bootstrap in step 10).",
          "- No network access is needed: every step reads `data/input/`. Steps 02, 06a, 06c, 06d and 06e (downloads "
          "and raw BDC reading) are included for transparency but are not run; they need the original sources and, "
          "for BDC, an FCC account.",
          "- Random numbers: fixed seed 20261122 (bootstrap, 2,000 draws).",
          f"- Intervals: {BOOTSTRAP_NOTE}",
          "- Floating point: `results.json` stores floats to 10 significant digits, and the reproduction test "
          "compares its numbers with a relative tolerance of 1e-8 and an absolute floor of 1e-12 (text exactly), because "
          "platforms' math libraries "
          "can differ in the last bits (up to about 1e-9 relative, in model fits). The panel, storm and validation CSVs must match byte "
          "for byte; the analysis-ready panel is compared value by value at the same tolerance.", "",
          "## Run order", "",
          "```", "python -m pip install -r requirements.txt   # or: --require-hashes -r requirements.lock",
          "python -m pytest code/tests        # unit tests; the build checks skip until run_all.py has run",
          "python run_all.py                   # rebuild into build/",
          "python -m pytest code/tests        # now including the reproduction test (build/ vs data/analysis/)",
          "python -m pytest --nbmake examples/quickstart.ipynb   # the quickstart notebook",
          "python -m ruff check code examples run_all.py        # lint (ruff.toml)",
          "```", "",
          "`run_all.py` runs these steps in this order (all in `code/src/`):", "",
          "| # | Script | Arguments | Does |", "|---|---|---|---|"]
    L += [f"| {i} | `{s}` | {a} | {d} |" for i, (s, a, d) in enumerate(RUN_ORDER, 1)]
    L += ["", "`code/tests/test_reproduction.py` then compares `build/` with `data/analysis/`: "
          "`dirs_county_day.csv`, `storms.csv` and the validation tables byte for byte, `results.json` with numbers "
          "within a relative 1e-8 (absolute 1e-12 near zero) and everything else exactly, and the analysis-ready panel "
          "value by value. "
          "`code/tests/test_datapackage.py` checks `datapackage.json` with frictionless (`frictionless validate "
          "datapackage.json`: 0 errors).", "",
          "## Page sections and figures", "",
          "Each section of the page, its figures (the figure CSVs are published with the page), the key in "
          "`results.json` and the script that produces it. The page itself is built by `code/src/11_build_page.py`, "
          "which needs the website and is not run here.", "",
          "| Page section | Figures | results.json key | Script |", "|---|---|---|---|"]
    L += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in PAGE_MAP]
    L += ["", "### Page chapters and results.json keys", "",
          "The page numbers its chapters 1 to 12 (since November 25, 2026). The keys of `results.json` keep their "
          "original numbering and did not change; dated entries in `docs/decisions.md` use the chapter numbers the "
          "page had when they were written (the last column).", "", *chapter_table()]
    L += ["", "## How to cite", "",
          "The repository is archived on Zenodo. For specific numbers, cite the version DOI shown on the Zenodo "
          "record of the version you used; for the work in general, cite the concept DOI:", "",
          f"- In general (all versions; resolves to the latest): Spivey, T. D. (2026). {TITLE} [Data set]. Zenodo. "
          f"https://doi.org/{concept}",
          *[f"- Version {ver}: Spivey, T. D. (2026). {TITLE} (Version {ver}) [Data set]. Zenodo. "
            f"https://doi.org/{doi}" for ver, doi in version_dois().items()],
          *([] if VERSION in version_dois() else
            [f"- Version {VERSION} (this one): Spivey, T. D. (2026). {TITLE} (Version {VERSION}) [Data set]. Zenodo. "
             f"https://doi.org/{concept} (the concept DOI with the version number; the version's own DOI is on its "
             "Zenodo record once it is published, and nothing in this archive needs it)."]),
          "",
          "`CITATION.cff` lists every DOI, and GitHub's \"Cite this repository\" button reads it.", "",
          "## Corrections and contributing", "",
          "Every correction made so far is in `ERRATA.md` (generated from the decision log). To report a data error, "
          "use the issue form described in `CONTRIBUTING.md`.", "",
          "## Versions", "", f"{POLICY_TEXT} (`CHANGELOG.md`).", "",
          "## Disclosure", "",
          f"{importlib.import_module('11_build_page').FUNDING_AND_INTERESTS} Contact: "
          f"{importlib.import_module('11_build_page').CONTACT_EMAIL}. AI assistance: `AI_ASSISTANCE.md`.", ""]
    write(T / "README.md", "\n".join(L))


RUN_ALL = '''"""Rebuild the panel and results.json from data/input, into build/ (one command: python run_all.py).

Runs the steps listed in README.md, in order, each in its own process, and stops at the first failure. Nothing is
downloaded. Compare with: python -m pytest code/tests/test_reproduction.py

It first empties build/interim, build/processed and build/output (4.0.0), so files from an earlier run can never pass
or fail the tests, and writes build/run_stamp.json: the SHA-256 of every file in code/src and code/manifest when the
run started. The reproduction tests fail if the stamp is missing or the code has changed since. WTNGD_BUILD sets
another build folder; only those three folders and the stamp in it are removed.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent
SRC = REPO / "code" / "src"
BUILD = Path(os.environ.get("WTNGD_BUILD", str(REPO / "build")))
STEPS = STEPS_LITERAL


def code_digest() -> str:
    h = hashlib.sha256()
    for folder in (REPO / "code" / "src", REPO / "code" / "manifest"):
        for p in sorted(folder.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                h.update(p.relative_to(REPO).as_posix().encode() + b"\\0" + p.read_bytes() + b"\\0")
    return h.hexdigest()


def clear_build() -> None:
    for name in ("interim", "processed", "output"):
        shutil.rmtree(BUILD / name, ignore_errors=True)
    (BUILD / "run_stamp.json").unlink(missing_ok=True)
    BUILD.mkdir(parents=True, exist_ok=True)


def main():
    t0 = time.time()
    clear_build()
    stamp = {"code_sha256": code_digest(), "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "complete": False}
    (BUILD / "run_stamp.json").write_text(json.dumps(stamp, indent=2) + "\\n", encoding="utf-8")
    for script, args in STEPS:
        print(f"== {script} {' '.join(args)}", flush=True)
        r = subprocess.run([sys.executable, script, *args], cwd=SRC)
        if r.returncode:
            raise SystemExit(f"{script} failed (exit {r.returncode})")
    stamp["complete"] = True
    (BUILD / "run_stamp.json").write_text(json.dumps(stamp, indent=2) + "\\n", encoding="utf-8")
    print(f"done in {(time.time() - t0) / 60:.1f} min; outputs in {BUILD}")


if __name__ == "__main__":
    main()
'''

TEST_REPRO = '''"""The code reproduces the published files: run python run_all.py first (each check skips until then).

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
'''

def version_snapshot(T: Path) -> None:
    """4.0.0 (Tim's item 17): the SHA-256 of every published file under data/analysis and a frozen copy of
    results.json, written once per major version into snapshots/ (committed) and copied to code/snapshots/. Within a
    major version they are never rewritten, so code/tests/test_version_guard.py catches any change to a published
    file that a minor or patch release makes."""
    major = int(VERSION.split(".")[0])
    snap, frozen = SNAPSHOTS / "published_sha256.json", SNAPSHOTS / "results_frozen.json"
    current = json.loads(snap.read_text(encoding="utf-8")) if snap.exists() else None
    if current is None or current["major"] != major:
        files = {p.relative_to(T).as_posix(): sha256(p) for p in sorted((T / "data" / "analysis").rglob("*"))
                 if p.is_file()}
        SNAPSHOTS.mkdir(exist_ok=True)
        snap.write_text(json.dumps({"major": major, "version": VERSION, "files": files}, indent=1) + "\n",
                        encoding="utf-8", newline="\n")
        frozen.write_bytes((T / "data" / "analysis" / "results.json").read_bytes())
        print(f"version guard: new snapshot for major version {major} ({len(files)} files)")
    for p in (snap, frozen):
        copy(p, T / "code" / "snapshots" / p.name)


TEST_VERSION_GUARD = '''"""Version guard (4.0.0): no published file changes within a major version.

code/snapshots/published_sha256.json holds the SHA-256 of every file under data/analysis when the current major
version was first released, and code/snapshots/results_frozen.json a copy of its results.json. A minor version may add
files; a patch may change no published file. If any listed file changes or disappears, this fails unless the major
number in CITATION.cff differs from the snapshot's (a new major version, whose release writes a new snapshot)."""
import hashlib
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SNAP = REPO / "code" / "snapshots"


def cff_major() -> int:
    text = (REPO / "CITATION.cff").read_text(encoding="utf-8")
    return int(re.search(r'^version: "?(\\d+)\\.', text, re.M).group(1))


def test_published_files_unchanged_within_the_major_version():
    snap = json.loads((SNAP / "published_sha256.json").read_text(encoding="utf-8"))
    if cff_major() != snap["major"]:
        pytest.skip(f"CITATION.cff is a new major version ({cff_major()}); its release writes a new snapshot")
    changed = [p for p, h in snap["files"].items()
               if not (REPO / p).exists() or hashlib.sha256((REPO / p).read_bytes()).hexdigest() != h]
    assert not changed, f"published files changed within major version {snap['major']}: {changed[:10]}"


def test_results_json_matches_the_frozen_copy():
    snap = json.loads((SNAP / "published_sha256.json").read_text(encoding="utf-8"))
    if cff_major() != snap["major"]:
        pytest.skip("a new major version")
    got = json.loads((REPO / "data" / "analysis" / "results.json").read_text(encoding="utf-8"))
    assert got == json.loads((SNAP / "results_frozen.json").read_text(encoding="utf-8"))
'''

TEST_DATAPACKAGE = '''"""datapackage.json is a valid Data Package: frictionless validate datapackage.json gives 0 errors (v2.2.0).

Checks the descriptor and every tabular resource's rows against its schema (types, required values, primary keys)."""
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def test_datapackage_validates_with_no_errors():
    frictionless = pytest.importorskip("frictionless", reason="pip install frictionless (in requirements.txt)")
    report = frictionless.validate(str(REPO / "datapackage.json"))
    errors = [e.message for e in report.errors]
    for task in report.tasks:
        errors += [f"{task.name}: {e.message}" for e in task.errors]
    assert report.valid and not errors, errors[:20]


def test_every_resource_hash_matches():
    """Each resource's SHA-256 (since 3.2.1 the Parquet's too, which frictionless does not check) matches its file."""
    import hashlib
    import json
    pkg = json.loads((REPO / "datapackage.json").read_text(encoding="utf-8"))
    for r in pkg["resources"]:
        if "hash" in r:
            got = "sha256:" + hashlib.sha256((REPO / r["path"]).read_bytes()).hexdigest()
            assert got == r["hash"], r["path"]


def test_byte_counts_match():
    """bytes where the resource has the field; for the Parquet, the count in its description (4.0.0)."""
    import json
    import re
    pkg = json.loads((REPO / "datapackage.json").read_text(encoding="utf-8"))
    for r in pkg["resources"]:
        size = (REPO / r["path"]).stat().st_size
        if "bytes" in r:
            assert r["bytes"] == size, r["path"]
        elif r["format"] == "parquet":
            assert re.search(rf"; {size} bytes\\.", r["description"]), r["path"]
'''

# GitHub Actions pinned to commit SHAs (v3.1.0); Dependabot proposes updates weekly
ACTIONS = {"checkout": ("actions/checkout", "3d3c42e5aac5ba805825da76410c181273ba90b1", "v7.0.1"),
           "setup-python": ("actions/setup-python", "6d4fd22b20465ccc0f7354476588e8df7c9ca0e0", "v7.1.0"),
           "upload-artifact": ("actions/upload-artifact", "cf430e030ddbb5b0abf93d22962f4752f3646cd9", "v7.0.2")}


# poppler for Windows 26.09.0 (github.com/oschwartz10612/poppler-windows, release v26.09.0-0), the pdftotext that made
# delta_zeta_pdf_check.csv; the SHA-256 is the one GitHub gives for the release asset (checked 2026-12-02)
POPPLER_WINDOWS = ("https://github.com/oschwartz10612/poppler-windows/releases/download/v26.09.0-0/Release-26.09.0-0.zip",
                   "7a6f256a0ddf7536182246a5733331bf4677cbcc34f4663774947ad34556c8d0")


def uses(name: str) -> str:
    repo, sha, tag = ACTIONS[name]
    return f"{repo}@{sha}  # {tag}"


CI_WORKFLOW = f"""name: CI

# On every push, and on the 1st of each month: lint, the tests, the quickstart notebook, a full rebuild from
# data/input, then the reproduction tests (build/ vs data/analysis/), on Linux and Windows. Nothing is downloaded
# except the Python packages and poppler's pdftotext, which step 21 needs: on Windows a pinned release, checked by
# SHA-256 (Git for Windows puts xpdf's pdftotext first on the PATH, and it lays Delta's and Zeta's columns out
# differently); on Ubuntu the runner's poppler-utils package from apt (its version is logged). PDFTOTEXT_REQUIRED
# makes the reproduction test fail, not skip, if there is no pdftotext. Every action is pinned to a commit SHA
# (Dependabot proposes updates).
on:
  push:
  pull_request:
  workflow_dispatch:
  schedule:
    - cron: "17 6 1 * *"

permissions:
  contents: read

jobs:
  reproduce:
    name: ${{{{ matrix.os }}}}
    runs-on: ${{{{ matrix.os }}}}
    timeout-minutes: 90
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    env:
      PYTHONHASHSEED: "0"
      PYTHONIOENCODING: utf-8
      MPLBACKEND: Agg
      PDFTOTEXT_REQUIRED: "1"
    steps:
      - uses: {uses("checkout")}
      - uses: {uses("setup-python")}
        with:
          python-version: "3.13"
          cache: pip
          cache-dependency-path: requirements.lock
      - name: Install the locked environment
        run: python -m pip install --require-hashes -r requirements.lock
      - name: Poppler's pdftotext first on the PATH (Windows; the runner's Git ships xpdf's)
        if: runner.os == 'Windows'
        shell: pwsh
        run: |
          $zip = Join-Path $env:RUNNER_TEMP "poppler.zip"
          Invoke-WebRequest "{POPPLER_WINDOWS[0]}" -OutFile $zip
          $hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
          if ($hash -ne "{POPPLER_WINDOWS[1]}") {{ throw "poppler archive SHA-256 $hash is not the pinned one" }}
          Expand-Archive $zip -DestinationPath (Join-Path $env:RUNNER_TEMP "poppler")
          $exe = Get-ChildItem (Join-Path $env:RUNNER_TEMP "poppler") -Recurse -Filter pdftotext.exe | Select-Object -First 1
          $exe.DirectoryName | Out-File -FilePath $env:GITHUB_PATH -Encoding utf8 -Append
          "PDFTOTEXT=$($exe.FullName.Replace('\\', '/'))" | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
      - name: Poppler's pdftotext (Ubuntu; poppler-utils from apt)
        if: runner.os == 'Linux'
        run: |
          sudo apt-get update -q
          sudo apt-get install -y -q --no-install-recommends poppler-utils
      - name: Which pdftotext step 21 will use
        shell: bash
        run: |
          exe="${{PDFTOTEXT:-pdftotext}}"
          echo "PDFTOTEXT=$exe"
          if command -v "$exe" >/dev/null; then command -v "$exe"; "$exe" -v 2>&1; else echo "no pdftotext: step 21's PDF re-read is not built and its test fails (PDFTOTEXT_REQUIRED=1)"; fi
      - name: Lint (ruff.toml)
        run: python -m ruff check code examples run_all.py
      - name: Tests (build checks skip before the rebuild)
        run: python -m pytest code/tests -q -rs
      - name: Quickstart notebook (examples/quickstart.ipynb)
        run: python -m pytest --nbmake examples/quickstart.ipynb -q
      - name: Validate datapackage.json
        run: frictionless validate datapackage.json
      - name: Rebuild everything from data/input
        run: python run_all.py
      - name: Reproduction tests (build/ vs data/analysis/)
        run: python -m pytest code/tests -q -rs --junitxml=build/pytest.xml
      - name: Report failures as annotations
        if: failure()
        shell: python
        run: |
          import xml.etree.ElementTree as ET
          from pathlib import Path
          p = Path("build/pytest.xml")
          for case in (ET.parse(p).getroot().iter("testcase") if p.exists() else []):
              for bad in list(case.findall("failure")) + list(case.findall("error")):
                  msg = (bad.get("message") or bad.text or "")[:1800].replace("%", "%25").replace("\\r", "").replace("\\n", "%0A")
                  print(f"::error title={{case.get('name')}}::{{msg}}")
      - name: Step 21's PDF re-read as tested (an annotation, readable without signing in)
        if: always()
        shell: python
        run: |
          import os
          import shutil
          import subprocess
          import xml.etree.ElementTree as ET
          from pathlib import Path
          exe = shutil.which(os.environ.get("PDFTOTEXT", "pdftotext"))
          r = subprocess.run([exe, "-v"], capture_output=True, text=True) if exe else None
          v = ((r.stdout + r.stderr).strip().splitlines() or ["?"])[0] if r else "none"
          p, outcome = Path("build/pytest.xml"), "not run"
          for case in (ET.parse(p).getroot().iter("testcase") if p.exists() else []):
              if case.get("name") == "test_pdf_recheck_matches_published_when_built":
                  bad = case.find("skipped") is not None, case.find("failure") is not None or case.find("error") is not None
                  outcome = "skipped" if bad[0] else "failed" if bad[1] else "passed"
          print(f"::notice title=PDF re-read ({{os.environ['RUNNER_OS']}})::test {{outcome}}; pdftotext: {{v}}")
      - name: Keep the rebuilt results for comparison
        if: always()
        uses: {uses("upload-artifact")}
        with:
          name: build-${{{{ matrix.os }}}}
          path: |
            build/output/results.json
            build/processed/dirs_county_day.csv
            build/processed/storms.csv
            build/processed/panel_analysis_ready.csv
          if-no-files-found: warn
"""

DEPENDABOT = """# Weekly update proposals for the pinned GitHub Actions only. Python packages are not included: CI installs
# from requirements.lock, so a pull request that changed only requirements.txt would pass without testing the new
# versions (see CONTRIBUTING.md, Updating packages).
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
"""


ISSUE_TEMPLATE = """name: Report a data error
description: A number in the panel, the storm table or results.json that does not match the FCC report it comes from.
title: "Data error: <storm>, <report date>, <county>"
labels: ["data error"]
body:
  - type: markdown
    attributes:
      value: >-
        Thank you. Each row of the panel comes from one FCC DIRS Communications Status Report; the reports are in
        data/input/dirs/ and listed in code/manifest/dirs_reports.csv. Known FCC misprints are in
        code/manifest/known_fcc_inconsistencies.csv, and corrections made so far are in ERRATA.md.
  - type: input
    id: storm
    attributes:
      label: Storm
      description: Name and year, or the storm_key (NHC ID and DIRS activation date).
      placeholder: Harvey 2017 (AL092017_2017-08-25)
    validations:
      required: true
  - type: input
    id: report
    attributes:
      label: Report (DOC id)
      description: The doc_id column, or the report's date.
      placeholder: DOC-346499A1
    validations:
      required: true
  - type: input
    id: county
    attributes:
      label: County
      description: County and state, or the 5-digit FIPS code. Leave blank if the error is not about one county.
      placeholder: Matagorda, Texas (48321)
  - type: textarea
    id: wrong
    attributes:
      label: What is wrong
      description: The file and column, the value it has, and the value you expected.
    validations:
      required: true
  - type: textarea
    id: evidence
    attributes:
      label: Evidence
      description: >-
        Where the right value is printed: the report's page and table row, a quote, or a screenshot. A public source
        only, please.
    validations:
      required: true
"""


def contributing_md(T: Path) -> None:
    write(T / "CONTRIBUTING.md", f"""# Contributing

Thank you for checking this work. Corrections are welcome, and every one is credited in the decision log.

## Report a data error

Open an issue with the **Report a data error** form ({GITHUB}/issues/new?template=data_error.yml): the storm, the
report's DOC id, the county, what is wrong and the evidence (the report's page and row). Each panel row comes from
one FCC DIRS report in `data/input/dirs/`; checked FCC misprints are in `code/manifest/known_fcc_inconsistencies.csv`
and the corrections made so far in `ERRATA.md`.

## How a correction is made

1. The error is checked against the report's text and PDF.
2. The fix goes into the code or a hand-made table in `code/manifest/` (never into a published file by hand), with
   a test from the report's own text.
3. It is logged in `docs/decisions.md` as a CORRECTION (date, what, why). `ERRATA.md`, `DEVIATIONS.md` and the
   page's Corrections list are generated from that log.
4. The whole pipeline is rerun and the reproduction tests compared. Versions: {POLICY_TEXT}. Each is archived on
   Zenodo with its own DOI; `code/tests/test_version_guard.py` fails if a published file changes while the major
   number in `CITATION.cff` stays the same.

## Zenodo metadata

Each GitHub release is archived on Zenodo with the metadata in `.zenodo.json`: the type (dataset), title, creator
and ORCID, licence, description, keywords, version, date and related identifiers. When a repository has both a
`.zenodo.json` and a `CITATION.cff`, Zenodo uses only `.zenodo.json` (Zenodo's GitHub integration documentation), so
the build writes `.zenodo.json` from `CITATION.cff` (title, creator, licence, keywords, version and date) and the
README's summary, adding the related identifiers from `code/manifest/related_identifiers.csv`. Each identifier there
is checked before it is added, and the table records how and when. `code/tests/test_zenodo_json.py` validates the
file against Zenodo's legacy deposit schema (`code/tests/schemas/`) and checks that it agrees with `CITATION.cff`.
Change the metadata in the project, never in `.zenodo.json` by hand. GitHub's "Cite this repository" still reads
`CITATION.cff`.

## Sites that refuse automated requests

When a website refuses an automated request (HTTP 403 or 429, or a bot check), do not change the User-Agent, add
browser-like headers, retry, or use any other workaround. Record the refusal (the URL, the status and the date) where
the work is logged, mark the item as not verified, and ask the maintainer, who can check the page in a browser. For
example, the FCC's Past Response Efforts page refuses automated requests, so its entry in
`code/manifest/related_identifiers.csv` records a check made by hand in a browser.

## Updating packages

Dependabot proposes updates to the GitHub Actions only. It does not propose Python package updates: CI installs from
`requirements.lock`, so a pull request that changed only `requirements.txt` would pass without the new versions
being tested. To update a package, change `requirements.txt`, regenerate the lockfile (the command is in the README),
and let CI run the tests and the full rebuild against it.

## Code changes

This repository is generated by `code/src/14_data_repo.py` from the author's working project, so pull requests are
applied there and the repository regenerated; they are still the best way to propose a change. Before opening one:

```
python -m pip install --require-hashes -r requirements.lock
python -m ruff check code examples run_all.py
python -m pytest code/tests -q
python run_all.py && python -m pytest code/tests -q   # the reproduction tests must still pass
python -m pytest --nbmake examples/quickstart.ipynb
```

Ground rules: public data only; never name, infer or estimate an individual provider; associations, not causes.
""")


ERRATA = ROOT / "manifest" / "errata.csv"  # every CORRECTION entry classified; published changes with before/after


def errata_rows(decisions: str) -> pd.DataFrame:
    """manifest/errata.csv, checked against docs/decisions.md: every CORRECTION entry is classified exactly once as
    published (it changed a number in a published release) or process (it did not), and each published row's quote is
    in its entry, with every number of its before and after values in the quote."""
    import re
    step11 = importlib.import_module("11_build_page")
    entries = [w for _, w, _ in step11.corrections(decisions)]
    t = pd.read_csv(ERRATA, dtype=str, keep_default_na=False)
    num = re.compile(r"\d[\d,]*(?:\.\d+)?")
    for label in t.correction.unique():
        hits = [w for w in entries if w.startswith(label)]
        if len(hits) != 1:
            raise SystemExit(f"errata.csv: '{label}' matches {len(hits)} CORRECTION entries, not 1")
    for w in entries:
        kinds = set(t[[w.startswith(c) for c in t.correction]].kind)
        if len(kinds) != 1:
            raise SystemExit(f"errata.csv: CORRECTION entry not classified (or both ways): {w[:80]}")
    pub = t[t.kind == "published"]
    for r in pub.itertuples():
        entry = next(w for w in entries if w.startswith(r.correction))
        if r.quote not in entry:
            raise SystemExit(f"errata.csv: quote not in its entry: {r.quote[:80]}")
        for v in (r.before, r.after):
            missing = ({x.rstrip(",.") for x in num.findall(v)} - {x.rstrip(",.") for x in num.findall(r.quote)})
            if missing or not v:
                raise SystemExit(f"errata.csv: value '{v}' not in its quote ({r.quote[:60]})")
    return t


def errata_md(T: Path) -> None:
    t = errata_rows((ROOT / "docs" / "decisions.md").read_text(encoding="utf-8"))
    pub = t[t.kind == "published"]
    n_process = int((t.kind == "process").sum())
    n_changed = len(pd.read_csv(ROOT / "docs" / "changes_4_0_0_results.csv", dtype=str))
    L = ["# Errata", "",
         "This file lists headline and page-visible changes. Every changed value in results.json is in "
         f"docs/changes_4_0_0_results.csv ({n_changed:,} for 4.0.0).", "",
         "The rows below, by the version that made them, give what changed, before and after, and why. They are "
         "generated by `code/src/14_data_repo.py` from the CORRECTION entries of `docs/decisions.md` that changed "
         "published data (`code/manifest/errata.csv` transcribes each before and after value, and the build checks "
         "that it appears in the entry, word for word); the last section lists, by code, every other value printed on "
         "the page that changed in 4.0.0.", "",
         f"Process corrections are not listed here: the {n_process} CORRECTION entries that changed how the analysis "
         "was done before its numbers were published, or only the wording of a draft, are in `docs/decisions.md` "
         "only. Chapter keys (`chapter_3` and so on) are those of `results.json`; the page numbers its chapters "
         "differently (README, Page chapters and results.json keys). To report an error: `CONTRIBUTING.md`.", ""]
    for version, g in pub.groupby("version", sort=False):
        L += [f"## {version}", "", "| What changed | Before | After | Why |", "|---|---|---|---|"]
        L += [f"| {r.what} | {r.before} | {r.after} | {r.why} |" for r in g.itertuples()]
        L.append("")
    L += page_visible_section("\n".join(L), n_changed)
    write(T / "ERRATA.md", "\n".join(L))


def page_visible_section(listed_text: str, n_changed: int) -> list:
    """Round 2 (2026-11-28): every other page-visible 4.0.0 change, found by code/src/errata_check.py against the
    page of 3.2.1 (the site's deployed branch), with the passage it is printed in on the 4.0.0 page."""
    ec = importlib.import_module("errata_check")
    site = ROOT.parent
    new = ec.previous_page(site, ec.PAGE_4_0_1)  # 5.0.0: the page as released, so the section cannot shrink
    ch = pd.read_csv(ROOT / "docs" / "changes_4_0_0_results.csv", dtype=str, keep_default_na=False)
    v = ec.page_visible_changes(ec.previous_page(site), new, ch)
    rest = v[[not ec.listed(listed_text, a) for a in v.after]]

    def cell(s):
        s = s.replace("|", "·").replace("*", "").strip(" ·")
        return s if len(s) <= 140 else s[:137].rstrip() + "..."
    L = ["## 4.0.0: other values printed on the page", "",
         f"The consequences, on the page, of the 4.0.0 corrections above: every value printed on the 3.2.1 page that "
         f"changed, found by `code/src/errata_check.py` among the {n_changed:,} changed results.json values (the "
         "same sentence or table row on both pages, once numbers are masked) and not already listed above. "
         f"{len(rest)} values.", "",
         "| Before | After | Where it is printed on the 4.0.0 page |", "|---|---|---|"]
    L += [f"| {r.before} | {r.after} | {cell(r.passage)} |" for r in rest.itertuples()]
    return L + [""]


def scripts(T: Path) -> None:
    write(T / "run_all.py", RUN_ALL.replace("STEPS_LITERAL", "[\n" + "".join(
        f"    ({s!r}, {a.split()!r}),\n" for s, a, _ in RUN_ORDER) + "]"))
    write(T / "code" / "tests" / "test_reproduction.py", TEST_REPRO)
    write(T / "code" / "tests" / "test_datapackage.py", TEST_DATAPACKAGE)
    write(T / "code" / "tests" / "test_version_guard.py", TEST_VERSION_GUARD)
    write(T / ".github" / "workflows" / "ci.yml", CI_WORKFLOW)
    write(T / ".github" / "dependabot.yml", DEPENDABOT)
    write(T / ".github" / "ISSUE_TEMPLATE" / "data_error.yml", ISSUE_TEMPLATE)
    write(T / "requirements.txt", "\n".join(PUBLIC_REQUIREMENTS) + "\n")
    lock = LOCKFILE.read_text(encoding="utf-8")
    norm = lambda x: x.lower().replace("_", "-").replace(".", "-")  # noqa: E731
    pinned = {norm(line.split(" ")[0].split(";")[0]) for line in lock.splitlines()
              if "==" in line and not line.startswith((" ", "#"))}
    stale = [r for r in PUBLIC_REQUIREMENTS if norm(r) not in pinned]
    if stale:  # the lockfile must pin exactly what requirements.txt asks for
        raise SystemExit(f"requirements.lock is stale ({stale}); regenerate it (see README)")
    write(T / "requirements.lock", lock)
    write(T / ".gitignore", "build/\n__pycache__/\n.pytest_cache/\n.env\n.venv/\n")
    write(T / ".gitattributes", "# Store every file byte for byte: INPUTS.csv and the reproduction test check SHA-256 "
                                "hashes.\n* -text\n")


def validate_datapackage(T: Path) -> None:
    """Build step (v2.2.0): frictionless must find 0 errors in datapackage.json, or the build stops."""
    import frictionless
    report = frictionless.validate(str(T / "datapackage.json"))
    errors = [e.message for e in report.errors] + [f"{t.name}: {e.message}" for t in report.tasks for e in t.errors]
    pkg = json.loads((T / "datapackage.json").read_text(encoding="utf-8"))
    errors += [f"{r['name']}: hash does not match {r['path']}" for r in pkg["resources"]
               if "hash" in r and r["hash"] != "sha256:" + sha256(T / r["path"])]
    if not report.valid or errors:
        raise SystemExit("datapackage.json does not validate:\n" + "\n".join(errors[:30]))
    print(f"datapackage.json: valid (frictionless {frictionless.__version__}, {len(report.tasks)} resources checked)")


# ------------------------------------------------------------------------------------------------ checks --
def scan(T: Path) -> dict:
    """Secrets (.env values, never printed), provider names and IDs, forbidden files, files over 50 MB."""
    files = [p for p in T.rglob("*") if p.is_file() and ".git" not in p.relative_to(T).parts
             and "build" not in p.relative_to(T).parts[:1]]
    env = ROOT / ".env"
    secrets = []
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            value = value.strip().strip('"')
            if name.strip() and len(value) >= 8:
                secrets.append((name.strip(), value.encode()))
    names, ids = set(), set()
    for z in sorted((RAW / "bdc").glob("bdc_us_provider_summary_by_geography_*.zip")):
        import zipfile
        zf = zipfile.ZipFile(z)
        for ch in pd.read_csv(zf.open(zf.namelist()[0]), dtype=str, chunksize=500_000,
                              usecols=lambda c: c in ("provider_id", "holding_company", "provider_name", "brand_name")):
            for col in ch.columns:
                vals = set(ch[col].dropna())
                (ids if col == "provider_id" else names).update(vals)
    names = {n for n in names if len(n) >= 6}
    out = {"files": len(files), "bytes": sum(p.stat().st_size for p in files),
           "over_50MB": [str(p.relative_to(T)) for p in files if p.stat().st_size > MAX_BYTES],
           "forbidden_names": [str(p.relative_to(T)) for p in files if any(n in str(p) for n in NEVER)],
           "secret_hits": {}, "provider_name_hits": {}, "provider_id_column_hits": [],
           "provider_names_checked": len(names), "provider_ids_known": len(ids)}
    name_pat = None
    if names:
        import re
        name_pat = re.compile("|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)), re.I)
    for p in files:
        b = p.read_bytes()
        for label, v in secrets:
            if v in b:
                out["secret_hits"].setdefault(label, []).append(str(p.relative_to(T)))
        if p.suffix.lower() in (".csv", ".json", ".md", ".txt", ".cff", ".py", ".yaml", ".html"):
            t = b.decode("utf-8", errors="replace")
            if name_pat:
                hits = sorted({m.group(0) for m in name_pat.finditer(t)})
                if hits:
                    out["provider_name_hits"][str(p.relative_to(T))] = hits[:12]
            if p.suffix.lower() in (".csv", ".json") and "provider_id" in t:
                out["provider_id_column_hits"].append(str(p.relative_to(T)))
        if p.suffix == ".parquet":
            cols = list(pd.read_parquet(p).columns)
            if any("provider" in c for c in cols):
                out["provider_id_column_hits"].append(str(p.relative_to(T)))
        # any table column whose values are mostly BDC provider IDs, whatever it is called
        if ids and p.suffix in (".csv", ".parquet"):
            try:
                df = pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p, dtype=str, keep_default_na=False)
            except Exception as err:  # reported, not hidden
                out.setdefault("unreadable_tables", []).append(f"{p.relative_to(T)}: {type(err).__name__}")
                continue
            for col in df.columns:
                vals = {str(v) for v in df[col].dropna().unique() if str(v) != ""}
                if len(vals) >= 5 and len(vals & ids) >= 0.5 * len(vals):
                    out.setdefault("provider_id_value_hits", []).append(f"{p.relative_to(T)}:{col}")
    out.setdefault("provider_id_value_hits", [])
    out["provider_names_note"] = ("The BDC summary files and listings used carry no provider names (0 found), so names "
                                  "are checked by column: no file has a provider_name, brand_name or holding_company "
                                  "column, and the FCC DIRS reports are county aggregates that name no provider.")
    return out


def main():
    T = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parents[1] / REPO_NAME
    keep_git = (T / ".git").exists()
    if T.exists():
        for p in T.iterdir():
            if p.name not in (".git", "build"):  # build/ is git-ignored; kept so a finished run can be retested
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    T.mkdir(parents=True, exist_ok=True)
    idx = copy_inputs(T)
    copy_analysis(T)
    version_snapshot(T)
    copy_code(T)
    copy_docs(T)
    plan = plan_as_committed(T)
    plan["addendum_4x"] = addendum_as_committed(T)
    deviations_md(T)
    errata_md(T)
    contributing_md(T)
    datasheet_md(T)
    pkg = datapackage(T, plan)
    codebook_md(T, pkg)
    citation_cff(T)
    changelog(T)
    licenses(T)
    ai_statement(T)
    sources_md(T, idx)
    readme(T, idx, plan)
    zenodo_json(T)  # after CITATION.cff: built from it, so the two cannot disagree
    scripts(T)
    validate_datapackage(T)
    report = scan(T)
    write(ROOT / "output" / "data_repo_scan.json", json.dumps(report, indent=1) + "\n")
    print(json.dumps({k: v for k, v in report.items()}, indent=1)[:4000])
    print("target:", T, "| kept .git:", keep_git, "| inputs:", len(idx), "| missing URL:",
          int((idx.url == "").sum()), "(derived files have none)")


if __name__ == "__main__":
    main()
