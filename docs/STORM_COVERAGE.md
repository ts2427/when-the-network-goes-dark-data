# Storm coverage

Written by `src/23_storm_inventory.py` (2026-11-28; `code/src/` in the data repository) from stored files and Tim's notes only; nothing was fetched. Every event, with its columns: `docs/storm_inventory.csv`.

| Status | Events |
|---|---|
| included | 22 |
| out of scope | 20 |
| pending manual download | 5 |
| candidate module | 4 |
| not retrievable | 1 |

## What is included

22 storms, 2017 to 2026, in the ten study states (Texas, Louisiana, Mississippi, Alabama, Florida, Georgia, South Carolina, North Carolina, Tennessee, Virginia), every report of each: Harvey (2017), Irma (2017), Nate (2017), Florence (2018), Michael (2018), Barry (2019), Dorian (2019), Laura (2020), Sally (2020), Delta (2020), Zeta (2020), Ida (2021), Nicholas (2021), Ian (2022), Nicole (2022), Idalia (2023), Beryl (2024), Debby (2024), Francine (2024), Helene (2024), Milton (2024), Isaias (2026). The inclusion rule is in `DATASHEET.md`.

## Candidate modules, in priority order

1. **Hurricane Matthew (2016).** In the study region (Florida to Virginia, Tim's note) and the same county-table era as 2017; needs its 8 reports downloaded by hand first (transition.fcc.gov is not requested). No cause columns.
2. **Hurricane Maria (2017).** The largest single record (107 reports, FCC 2017 season report); municipio and island tables without cause columns; a territorial module with its own geography (municipios, not counties).
3. **Hurricane Fiona (2022).** Two reports already in the manifest (out_of_scope); municipio table; a small first territorial test.
4. **Tropical Storm Laura, Puerto Rico and USVI (2020).** Territorial; its page was not read.
5. **Tropical Storm Isaias (2020), Connecticut.** Outside the study states (Connecticut only); a test of extending the region.

Other events on the FCC's listing are out of scope here (other hazards, or the Pacific basin) or pending a manual download (their pages or reports have not been read); see the inventory.

- **Pending manual download (5):** Hurricane Matthew (2016), Tropical Storm Henri (2021), Hurricane Lee (2023), Tropical Storm Ernesto (2024), Hurricane Sandy (2012).
- **Out of scope (20):** 6 in the Pacific basin, outside the Gulf/Southeast study region, and 14 other hazards.

## Known to be unavailable

- **Before 2007: no DIRS.** FCC 24-5 (para. 6) says DIRS was established in 2007 "in response to Hurricane Katrina", so Katrina (2005) and earlier storms have no DIRS reports.
- **2007 to 2015.** Not known: the FCC's listing has an Archives section (Sandy, the 2012 derecho, the Katrina Panel) whose pages were not read. Whether county reports exist for those years is open.
- **2016.** Matthew's reports are listed by the FCC but not stored; pending manual download.
- **Guam (Mawar, 2023).** Public reports stopped at the governor's request (Tim's note).

## How to add a storm

A new storm is added as a **module**: its own files beside the existing ones, so every published value is unchanged and the release is a **minor** version (`docs/update_procedure.md`, the versioning policy). Adding it into the main panel instead changes pooled results and is a major version.

1. Commit the module's analysis plan before reading its reports.
2. List its reports in `manifest/dirs_reports.csv` (storm, NHC ID, DIRS activation date, report date, DOC id, URLs), with its notices for the reporting area (`src/02b_reporting_areas.py`).
3. Download through the logged step (`src/02_download.py`: SHA-256 in `manifest/downloads.csv`); where a site refuses automated requests, record it and download by hand into `data/raw/sources/`.
4. Parse and validate (`src/03_parse_dirs.py`, `src/04_validate_dirs.py`); a new table layout gets its own parser branch and tests.
5. Map names to FIPS (or municipios, for a territorial module), add the covariates, and write the module's files; check that every existing file's SHA-256 is unchanged (`code/tests/test_version_guard.py`).
6. Log every decision in `docs/decisions.md`, add the module to the CHANGELOG, and release as a minor version.

## Candidate hazard datasets (listing only; nothing downloaded)

| Dataset | Licence | Access route | County aggregation | Status |
|---|---|---|---|---|
| NHC Tropical Cyclone Reports: storm surge and high-water-mark tables (all 22 storms) | U.S. government work; licence not checked | PDF reports at nhc.noaa.gov/data/tcr/ (one opened, Delta, for Part B) | Maximum surge or high-water mark per county from the tables' locations | Listed; not downloaded |
| USACE Hurricane Helene high-water marks | Not checked | lrd.usace.army.mil (Helene flood data collection page; not opened) | County maximum of the marks | Listed; not downloaded |
| NOAA Stage IV and MRMS rainfall | Not checked | NOAA/NCEP and NSSL distributions (not opened) | Storm-total rainfall averaged or maximised over each county's grid cells | Listed; not downloaded |
| OpenFEMA NFIP redacted claims | OpenFEMA terms (the project already shows OpenFEMA's disclaimer); this dataset not checked | OpenFEMA API | Claims and paid amounts per county and storm (date of loss) | Listed; not downloaded |
| IBTrACS | Not checked | NOAA NCEI | As for HURDAT2: distance and wind at closest approach | Listed; not downloaded (HURDAT2 already covers the Atlantic storms) |
| ERA5 gusts | Not checked | Copernicus Climate Data Store | Maximum gust over each county's grid cells | Listed; not downloaded |
| USGS ScienceBase data releases for STN (storm-tide and high-water-mark data) | Not checked | ScienceBase data releases only: the USGS STN web endpoint answered HTTP 403 before and is not used | County maximum of the marks | Listed; not downloaded |
