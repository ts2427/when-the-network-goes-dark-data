# Changelog

This project follows [Semantic Versioning](https://semver.org/) (since 4.0.0, stated exactly): major: an existing published value, or the meaning of a variable, changes; minor: rows, storms, files or variables are added and every existing published value is unchanged; patch: no value changes (bytes may change, for example a format or documentation fix, and the changelog says so).

## [5.0.0] - 2026-12-13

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
- context/dirs_cable_wireline.csv, Ida DOC-375778A1 (2021-09-15): "Louisiana Texas / 102,376 12,461": none printed -> LA 102,376 (Ida); TX 12,461 (Nicholas). Step 17's state-list pattern needed "by state in the disaster area;"; this report adds "in Louisiana and Texas" before the semicolon.
- context/dirs_cable_wireline.csv, Ida DOC-375808A1 (2021-09-16): "Louisiana Texas / 104,417 23,416": none printed -> LA 104,417 (Ida); TX 23,416 (Nicholas). Step 17's state-list pattern needed "by state in the disaster area;"; this report adds "in Louisiana and Texas" before the semicolon.
- context/dirs_cable_wireline.csv, Zeta DOC-367882A1 (2020-10-30): state table "AL 110,054 FL 1,434 GA 86,256 LA 181,885 MS 52,841 NC 126,416 SC 45,248": AL 110,054 only -> FL 1,434; GA 86,256; LA 181,885; MS 52,841; NC 126,416; SC 45,248 added. The report's text file has no cable section, and step 17's PDF reading put the FL to SC rows after the page number "10", away from the table header.
- context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346381A1 (2017-08-28): "There are at least 189,487 subscribers (up from at least 148,565 yesterday) out of service in the affected area.": blank -> 148,565. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346419A1 (2017-08-29): "There are at least 283,593 subscribers (up from at least 189,487 yesterday) out of service in the affected area.": blank -> 189,487. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346445A1 (2017-08-30): "There are at least 267,426 subscribers (down from at least 283,593 yesterday) out of service in the affected area.": blank -> 283,593. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346455A1 (2017-08-31): "There are at least 270,139 subscribers (slightly up from at least 267,426 yesterday) out of service in the affected area.": blank -> 267,426. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346475A1 (2017-09-01): "There are at least 238,259 subscribers (down from at least 270,139 yesterday) out of service in the affected area.": blank -> 270,139. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346477A1 (2017-09-02): "There are at least 197,142 subscribers (down from at least 238,259 yesterday) out of service in the affected area.": blank -> 238,259. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346478A1 (2017-09-03): "There are at least 164,544 subscribers (down from at least 179,981 yesterday) out of service in the affected area.": blank -> 179,981. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346482A1 (2017-09-04): "There are at least 158,086 subscribers (down from at least 164,544 yesterday) out of service in the affected area.": blank -> 164,544. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346499A1 (2017-09-05): "There are at least 153,850 subscribers (down from at least 158,086 yesterday) out of service in the affected area.": blank -> 158,086. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Irma DOC-346759A1 (2017-09-16): "There are at least 1,308,186 (down from at least 1,691,484 yesterday) subscribers out of service in the affected areas in Florida.": blank -> 1,691,484. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Irma DOC-346761A1 (2017-09-17): "There are at least 1,115,752 (down from at least 1,308,186 yesterday) subscribers out of service in the affected areas in Florida.": blank -> 1,308,186. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Irma DOC-346768A1 (2017-09-18): "There are at least 893,409 (down from at least 1,115,752 yesterday) subscribers out of service in the affected areas in Florida.": blank -> 1,115,752. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Ian DOC-387727A1 (2022-09-29): "This is up from 26,716 subscribers out of service yesterday.": blank -> 26,716. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Ian DOC-387791A1 (2022-09-30): "This is down from 525,966 subscribers out of service yesterday.": blank -> 525,966. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Helene DOC-406099A1 (2024-10-02): "Cable and wireline companies reported 654,220 (down from 750,761) subscribers out of service in the disaster area.": blank -> 750,761. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv previous_day_printed, Helene DOC-406144A1 (2024-10-03): "Cable and wireline companies reported 598,411 (down from 654,220) subscribers out of service in the disaster area.": blank -> 654,220. Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday".
- context/dirs_cable_wireline.csv source column (118 rows): txt -> pdf. Every figure now comes from the module, which reads the PDFs only.
- results.json chapter_3 > storms > Florence > cable_wireline_subs_out_at_peak (peak report 2018-09-15; cable_peak_basis "sum of printed states"): blank -> 74,622. The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13).
- results.json chapter_3 > storms > Michael > cable_wireline_subs_out_at_peak (peak report 2018-10-11; cable_peak_basis "sum of printed states"): blank -> 264,169. The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13).
- results.json chapter_3 > storms > Barry > cable_wireline_subs_out_at_peak (peak report 2019-07-14; cable_peak_basis "sum of printed states"): blank -> 44,249. The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13).
- results.json chapter_3 > storms > Dorian > cable_wireline_subs_out_at_peak (peak report 2019-09-06; cable_peak_basis "sum of printed states"): blank -> 147,772. The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13).
- results.json chapter_3 > storms > Ida > cable_wireline_subs_out_at_peak (peak report 2021-08-30; cable_peak_basis "sum of printed states"): blank -> 354,699. The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13).
- results.json chapter_3 > storms > Nicholas > cable_wireline_subs_out_at_peak (peak report 2021-09-15, shared with Ida; cable_peak_basis "Texas only; Louisiana figure covers both storms and stays with Ida"): blank -> 12,461. The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13).
- Page, peaks table: Ida's and Nicholas's cable and wireline subscribers at peak: not printed -> Ida 354,699 (sum of state figures, marked); Nicholas 12,461 (Texas only, shared report, marked). Both peak reports print the figure by state; the v4.0.1 page said "not printed".
- context/dirs_cable_wireline.csv previous_day_check, Harvey DOC-346478A1 (2017-09-03): printed previous day 179,981; previous report 197,142: blank -> mismatch (179,981 printed; 197,142 in the previous report). An FCC inconsistency, flagged and kept as printed; the check could not run while the previous-day figure was blank.
- context/dirs_cable_wireline.csv previous_day_check, Helene DOC-406099A1 (2024-10-02): printed previous day 750,761; previous report 796,999: blank -> mismatch (750,761 printed; 796,999 in the previous report). An FCC inconsistency, flagged and kept as printed; the check could not run while the previous-day figure was blank.
- results.json chapter_9 notes[3] (the page's rule-period note): FCC 26-34: FCC 26-34's changes from June 30, 2026 (Federal Register publication) -> FCC 26-34's exemption and end of the final report from June 30, 2026 (Federal Register 2026-13155; its revised reporting list is delayed indefinitely). Amendatory instruction 3 is delayed indefinitely; the note now names only what is in force.

### Added
- `data/modules/wireline_psap/`: cable and wireline subscribers out of service (241 rows; 174 of 178 reports print a figure, for the whole reporting area or by state, never by county) and the
  status of Public Safety Answering Points, the 911 call centres (405 rows: every report, by status and state as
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
- `.zenodo.json` subjects: 6 Library of Congress Subject Headings, each checked on id.loc.gov
  (`code/manifest/subjects.csv`): Hurricanes, Cell phone systems, Electric power failures, Emergency communication systems, Telecommunication systems, Emergency management. Two are new (Telecommunication systems, Emergency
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

## [4.0.1] - 2026-12-02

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

## [4.0.0] - 2026-11-28

Corrections from reviews of v3.2.1 and of this release before it was published (2026-11-27, and two rounds on
2026-11-28), run by AI review agents, not people (`AI_ASSISTANCE.md`; nothing has been peer reviewed), and a search of
the wider public FCC record. **Published numbers change**, so this is a major version: headline values, and every value
printed on the page that changed, are in `ERRATA.md`; every changed `results.json` value (2,070) is in
`docs/changes_4_0_0_results.csv`. The FCC's reports were not re-keyed: a second extraction of all 10,051 v3.2.1 rows,
run by an AI review agent with its own extractor and scripts, found no transcription error; the changes come from
reports wrongly excluded, a parser gap, an interval method and documentation errors.

### Fixed (published values change)
- Four reports were excluded by this project's own checker, not by FCC errors, and are restored: Laura 2020-08-28,
  08-29 and 08-30 (DOC-366519A1, DOC-366524A1, DOC-366526A1) and Helene 2024-10-04 (DOC-406197A1). The second reading
  now confirms a row split across two or three lines of the PDF's plain text ("SAN ... AUGUSTINE"), and the parser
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
- Laura 2020-09-01 (DOC-366601A1): its printed time ("September1, 2020 at 12:00 p.m.") is read, so
  `as_of_imputed` is False.
- The page's chapter 3 (`chapter_4`), the median time to 50% restored: its storm-bootstrap interval had no upper end
  (643 of 2,000 draws had no finite median, because of the one censored storm, Nicholas). Each draw now places every
  censored storm above every observed time (the worst case), and the method strings say so: 2 (from 2, no upper limit)
  becomes 2 (1.98 to 3.0). The point value does not change; the time to 90% restored still has no median and no
  interval (14 of 20 storms censored).

### Fixed (no value changes)
- State-code total lines ("GA - 13083 1293 9.88% ...", Helene 2024-09-28) are read; the note that this report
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
- The page's "Why this happens" layer (`code/src/why_layer.py`) and its citations log,
  `data/raw/why_citations_2026-11-28.csv`: each claim with its source, address, retrieval time, the quotation that
  supports it and its status (85 claims: 71 verified, 6 softened, 3 pending manual download, 3 refused, 2 dropped).
- `data/derived/` (new files; no existing value changes): `cause_quality_flags.csv` (Delta's and Zeta's cause fields
  flagged "anomalous"), `cause_carryover_check.csv` (the counties listed in both storms' reports, for Laura to
  Delta, Sally to Zeta and Helene to Milton), `delta_zeta_pdf_check.csv` (their rows re-read from the PDFs),
  `cause_shares_sensitivity.csv` (the pooled cause shares with and without Delta and Zeta),
  `sensitivity_helene_milton_overlap.csv` (the plan's Helene-Milton overlap display, run late and logged as a
  deviation in `DEVIATIONS.md`) and `external_headline_check.csv` (our numbers beside figures the FCC states in text,
  with each mismatch explained). The single-report sensitivity (the storm-counties listed in a single report, and the
  Virginia rows of DOC-366524A1) is in `docs/sensitivity_single_report_counties.csv`.
- `docs/storm_inventory.csv` (52 events from the FCC's DIRS listings, with what this dataset holds for each) and
  `docs/STORM_COVERAGE.md`; the gap audit, `docs/gap_audit_2026-11-28.md` (what was searched, found and not found); and
  `docs/manual_downloads_needed.csv` (sources that refused automated requests, to be downloaded by hand).
- An analysis plan addendum, proposed and not yet run (`docs/analysis_plan.md`, "Addendum — proposed, not yet run
  (2026-11-28)").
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
- The datasheet gives a contact and the disclosure, which the README and the page share: "Unfunded work on public
  data. The views are the author's alone." It names chapters by their `results.json` keys.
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
(`docs/analysis_plan_addendum_4x.md`, committed on its own as
`docs/analysis_plan_addendum_4x_as_committed_d7bdc66.md` with its SHA-256 before any of its sources was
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
  Hurricane Michael (DOC-357387A1), 12 figures; Olukola et al. (2026), Helene and Irma: the Helene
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
  Irma (80) is transcribed with its page in `code/manifest/external_fcc_2017_report.csv` and compared with the
  matching report by the new step `code/src/15_external_validation.py`: 55 match, 4
  match once the FCC's dropped decimals are allowed for, 1 is consistent with a figure given in words,
  10 differ and 10 cannot be compared (switching centers, PSAPs, broadcast stations,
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
- The version 3.0.0 DOI (10.5281/zenodo.24514963) in `CITATION.cff` and the README (added after its
  release).

### Note on the 3.0.0 archive
- The 3.0.0 archive on Zenodo (10.5281/zenodo.24514963) holds a decision log (`docs/decisions.md`) that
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
- Counts: storms 21 to 22, reports in use 167 to 169, excluded reports 7 to 5.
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
  (10.5281/zenodo.24480432) is in `CITATION.cff` and the README.

## [2.1.0] - 2026-11-23

### Added
- Chapter 14, "How complete are the FCC's public reports?" (exploratory: a descriptive summary of the existing
  validation results; addendum entry V2.1-1, committed before it was computed). For each storm and each year:
  reports with cause columns, causes short of or above sites out, headline mismatches, missing state totals, counties
  in the table but not the county list, counties outside the notice area, the backup-power column, and excluded
  reports, each with its denominator, plus a one-line summary per year. New key `v2_1_1_report_card` in
  `results.json`, written by `code/src/12_v2_analysis.py report_card` from the validation outputs; no new data.
- The Zenodo DOIs (concept 10.5281/zenodo.24477809; version 2.0.0: 10.5281/zenodo.24477811) in `CITATION.cff` and the README, with a DOI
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
