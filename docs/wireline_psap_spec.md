# Wireline/PSAP module: extraction spec (4.1.0)

Source: the FCC DIRS "Communications Status Report" PDFs, one per report, for the 178 reports whose row in
`manifest/dirs_reports.csv` has `status == "ok"` (the PDFs are `data/raw/dirs/<doc_id>.pdf`; read through `config.RAW`
so the same code runs in the data repository, where RAW is `data/input`). Read the PDFs only (the FCC's `.txt` files
omit the 911 section in about a third of the reports). Two sections of each report are read:

- **"Cable Systems and Wireline (Combined)"**: subscribers out of service, as printed.
- **"911 Services"**: the status of Public Safety Answering Points (PSAPs), as printed.

Discipline: one row per report x geography (x status, for PSAPs) as printed; no imputation (a value not printed is
blank, never inferred, never summed into a total the FCC did not print); FCC inconsistencies are flagged, never
"fixed"; no allocation to counties. Never name a provider (no provider is named in these sections; if a sentence
does, leave the name out). PSAP names are public agencies and are kept as printed.

## Output 1: `cable_wireline.csv`

One row per report and geography as printed. A report whose section prints no figure gets one row with
geography `none printed`.

| column | meaning |
|---|---|
| doc_id | e.g. DOC-354510A1 |
| storm | manifest storm_name |
| report_date | manifest report_date (YYYY-MM-DD) |
| geography | `disaster area` (an area-wide figure, including "the affected area(s)" and a figure for several named states together), a two-letter state code (a state table row, a state list item, or a sentence that names exactly one state, e.g. "in the affected areas in Florida" -> FL, "in the disaster area in Louisiana" -> LA, "in Florida" -> FL), or `none printed` |
| states_named | for a `disaster area` sentence that names several states, their codes joined with ";" (e.g. `AL;FL;GA`), else blank |
| subscribers_out | integer as printed (commas removed); blank when the printed value is "None" or no figure is printed |
| printed | the value exactly as printed (e.g. `7,184,909`, `None`); blank for `none printed` |
| at_least | `y` if the figure is printed as "at least N", else `n` |
| form | `sentence`, `state table` (a "State / Subscribers Out of Service" table of two-letter codes), `state list` (state names then numbers, or "State: N" items), `statement only` (no figure) |
| previous_day_printed | the integer in "(up/down from N yesterday)" or "This is down from N yesterday" for this geography; blank if none |

State tables: rows are `XX N` pairs after the header; a stray page or footnote number between the header and the
first pair (Zeta DOC-367882A1 prints "10") is not a row. State lists: Ida prints the names first and then the
numbers in the same order ("Alabama Louisiana Mississippi 478 338,115 16,106"); Ian prints "Florida: 441,799 Georgia:
None South Carolina: 36,620". Text after "The following chart" is chart axis labels, not values: ignore it.
Switching-centre counts (Harvey, Irma 2017) are not part of this table.

## Output 2: `psap_status.csv`

One row per report x geography x status, as printed.

| column | meaning |
|---|---|
| doc_id, storm, report_date | as above |
| geography | two-letter state code where the text gives the state (a "Florida:" heading or bullet, "in Louisiana", "NC:", or a state suffix on every named PSAP such as "Kennesaw PD GA" / "Portland Police Department, TX"), else `disaster area` |
| status | one of the categories below |
| psaps | integer: the printed count if a count is printed for this geography and status ("9 PSAPs have been re-routed with ALI", "Two PSAPs ...", "Down with no re-routes: 3"), else the number of PSAPs named for it; 0 for a "none" statement |
| count_basis | `printed` (a number or number word printed for this row), `named` (counted from the names listed), `none statement` (psaps = 0 from a sentence saying there are none) |
| psaps_named | the PSAP names listed for this row, as printed, joined with "; " (state suffixes kept as printed); blank if none are named |

Status categories (map the printed wording; ALI = automatic location information = "location information"):

- `down` — down, out of service, down with no re-route(s), "is down with calls rerouted to ..." counts as `down`
- `rerouted with location` — rerouted/re-routed (to another PSAP, to back-up PSAPs, to an alternate trunk or admin line) with ALI / with location information
- `rerouted without location` — rerouted ... without ALI / without location information / with no location information
- `rerouted, location not stated` — rerouted with nothing said about location
- `operational without location` — operational / up / receiving 911 calls without ALI or with no location information
- `operational without location or number` — operational without ALI or ANI
- `operational with location` — listed as operational with ALI / with location information (added 2026-12-02: Helene
  DOC-406144A1 prints "The following PSAP is operational with ALI: Greer County")
- `affected (any)` — only for "none" statements about all PSAPs ("no PSAPs reported as affected", "no outages affecting PSAPs", "all PSAPs ... fully functional/operational", "No PSAPs reported being out of service" when it is the only statement for that geography) — psaps = 0
- `down` with psaps = 0 — for "No PSAPs are reported as being down" / "no PSAPs reported down"
- `rerouted (any)` with psaps = 0 — for "No PSAPs are reported as being rerouted"

Not rows: PSAPs listed as restored, "taken off the list", "now fully operational", "was reported as down, but has since
been restored"; sentences such as "All PSAPs are receiving location information"; chart text ("The following chart
..."). "Partially re-routed" counts under its re-route status. A PSAP named in two statuses in one report is counted
in each, as printed.

## Output 3: `psap_printed_totals.csv`

Every printed total of PSAPs (a total over statuses, or a count printed for a geography that the rows can be
checked against), one row per report and geography.

| column | meaning |
|---|---|
| doc_id, storm, report_date | as above |
| geography | as in output 2 |
| scope | `affected (any)` for "a total of N PSAPs affected"; `rerouted (any)` for "Six PSAPs in North Carolina have their 911 calls rerouted" |
| printed_total | integer (number words converted) |
| previous_day_printed | "(up from 9 yesterday)" -> 9; "(same as yesterday)" -> the same number; "none yesterday" -> 0; blank if none |

Write each CSV with a header, UTF-8, "\n" line endings, rows sorted by (report_date, doc_id, geography, status or
scope), `index=False`.
