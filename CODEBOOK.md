# Codebook

Generated from `datapackage.json` by `code/src/14_data_repo.py`; edit the package, not this file. Missing values are empty cells. Every variable's limitation is in the last column.

## `data/analysis/dirs_county_day.csv`

One row per county per FCC DIRS report in use (174 reports, 22 storms).

Primary key: `storm_key`, `doc_id`, `fips`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `storm_key` | string |  | Storm key: NHC ID and DIRS activation date, joined by an underscore. | Names repeat across years (Isaias 2020 and 2026); always join on this key, not the name. |
| `nhc_id` | string |  | National Hurricane Center storm ID (basin, number, year). |  |
| `storm` | string |  | Storm name. | Not unique across years. |
| `dirs_activation_date` | date |  | Date the FCC activated DIRS for the storm. |  |
| `rule_period` | string |  | FCC rule period by activation date. P0: Voluntary DIRS, voluntary Framework (2016-01-01 to 2024-04-30); P1: MDRI in force, DIRS voluntary (2024-05-01 to 2025-02-19); P2: MDRI + mandatory DIRS (2025-02-20 to 2026-06-29); P3: Mandatory DIRS, with FCC 26-34 in effect from 2026-06-30 (its revised reporting list and public-safety networks paragraph, 47 CFR 4.18(a)(1)–(5) and (c), delayed indefinitely) (2026-06-30 to present). | Descriptive grouping only; periods differ in storms, hazards and filers. |
| `doc_id` | string |  | FCC EDOCS document number of the report. |  |
| `report_date` | date |  | Date of the report. |  |
| `as_of_utc` | datetime | UTC | The report's stated as-of time, in UTC. | Where the report prints none, set to 12:00 Eastern on the report date (as_of_imputed). |
| `as_of_imputed` | boolean |  | True when as_of_utc was set to 12:00 Eastern because the report prints no time. |  |
| `report_status` | string |  | Validation status of the report (step 4): ok, flagged (a check raised a note) or known_fcc_inconsistency (a stated total the FCC's own rows do not sum to, listed in code/manifest/known_fcc_inconsistencies.csv). | Excluded reports are not in the file. |
| `state` | string |  | State, as printed. | Ten study states only. |
| `county` | string |  | County as printed by the FCC; case and suffix vary by report format. | Use fips or county_name_census. |
| `county_name_census` | string |  | The county's 2020 Census name for its FIPS code (NAMELSAD form, e.g. "Baldwin County", "Orleans Parish"), from data/input/census/national_county2020.txt. | Added in 4.0.0. One name per FIPS across every report. |
| `fips` | string |  | Five-digit county FIPS code (with leading zero). | Mapped from the printed name with code/manifest/fips_exceptions.csv. |
| `sites_served` | integer | sites | Cell sites served in the county, as reported. | The denominator differs by storm and report; compare percentages with care. Cell sites as reported by providers to the FCC; a site out is not a count of people without service (the FCC's caveat). |
| `sites_out` | integer | sites | Cell sites out of service in the county, as reported. | Cell sites as reported by providers to the FCC; a site out is not a count of people without service (the FCC's caveat). |
| `pct_out` | number | percent | Percent of sites out, as printed (computed from the two counts where not printed). | Where pct_printed is false the value is computed, not printed. |
| `pct_printed` | boolean |  | True when the report printed the percent column. |  |
| `out_damage` | integer | sites | Sites out due to damage, as reported. | Blank where the report has no cause columns. Causes can overlap (see out_overattributed). |
| `out_transport` | integer | sites | Sites out due to transport (backhaul), as reported. | Blank where the report has no cause columns. |
| `out_power` | integer | sites | Sites out due to power, as reported. | Blank where the report has no cause columns. |
| `on_backup_power` | integer | sites | Sites operating on backup power, as reported. | Blank where the report has no such column. Not a measure of sites about to fail. |
| `out_unattributed` | integer | sites | Sites out with no cause given: sites_out minus the three causes, never below 0. | Blank where the report has no cause columns. Kept apart from out_overattributed; never net them. |
| `out_overattributed` | integer | sites | Causes in excess of sites out (sites counted under more than one cause). | Blank where the report has no cause columns. |
| `area_status` | string |  | Whether the county is in the FCC's notice area on the report date: inside, inside_spelling_variant, outside_notice_area or table_not_in_list. | From the FCC's notices (code/manifest/reporting_areas.csv). |
| `fema_declared` | boolean |  | True if OpenFEMA lists a declaration for the storm covering the county. | Context for reuse only; no result uses it. This product uses the Federal Emergency Management Agency's OpenFEMA API, but is not endorsed by FEMA. |
| `time_flag` | string |  | Blank, or pre_onset_likely_marco for Laura's Aug 25, 2020 report (the FCC's combined Marco and Laura report), which is kept but left out of every time-based result. |  |

## `data/analysis/storms.csv`

One row per storm with a DIRS activation in scope, including storms with no usable report.

Primary key: `storm_key`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `nhc_id` | string |  | National Hurricane Center storm ID. |  |
| `dirs_activation_date` | date |  | Date the FCC activated DIRS. |  |
| `storm_key` | string |  | NHC ID and DIRS activation date. |  |
| `storm` | string |  | Storm name. | Not unique across years. |
| `rule_period` | string |  | FCC rule period by activation date. P0: Voluntary DIRS, voluntary Framework (2016-01-01 to 2024-04-30); P1: MDRI in force, DIRS voluntary (2024-05-01 to 2025-02-19); P2: MDRI + mandatory DIRS (2025-02-20 to 2026-06-29); P3: Mandatory DIRS, with FCC 26-34 in effect from 2026-06-30 (its revised reporting list and public-safety networks paragraph, 47 CFR 4.18(a)(1)–(5) and (c), delayed indefinitely) (2026-06-30 to present). | Blank for storms not in the panel. |
| `landfall_utc` | datetime | UTC | Day 0: the first time the storm's 34-kt wind radii reach a study-state county (fallback: first study-state landfall at tropical-storm strength or above). | Defined from NHC best-track radii; see docs/decisions.md (2026-11-23). |
| `landfall_source` | string |  | Which rule set day 0. |  |
| `previous_landfall_utc` | datetime | UTC | Day 0 under the original rule (kept for chapter 8's comparison). | Superseded; not used for the main results. |
| `interim_landfall_utc` | datetime | UTC | Day 0 under the first 2026-11-23 rule (kept for comparison). | Superseded; not used for the main results. |
| `n_reports` | integer | reports | Reports in the panel. | Blank for storms not in the panel. DOC-375778A1 and DOC-375808A1 are shared by Ida and Nicholas and counted for both, so the column sums to more than the reports used (README, Report counts). |
| `n_counties` | integer | counties | Counties in the panel. | Blank for storms not in the panel. |
| `first_report` | date |  | First report date in the panel. |  |
| `last_report` | date |  | Last report date in the panel. | The FCC's last public report, not the end of outages. |
| `excluded_reports` | string |  | Reports left out, with date and reason. |  |
| `in_panel` | boolean |  | True if the storm has at least one report in the panel. |  |

## `data/analysis/panel_analysis_ready.csv`

The rows of dirs_county_day.csv, in the same order, joined with EAGLE-I power outages and coverage flags, exposure and wind zone, day 0, SVI 2022, ACS 2022 and the BDC provider counts and chapter 13 group. Built by code/src/12b_analysis_ready.py; load it with load_panel() in code/src/load.py. Counts are integers; other numbers are written to 10 significant digits.

Primary key: `storm_key`, `doc_id`, `fips`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `storm_key` | string |  | Storm key: NHC ID and DIRS activation date, joined by an underscore. | Names repeat across years (Isaias 2020 and 2026); always join on this key, not the name. |
| `nhc_id` | string |  | National Hurricane Center storm ID (basin, number, year). |  |
| `storm` | string |  | Storm name. | Not unique across years. |
| `dirs_activation_date` | date |  | Date the FCC activated DIRS for the storm. |  |
| `rule_period` | string |  | FCC rule period by activation date. P0: Voluntary DIRS, voluntary Framework (2016-01-01 to 2024-04-30); P1: MDRI in force, DIRS voluntary (2024-05-01 to 2025-02-19); P2: MDRI + mandatory DIRS (2025-02-20 to 2026-06-29); P3: Mandatory DIRS, with FCC 26-34 in effect from 2026-06-30 (its revised reporting list and public-safety networks paragraph, 47 CFR 4.18(a)(1)–(5) and (c), delayed indefinitely) (2026-06-30 to present). | Descriptive grouping only; periods differ in storms, hazards and filers. |
| `doc_id` | string |  | FCC EDOCS document number of the report. |  |
| `report_date` | date |  | Date of the report. |  |
| `as_of_utc` | datetime | UTC | The report's stated as-of time, in UTC. | Where the report prints none, set to 12:00 Eastern on the report date (as_of_imputed). |
| `as_of_imputed` | boolean |  | True when as_of_utc was set to 12:00 Eastern because the report prints no time. |  |
| `report_status` | string |  | Validation status of the report (step 4): ok, flagged (a check raised a note) or known_fcc_inconsistency (a stated total the FCC's own rows do not sum to, listed in code/manifest/known_fcc_inconsistencies.csv). | Excluded reports are not in the file. |
| `state` | string |  | State, as printed. | Ten study states only. |
| `county` | string |  | County as printed by the FCC; case and suffix vary by report format. | Use fips or county_name_census. |
| `county_name_census` | string |  | The county's 2020 Census name for its FIPS code (NAMELSAD form, e.g. "Baldwin County", "Orleans Parish"), from data/input/census/national_county2020.txt. | Added in 4.0.0. One name per FIPS across every report. |
| `fips` | string |  | Five-digit county FIPS code (with leading zero). | Mapped from the printed name with code/manifest/fips_exceptions.csv. |
| `sites_served` | integer | sites | Cell sites served in the county, as reported. | The denominator differs by storm and report; compare percentages with care. Cell sites as reported by providers to the FCC; a site out is not a count of people without service (the FCC's caveat). |
| `sites_out` | integer | sites | Cell sites out of service in the county, as reported. | Cell sites as reported by providers to the FCC; a site out is not a count of people without service (the FCC's caveat). |
| `pct_out` | number | percent | Percent of sites out, as printed (computed from the two counts where not printed). | Where pct_printed is false the value is computed, not printed. |
| `pct_printed` | boolean |  | True when the report printed the percent column. |  |
| `out_damage` | integer | sites | Sites out due to damage, as reported. | Blank where the report has no cause columns. Causes can overlap (see out_overattributed). |
| `out_transport` | integer | sites | Sites out due to transport (backhaul), as reported. | Blank where the report has no cause columns. |
| `out_power` | integer | sites | Sites out due to power, as reported. | Blank where the report has no cause columns. |
| `on_backup_power` | integer | sites | Sites operating on backup power, as reported. | Blank where the report has no such column. Not a measure of sites about to fail. |
| `out_unattributed` | integer | sites | Sites out with no cause given: sites_out minus the three causes, never below 0. | Blank where the report has no cause columns. Kept apart from out_overattributed; never net them. |
| `out_overattributed` | integer | sites | Causes in excess of sites out (sites counted under more than one cause). | Blank where the report has no cause columns. |
| `area_status` | string |  | Whether the county is in the FCC's notice area on the report date: inside, inside_spelling_variant, outside_notice_area or table_not_in_list. | From the FCC's notices (code/manifest/reporting_areas.csv). |
| `fema_declared` | boolean |  | True if OpenFEMA lists a declaration for the storm covering the county. | Context for reuse only; no result uses it. This product uses the Federal Emergency Management Agency's OpenFEMA API, but is not endorsed by FEMA. |
| `time_flag` | string |  | Blank, or pre_onset_likely_marco for Laura's Aug 25, 2020 report (the FCC's combined Marco and Laura report), which is kept but left out of every time-based result. |  |
| `eaglei_time` | datetime | UTC | Time of the EAGLE-I record matched to the report's as-of time. | Blank when no record lies within 30 minutes. |
| `eaglei_match` | string |  | EAGLE-I match at the as-of time: matched, no_record_within_30min, county_not_in_eaglei_window, no_as_of_time or no_eaglei_release (Isaias 2026; EAGLE-I ends in 2025). |  |
| `eaglei_gap_min` | number | minutes | Minutes between the matched record and the as-of time. |  |
| `eaglei_customers_out` | integer | customers | Electricity customers out at the as-of time. | ORNL/DOE EAGLE-I (CC BY 4.0); 'customers' are meters. Blank where no EAGLE-I record lies within 30 minutes of the time (never set to zero); see eaglei_match. |
| `eaglei_customers_out_6h` | integer | customers | Customers out 6 hours before the as-of time. | ORNL/DOE EAGLE-I (CC BY 4.0); 'customers' are meters. Blank where no EAGLE-I record lies within 30 minutes of the time (never set to zero); see eaglei_match. |
| `eaglei_customers_out_12h` | integer | customers | Customers out 12 hours before. | ORNL/DOE EAGLE-I (CC BY 4.0); 'customers' are meters. Blank where no EAGLE-I record lies within 30 minutes of the time (never set to zero); see eaglei_match. |
| `eaglei_customers_out_24h` | integer | customers | Customers out 24 hours before. | ORNL/DOE EAGLE-I (CC BY 4.0); 'customers' are meters. Blank where no EAGLE-I record lies within 30 minutes of the time (never set to zero); see eaglei_match. |
| `eaglei_customers_out_zero_filled` | integer | customers | As eaglei_customers_out, with no record counted as 0 where the county has an EAGLE-I record in the storm's window. | Sensitivity display only. |
| `eaglei_modeled_customers` | integer | customers | EAGLE-I modeled customers in the county (MCC.csv). | Below observed outages in some counties; see eaglei_mcc_flag. |
| `eaglei_pct_out` | number | percent | eaglei_customers_out as a percent of eaglei_modeled_customers. | Not used where eaglei_mcc_flag is not ok. |
| `eaglei_max_out_in_window` | integer | customers | Highest customers out in the storm's EAGLE-I window (21 days before activation to 21 days after deactivation). |  |
| `eaglei_release` | boolean |  | True if EAGLE-I covers the storm's year (through 2025). |  |
| `eaglei_mcc_flag` | string |  | ok, mcc_below_observed_outages (percent out not used) or no_mcc. |  |
| `eaglei_coverage_flag` | string |  | ok, low_coverage (state's minimum covered share below 0.75 that year; kept), coverage_unknown (no published coverage for the year) or no_eaglei_release. | Coverage is published by state and year only (2018-2022). |
| `eaglei_state_min_covered` | number | share (0-1) | State's minimum share of customers covered by EAGLE-I in the storm year. | Blank when not published. |
| `eaglei_state_max_covered` | number | share (0-1) | State's maximum share of customers covered in the storm year. | Blank when not published. |
| `min_dist_km` | number | km | Distance from the county's Census internal point to the storm's track (15-minute interpolation). | NHC HURDAT2; Isaias 2026 from the GIS best track. |
| `wind_kt_at_closest` | number | knots | Storm's maximum sustained wind at the track point closest to the county. |  |
| `in_34kt` | boolean |  | True if the county's internal point fell inside the 34-knot wind radii at some time. |  |
| `in_50kt` | boolean |  | True if inside the 50-knot wind radii at some time. |  |
| `in_64kt` | boolean |  | True if inside the 64-knot wind radii at some time. |  |
| `wind_zone` | string |  | Chapter 7's wind zone from the three radii: inside 64 kt, 50-64 kt, 34-50 kt or outside 34 kt. |  |
| `first_34kt_utc` | datetime | UTC | First time the county was inside the 34-knot wind radii. | Blank if never inside. |
| `nearest_landfall_utc` | datetime | UTC | The storm's HURDAT2 landfall nearest the county. | Blank for Isaias 2026 (no landfall marker in the GIS best track). |
| `nearest_landfall_km` | number | km | Distance from the county to that landfall. |  |
| `track_source` | string |  | HURDAT2 or GIS best track (Isaias 2026). |  |
| `landfall_utc` | datetime | UTC | Day 0: the first time the storm's 34-knot wind radii reach a study-state county. | Same for every county of a storm; see storms.csv. |
| `landfall_source` | string |  | Which rule set day 0. |  |
| `days_since_landfall` | number | days | Deprecated alias of days_since_day0 (same values), kept until 4.0.0. | Use days_since_day0: day 0 is not always a landfall (see landfall_source). |
| `days_since_day0` | number | days | Days from day 0 to the report's as-of time (since 3.1.0). |  |
| `svi_overall` | number | percentile (0-1) | CDC/ATSDR SVI 2022 overall national percentile rank (RPL_THEMES). | Chapter 8's quartiles are of the at-risk storm-counties, not of this column's national cut points. |
| `svi_socioeconomic` | number | percentile (0-1) | SVI 2022 theme 1, socioeconomic status (RPL_THEME1). |  |
| `svi_household` | number | percentile (0-1) | SVI 2022 theme 2, household characteristics (RPL_THEME2). |  |
| `svi_minority_language` | number | percentile (0-1) | SVI 2022 theme 3, racial and ethnic minority status (RPL_THEME3). |  |
| `svi_housing_transport` | number | percentile (0-1) | SVI 2022 theme 4, housing type and transportation (RPL_THEME4). |  |
| `acs_households` | integer | households | Households, ACS 2022 5-year (B11001_001E). |  |
| `acs_population` | integer | people | Population, ACS 2022 5-year (B01001_001E). |  |
| `acs_pct_65plus` | number | percent | Percent of the population aged 65 or over, ACS 2022 5-year (B01001). |  |
| `acs_pct_broadband` | number | percent | Percent of households with a broadband subscription, ACS 2022 5-year (B28002_004E / B28002_001E). |  |
| `bdc_release` | date |  | FCC Broadband Data Collection release matched to the storm: the latest on or before day 0, or the earliest for storms before 2022. |  |
| `bdc_role` | string |  | main (storms from 2022 on) or sensitivity: network data from after the storm. |  |
| `bdc_mobile_half` | integer | providers | Mobile providers covering at least half the county's area (chapter 13's main measure). | Reported coverage, not which networks were out; providers are never named. |
| `bdc_mobile_any` | integer | providers | Mobile providers with any coverage in the county. |  |
| `bdc_fixed_any_excl_near_universal` | integer | providers | Fixed providers with any residential service, near-universal providers excluded. |  |
| `bdc_fixed_any` | integer | providers | Fixed providers with any residential service. |  |
| `bdc_fixed_half` | integer | providers | Fixed providers serving at least half of residential locations. |  |
| `bdc_fixed_half_excl_near_universal` | integer | providers | As bdc_fixed_half, near-universal providers excluded. |  |
| `bdc_mobile_half_group` | string |  | Chapter 13's group on bdc_mobile_half: 2 or fewer, 3, or 4 or more (cut points fixed from counts only; results.json v2_5_groups). | For storms before 2022 (bdc_role 'sensitivity') the release postdates the storm; chapter 13's main analysis uses storms from 2022 on. |
| `first_report_date` | date |  | The county's first report in the storm's panel. |  |
| `last_report_date` | date |  | The county's last report in the storm's panel. |  |
| `n_reports_county` | integer | reports | Reports in the storm's panel that list the county. |  |
| `censoring` | string |  | none, left_reports_while_out (left the reports before the storm's last report while still out) or out_at_last_report. | Censored counties are not recovered. |

## `data/analysis/panel_analysis_ready.parquet`

The same table as panel_analysis_ready.csv, with its types (UTC datetimes, nullable integers) and full float precision. A missing float is NaN, which frictionless reads as the text nan, so nan is a missing value here (4.0.0). SHA-256 722d9b6700e690dd4c17b7d824d48431acab833e39fb8d62e835c1a212b66ac4; 742466 bytes.

Primary key: `storm_key`, `doc_id`, `fips`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `storm_key` | string |  | Storm key: NHC ID and DIRS activation date, joined by an underscore. | Names repeat across years (Isaias 2020 and 2026); always join on this key, not the name. |
| `nhc_id` | string |  | National Hurricane Center storm ID (basin, number, year). |  |
| `storm` | string |  | Storm name. | Not unique across years. |
| `dirs_activation_date` | date |  | Date the FCC activated DIRS for the storm. |  |
| `rule_period` | string |  | FCC rule period by activation date. P0: Voluntary DIRS, voluntary Framework (2016-01-01 to 2024-04-30); P1: MDRI in force, DIRS voluntary (2024-05-01 to 2025-02-19); P2: MDRI + mandatory DIRS (2025-02-20 to 2026-06-29); P3: Mandatory DIRS, with FCC 26-34 in effect from 2026-06-30 (its revised reporting list and public-safety networks paragraph, 47 CFR 4.18(a)(1)–(5) and (c), delayed indefinitely) (2026-06-30 to present). | Descriptive grouping only; periods differ in storms, hazards and filers. |
| `doc_id` | string |  | FCC EDOCS document number of the report. |  |
| `report_date` | date |  | Date of the report. |  |
| `as_of_utc` | datetime | UTC | The report's stated as-of time, in UTC. | Where the report prints none, set to 12:00 Eastern on the report date (as_of_imputed). |
| `as_of_imputed` | boolean |  | True when as_of_utc was set to 12:00 Eastern because the report prints no time. |  |
| `report_status` | string |  | Validation status of the report (step 4): ok, flagged (a check raised a note) or known_fcc_inconsistency (a stated total the FCC's own rows do not sum to, listed in code/manifest/known_fcc_inconsistencies.csv). | Excluded reports are not in the file. |
| `state` | string |  | State, as printed. | Ten study states only. |
| `county` | string |  | County as printed by the FCC; case and suffix vary by report format. | Use fips or county_name_census. |
| `county_name_census` | string |  | The county's 2020 Census name for its FIPS code (NAMELSAD form, e.g. "Baldwin County", "Orleans Parish"), from data/input/census/national_county2020.txt. | Added in 4.0.0. One name per FIPS across every report. |
| `fips` | string |  | Five-digit county FIPS code (with leading zero). | Mapped from the printed name with code/manifest/fips_exceptions.csv. |
| `sites_served` | integer | sites | Cell sites served in the county, as reported. | The denominator differs by storm and report; compare percentages with care. Cell sites as reported by providers to the FCC; a site out is not a count of people without service (the FCC's caveat). |
| `sites_out` | integer | sites | Cell sites out of service in the county, as reported. | Cell sites as reported by providers to the FCC; a site out is not a count of people without service (the FCC's caveat). |
| `pct_out` | number | percent | Percent of sites out, as printed (computed from the two counts where not printed). | Where pct_printed is false the value is computed, not printed. |
| `pct_printed` | boolean |  | True when the report printed the percent column. |  |
| `out_damage` | integer | sites | Sites out due to damage, as reported. | Blank where the report has no cause columns. Causes can overlap (see out_overattributed). |
| `out_transport` | integer | sites | Sites out due to transport (backhaul), as reported. | Blank where the report has no cause columns. |
| `out_power` | integer | sites | Sites out due to power, as reported. | Blank where the report has no cause columns. |
| `on_backup_power` | integer | sites | Sites operating on backup power, as reported. | Blank where the report has no such column. Not a measure of sites about to fail. |
| `out_unattributed` | integer | sites | Sites out with no cause given: sites_out minus the three causes, never below 0. | Blank where the report has no cause columns. Kept apart from out_overattributed; never net them. |
| `out_overattributed` | integer | sites | Causes in excess of sites out (sites counted under more than one cause). | Blank where the report has no cause columns. |
| `area_status` | string |  | Whether the county is in the FCC's notice area on the report date: inside, inside_spelling_variant, outside_notice_area or table_not_in_list. | From the FCC's notices (code/manifest/reporting_areas.csv). |
| `fema_declared` | boolean |  | True if OpenFEMA lists a declaration for the storm covering the county. | Context for reuse only; no result uses it. This product uses the Federal Emergency Management Agency's OpenFEMA API, but is not endorsed by FEMA. |
| `time_flag` | string |  | Blank, or pre_onset_likely_marco for Laura's Aug 25, 2020 report (the FCC's combined Marco and Laura report), which is kept but left out of every time-based result. |  |
| `eaglei_time` | datetime | UTC | Time of the EAGLE-I record matched to the report's as-of time. | Blank when no record lies within 30 minutes. |
| `eaglei_match` | string |  | EAGLE-I match at the as-of time: matched, no_record_within_30min, county_not_in_eaglei_window, no_as_of_time or no_eaglei_release (Isaias 2026; EAGLE-I ends in 2025). |  |
| `eaglei_gap_min` | number | minutes | Minutes between the matched record and the as-of time. |  |
| `eaglei_customers_out` | integer | customers | Electricity customers out at the as-of time. | ORNL/DOE EAGLE-I (CC BY 4.0); 'customers' are meters. Blank where no EAGLE-I record lies within 30 minutes of the time (never set to zero); see eaglei_match. |
| `eaglei_customers_out_6h` | integer | customers | Customers out 6 hours before the as-of time. | ORNL/DOE EAGLE-I (CC BY 4.0); 'customers' are meters. Blank where no EAGLE-I record lies within 30 minutes of the time (never set to zero); see eaglei_match. |
| `eaglei_customers_out_12h` | integer | customers | Customers out 12 hours before. | ORNL/DOE EAGLE-I (CC BY 4.0); 'customers' are meters. Blank where no EAGLE-I record lies within 30 minutes of the time (never set to zero); see eaglei_match. |
| `eaglei_customers_out_24h` | integer | customers | Customers out 24 hours before. | ORNL/DOE EAGLE-I (CC BY 4.0); 'customers' are meters. Blank where no EAGLE-I record lies within 30 minutes of the time (never set to zero); see eaglei_match. |
| `eaglei_customers_out_zero_filled` | integer | customers | As eaglei_customers_out, with no record counted as 0 where the county has an EAGLE-I record in the storm's window. | Sensitivity display only. |
| `eaglei_modeled_customers` | integer | customers | EAGLE-I modeled customers in the county (MCC.csv). | Below observed outages in some counties; see eaglei_mcc_flag. |
| `eaglei_pct_out` | number | percent | eaglei_customers_out as a percent of eaglei_modeled_customers. | Not used where eaglei_mcc_flag is not ok. |
| `eaglei_max_out_in_window` | integer | customers | Highest customers out in the storm's EAGLE-I window (21 days before activation to 21 days after deactivation). |  |
| `eaglei_release` | boolean |  | True if EAGLE-I covers the storm's year (through 2025). |  |
| `eaglei_mcc_flag` | string |  | ok, mcc_below_observed_outages (percent out not used) or no_mcc. |  |
| `eaglei_coverage_flag` | string |  | ok, low_coverage (state's minimum covered share below 0.75 that year; kept), coverage_unknown (no published coverage for the year) or no_eaglei_release. | Coverage is published by state and year only (2018-2022). |
| `eaglei_state_min_covered` | number | share (0-1) | State's minimum share of customers covered by EAGLE-I in the storm year. | Blank when not published. |
| `eaglei_state_max_covered` | number | share (0-1) | State's maximum share of customers covered in the storm year. | Blank when not published. |
| `min_dist_km` | number | km | Distance from the county's Census internal point to the storm's track (15-minute interpolation). | NHC HURDAT2; Isaias 2026 from the GIS best track. |
| `wind_kt_at_closest` | number | knots | Storm's maximum sustained wind at the track point closest to the county. |  |
| `in_34kt` | boolean |  | True if the county's internal point fell inside the 34-knot wind radii at some time. |  |
| `in_50kt` | boolean |  | True if inside the 50-knot wind radii at some time. |  |
| `in_64kt` | boolean |  | True if inside the 64-knot wind radii at some time. |  |
| `wind_zone` | string |  | Chapter 7's wind zone from the three radii: inside 64 kt, 50-64 kt, 34-50 kt or outside 34 kt. |  |
| `first_34kt_utc` | datetime | UTC | First time the county was inside the 34-knot wind radii. | Blank if never inside. |
| `nearest_landfall_utc` | datetime | UTC | The storm's HURDAT2 landfall nearest the county. | Blank for Isaias 2026 (no landfall marker in the GIS best track). |
| `nearest_landfall_km` | number | km | Distance from the county to that landfall. |  |
| `track_source` | string |  | HURDAT2 or GIS best track (Isaias 2026). |  |
| `landfall_utc` | datetime | UTC | Day 0: the first time the storm's 34-knot wind radii reach a study-state county. | Same for every county of a storm; see storms.csv. |
| `landfall_source` | string |  | Which rule set day 0. |  |
| `days_since_landfall` | number | days | Deprecated alias of days_since_day0 (same values), kept until 4.0.0. | Use days_since_day0: day 0 is not always a landfall (see landfall_source). |
| `days_since_day0` | number | days | Days from day 0 to the report's as-of time (since 3.1.0). |  |
| `svi_overall` | number | percentile (0-1) | CDC/ATSDR SVI 2022 overall national percentile rank (RPL_THEMES). | Chapter 8's quartiles are of the at-risk storm-counties, not of this column's national cut points. |
| `svi_socioeconomic` | number | percentile (0-1) | SVI 2022 theme 1, socioeconomic status (RPL_THEME1). |  |
| `svi_household` | number | percentile (0-1) | SVI 2022 theme 2, household characteristics (RPL_THEME2). |  |
| `svi_minority_language` | number | percentile (0-1) | SVI 2022 theme 3, racial and ethnic minority status (RPL_THEME3). |  |
| `svi_housing_transport` | number | percentile (0-1) | SVI 2022 theme 4, housing type and transportation (RPL_THEME4). |  |
| `acs_households` | integer | households | Households, ACS 2022 5-year (B11001_001E). |  |
| `acs_population` | integer | people | Population, ACS 2022 5-year (B01001_001E). |  |
| `acs_pct_65plus` | number | percent | Percent of the population aged 65 or over, ACS 2022 5-year (B01001). |  |
| `acs_pct_broadband` | number | percent | Percent of households with a broadband subscription, ACS 2022 5-year (B28002_004E / B28002_001E). |  |
| `bdc_release` | date |  | FCC Broadband Data Collection release matched to the storm: the latest on or before day 0, or the earliest for storms before 2022. |  |
| `bdc_role` | string |  | main (storms from 2022 on) or sensitivity: network data from after the storm. |  |
| `bdc_mobile_half` | integer | providers | Mobile providers covering at least half the county's area (chapter 13's main measure). | Reported coverage, not which networks were out; providers are never named. |
| `bdc_mobile_any` | integer | providers | Mobile providers with any coverage in the county. |  |
| `bdc_fixed_any_excl_near_universal` | integer | providers | Fixed providers with any residential service, near-universal providers excluded. |  |
| `bdc_fixed_any` | integer | providers | Fixed providers with any residential service. |  |
| `bdc_fixed_half` | integer | providers | Fixed providers serving at least half of residential locations. |  |
| `bdc_fixed_half_excl_near_universal` | integer | providers | As bdc_fixed_half, near-universal providers excluded. |  |
| `bdc_mobile_half_group` | string |  | Chapter 13's group on bdc_mobile_half: 2 or fewer, 3, or 4 or more (cut points fixed from counts only; results.json v2_5_groups). | For storms before 2022 (bdc_role 'sensitivity') the release postdates the storm; chapter 13's main analysis uses storms from 2022 on. |
| `first_report_date` | date |  | The county's first report in the storm's panel. |  |
| `last_report_date` | date |  | The county's last report in the storm's panel. |  |
| `n_reports_county` | integer | reports | Reports in the storm's panel that list the county. |  |
| `censoring` | string |  | none, left_reports_while_out (left the reports before the storm's last report while still out) or out_at_last_report. | Censored counties are not recovered. |

## `data/input/bdc/bdc_county_provider_counts.csv`

Derived from FCC Broadband Data Collection public data; no provider is named or identified.

Primary key: `release`, `fips`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `release` | date |  | FCC Broadband Data Collection release (as-of date). |  |
| `fips` | string |  | Five-digit county FIPS code. | Study-state counties only. |
| `mobile_half` | integer | providers | Mobile broadband providers reporting coverage of at least half of the county. | Reported coverage, not which networks were out; providers are never named. |
| `mobile_any` | integer | providers | Mobile broadband providers reporting any coverage in the county. | Reported coverage, not which networks were out. |
| `fixed_any_excl_near_universal` | integer | providers | Fixed providers with any residential service, near-universal providers excluded. | Near-universal: service in at least 95% of study-state counties. |
| `fixed_any` | integer | providers | Fixed providers with any residential service. | Includes near-universal (likely satellite or national fixed-wireless) providers. |
| `fixed_half` | integer | providers | Fixed providers serving at least half of residential locations. |  |
| `fixed_half_excl_near_universal` | integer | providers | As fixed_half, near-universal providers excluded. |  |

## `data/analysis/context/dirs_cable_wireline.csv`

One row per report and area, from the reports' Cable Systems and Wireline section, with the previous-day check. Kept for continuity: since 5.0.0 code/src/17_cable_wireline.py builds it from the main table, data/modules/wireline_psap/cable_wireline.csv (the module's checked extraction, which also has at_least), with the same rows and figures; until 4.0.1 step 17 read the reports itself and missed three reports' figures and 16 previous-day figures (corrected in 5.0.0; ERRATA.md). results.json chapter_3 cable_wireline_subs_out_at_peak reads it where a peak report prints the figure by state only. Exploratory (addendum 4.x-1, v3.2.0): a descriptive context table; no published result reads it, and no association with cell outages has been computed.

Primary key: `storm_key`, `doc_id`, `area`, `form`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `storm_key` | string |  | NHC ID and DIRS activation date (the manifest row's storm). |  |
| `nhc_id` | string |  | National Hurricane Center storm ID. |  |
| `storm` | string |  | Storm name. |  |
| `doc_id` | string |  | FCC EDOCS document ID of the report. |  |
| `report_date` | date |  | Report date. |  |
| `area` | string |  | What the figure covers: 'disaster area' (the whole reporting area, or a sentence naming several states), a state's postal code (a state row, or a sentence naming one state), or 'none printed'. | The FCC's area changes during a storm; compare figures only within one area. |
| `subscribers_out` | integer | subscribers | Cable and wireline subscribers out of service, as printed. | Blank where the report prints 'None' or no figure. Subscribers, not people or premises; not allocated to counties. No total is added up from state rows. |
| `printed` | string |  | The figure as printed in the report. |  |
| `form` | string |  | How it is printed: sentence, code table (the module's state table), name list (state names on one line, figures on the next) or colon list ('State: N'; both the module's state list), or none (no figure; area 'none printed'). |  |
| `source` | string |  | pdf: since 5.0.0 every figure is the module's reading of the report PDF (until 4.0.1, txt or pdf: which file step 17 read). |  |
| `previous_day_printed` | integer | subscribers | The previous-day figure the report prints ('up/down from N yesterday'). | Only where printed. |
| `previous_report_value` | integer | subscribers | The previous report's figure for the same storm and area. |  |
| `previous_day_check` | string |  | match, mismatch or 'no previous figure for this area' (blank where no previous-day figure is printed). | A mismatch is flagged, never corrected. |
| `from_excluded_report` | boolean |  | The report is excluded from the cell-site panel (its cable figure is kept). |  |

## `data/analysis/context/fema_ia_county_storm.csv`

One row per storm and panel county, from OpenFEMA RI-IHP v2 and Housing Assistance Renters v2. This product uses the Federal Emergency Management Agency's OpenFEMA API, but is not endorsed by FEMA. Built by code/src/16_fema_ia.py. Exploratory (addendum 4.x-1, v3.2.0): a descriptive context table; no published result reads it, and no association with cell outages has been computed.

Primary key: `storm_key`, `fips`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `storm_key` | string |  | NHC ID and DIRS activation date. |  |
| `storm` | string |  | Storm name. |  |
| `fips` | string |  | County FIPS code. |  |
| `ia_declared` | boolean |  | Individual Assistance or IHP declared for the county under the storm's declarations (iaProgramDeclared or ihProgramDeclared). |  |
| `fema_disasters_ia` | string |  | The major-disaster numbers summed over ('; '-separated). |  |
| `ihp_valid_registrations` | integer | registrations | RI-IHP v2 totalValidRegistrations. | Blank where no IA was declared; 0 where declared with no record. Applicants' damaged-dwelling counties as OpenFEMA gives them; tribal-area and statewide rows are not in any county (context/fema_ia_set_aside.csv). |
| `ihp_referrals` | integer | registrations | RI-IHP v2 ihpReferrals. | As above. |
| `ihp_eligible` | integer | registrations | RI-IHP v2 ihpEligible. | As above. |
| `renters_valid_registrations` | integer | registrations | Housing Assistance Renters v2 validRegistrations. | As above. |
| `renters_inspected` | integer | registrations | Housing Assistance Renters v2 totalInspected. | As above. |
| `renters_approved` | integer | registrations | Housing Assistance Renters v2 approvedForFemaAssistance. | As above. |
| `ihp_amount_usd` | number | US dollars (nominal) | RI-IHP v2 ihpAmount. | As above. Not adjusted for inflation. |

## `data/analysis/context/fema_ia_set_aside.csv`

Counted here instead of the county table. Built by code/src/16_fema_ia.py. Exploratory (addendum 4.x-1, v3.2.0): a descriptive context table; no published result reads it, and no association with cell outages has been computed.

Primary key: `dataset`, `disasterNumber`, `state`, `county`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `dataset` | string |  | OpenFEMA dataset. |  |
| `disasterNumber` | integer |  | FEMA disaster number. |  |
| `state` | string |  | State as OpenFEMA gives it. |  |
| `county` | string |  | County or area name as OpenFEMA gives it. |  |
| `set_aside` | string |  | Why the rows are not in the county table: outside the disaster's states, statewide, or tribal area (spans counties; no single county is assigned). |  |
| `valid_registrations` | integer | registrations | Valid registrations in those rows. |  |

## `data/analysis/context/hazard_ncei_county_storm.csv`

One row per storm and panel county: surge, flood and wind flags and damage from NOAA NCEI Storm Events (details files c20261119; zones mapped with NWS bp16ap26.dbx). The NCEI files are not redistributed. Built by code/src/18_hazard_ncei.py. Exploratory (addendum 4.x-1, v3.2.0): a descriptive context table; no published result reads it, and no association with cell outages has been computed.

Primary key: `storm_key`, `fips`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `storm_key` | string |  | NHC ID and DIRS activation date. |  |
| `storm` | string |  | Storm name. |  |
| `fips` | string |  | County FIPS code. |  |
| `surge_flag` | boolean |  | Any NCEI Storm Surge/Tide event in the county in the storm's window. |  |
| `flood_flag` | boolean |  | Any Flood or Flash Flood event. |  |
| `wind_flag` | boolean |  | Any Hurricane (Typhoon), Tropical Storm or High Wind event. |  |
| `damage_property_usd` | integer | US dollars (nominal) | Property damage of the county (C) events. | County events only; zone events' damage is in the zone columns. |
| `damage_crops_usd` | integer | US dollars (nominal) | Crop damage of the county (C) events. | County events only. |
| `zone_damage_property_usd_unallocated` | integer | US dollars (nominal) | Property damage of the zone (Z) events that cover the county: each event's whole figure, not divided among the zone's counties. | NEVER sum across counties: the same dollars appear in every county of the zone (see zone_n_counties). |
| `zone_damage_crops_usd_unallocated` | integer | US dollars (nominal) | Crop damage of the zone events that cover the county, undivided. | NEVER sum across counties. |
| `zone_n_counties` | integer | counties | Counties covered by those zone events (from bp16ap26.dbx). | 1 means the zone figures belong to this county alone; more means they are shared. |
| `n_events` | integer | events | NCEI events used. |  |
| `ncei_episode_ids` | string |  | NCEI episode IDs used ('; '-separated). |  |

## `data/analysis/context/hazard_ncei_storm_summary.csv`

Window, events used and zone events not mapped. Built by code/src/18_hazard_ncei.py. Exploratory (addendum 4.x-1, v3.2.0): a descriptive context table; no published result reads it, and no association with cell outages has been computed.

Primary key: `storm_key`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `storm_key` | string |  | NHC ID and DIRS activation date. |  |
| `storm` | string |  | Storm name. |  |
| `window_start` | date |  | DIRS activation date minus 2 days. |  |
| `window_end` | date |  | Last report plus 2 days. |  |
| `events_used` | integer | events | NCEI events matched to the storm's panel counties. |  |
| `zone_events_unmapped` | integer | events | Zone events in the storm's states whose zone is not in bp16ap26.dbx. |  |
| `zone_events_name_differs` | integer | events | Zone events set aside because their NCEI zone name names none of the counties bp16ap26.dbx gives the zone (renumbered zones, place-named zones, misspellings). |  |

## `data/analysis/validation/validation_dirs.csv`

One row per report: its status, what confirmed its rows and every failure and flag. Written by code/src/04_validate_dirs.py.

Primary key: `doc_id`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | FCC EDOCS document ID of the report. |  |
| `storm` | string |  | Storm of the report, as in the manifest (Ida for the reports Ida and Nicholas share). | Added in 4.0.0. |
| `status` | string |  | ok, flagged, known_fcc_inconsistency, excluded or fail (fail stops the build). |  |
| `n_rows` | integer | rows | County rows parsed. |  |
| `second_reading` | string |  | What confirmed every row: pdf_plain_text (the PDF's plain text, independent of the parse, which used the .txt or the PDF's table cells), or, where the parse itself used plain PDF text, txt, pdfium (PDFium's text) or pdf_cells (both pdfplumber readings), joined by "and". | Added in 4.0.0. |
| `fcc_multiple_causes_note` | boolean |  | The report prints the FCC's note that a site can be out for more than one cause. |  |
| `computed_pct_out` | number | percent | Sites out over sites served, from the county rows. |  |
| `stated_pct_out` | number | percent | The report's printed headline share of sites out. | Blank where none is printed. |
| `pct_out_used` | number | percent | The share used: always computed from the rows. |  |
| `sites_unattributed` | integer | cell sites | Sum over rows of sites out with no cause given. | Blank where the report prints no causes. |
| `sites_overattributed` | integer | cell sites | Sum over rows of causes in excess of sites out. | Blank where the report prints no causes. |
| `failures` | string |  | Why the report fails, if it does; ';'-separated. |  |
| `flag_reasons` | string |  | Known FCC inconsistencies and flags; ';'-separated. |  |

## `data/analysis/validation/validation_summary.csv`

One row per report: county rows and how their causes compare with sites out. n/a where the report prints no causes. Column names without spaces since 4.0.0.

Primary key: `report`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `report` | string |  | Storm, date and DOC ID. |  |
| `rows` | integer | rows | County rows. |  |
| `rows_causes_exact` | integer | rows | Rows whose causes sum to sites out. | n/a: no causes printed. |
| `rows_causes_short_by_1` | integer | rows | Rows whose causes fall short of sites out by 1. |  |
| `rows_causes_short_by_more` | integer | rows | Rows whose causes fall short by more than 1. |  |
| `rows_causes_exceed_out` | integer | rows | Rows whose causes exceed sites out. |  |
| `sites_with_no_cause` | string |  | Sites out with no cause, "N of M" sites out. |  |

## `data/analysis/validation/excluded_reports.csv`

manifest/excluded_reports.csv with each report's status and failures (empty in 4.0.0: every report in scope passes).

Primary key: `doc_id`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | FCC EDOCS document ID. |  |
| `storm_name` | string |  | Storm. |  |
| `report_date` | date |  | Report date. |  |
| `reason` | string |  | Why it is excluded. |  |
| `decided_on` | date |  | When the exclusion was decided. |  |
| `status` | string |  | Its validation status. |  |
| `failures` | string |  | Its failures. |  |

## `data/analysis/validation/area_status_counts.csv`

Counts of each report's rows inside the storm's notice area, inside under a spelling variant, outside it, or in the table but not the report's list.

Primary key: `doc_id`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | FCC EDOCS document ID. |  |
| `inside` | integer | rows | Rows inside the notice area. |  |
| `inside_spelling_variant` | integer | rows | Rows inside under a checked spelling variant. |  |
| `outside_notice_area` | integer | rows | Rows outside the notice area (kept, flagged). |  |
| `table_not_in_list` | integer | rows | Rows in the table but not the report's county list. |  |
| `confirmed_by_second_reading` | boolean |  | Every row confirmed by the second reading. |  |

## `data/analysis/validation/external_validation_fcc_2017.csv`

One row per figure the source gives in its text; see docs/external_validation.md. Values are text, since some figures are ranges or words.

Primary key: `id`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `id` | string |  | Figure ID. |  |
| `storm` | string |  | Storm. |  |
| `where` | string |  | Page and paragraph in the source. |  |
| `fcc_text` | string |  | The source's figure, as printed. |  |
| `report_date` | date |  | Matching DIRS report date. |  |
| `doc_id` | string |  | Matching DIRS report. |  |
| `area` | string |  | State or area (';'-separated). |  |
| `county` | string |  | County, where the figure is for one. |  |
| `measure` | string |  | How the figure is tested. |  |
| `fcc_value` | string |  | The source's value (text: some are ranges or words). |  |
| `ours` | string |  | Our value. |  |
| `ours_detail` | string |  | Our counts behind the value. |  |
| `printed_in_report` | string |  | What the daily report prints. |  |
| `source` | string |  | Where our value comes from. |  |
| `status` | string |  | match, consistent, differs, or shown, not scored. |  |
| `explanation` | string |  | Why a figure differs, where it does. |  |

## `data/analysis/validation/external_validation_fcc_michael.csv`

One row per figure the source gives in its text; see docs/external_validation.md. Values are text, since some figures are ranges or words.

Primary key: `id`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `id` | string |  | Figure ID. |  |
| `where` | string |  | Page and paragraph in the source. |  |
| `fcc_text` | string |  | The source's figure, as printed. |  |
| `report_date` | date |  | Matching DIRS report date. |  |
| `doc_id` | string |  | Matching DIRS report. |  |
| `area` | string |  | State or area (';'-separated). |  |
| `county` | string |  | County, where the figure is for one. |  |
| `measure` | string |  | How the figure is tested. |  |
| `fcc_value` | string |  | The source's value (text: some are ranges or words). |  |
| `ours` | string |  | Our value. |  |
| `ours_detail` | string |  | Our counts behind the value. |  |
| `status` | string |  | match, consistent, differs, or shown, not scored. |  |
| `explanation` | string |  | Why a figure differs, where it does. |  |

## `data/analysis/validation/external_validation_olukola.csv`

One row per figure the source gives in its text; see docs/external_validation.md. Values are text, since some figures are ranges or words.

Primary key: `id`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `id` | string |  | Figure ID. |  |
| `storm` | string |  | Storm. |  |
| `figure` | string |  | What is compared. |  |
| `where` | string |  | Page and paragraph in the source. |  |
| `theirs` | string |  | Their value. |  |
| `ours` | string |  | Our value. |  |
| `status` | string |  | match, consistent, differs, or shown, not scored. |  |
| `explanation` | string |  | Why a figure differs, where it does. |  |

## `data/analysis/validation/external_validation_fcc_21_99.csv`

One row per figure the source gives in its text; see docs/external_validation.md. Values are text, since some figures are ranges or words.

Primary key: `id`. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `id` | string |  | Figure ID. |  |
| `where` | string |  | Page and paragraph in the source. |  |
| `fcc_text` | string |  | The source's figure, as printed. |  |
| `doc_id` | string |  | Matching DIRS report. |  |
| `report_date` | date |  | Matching DIRS report date. |  |
| `state` | string |  | State. |  |
| `measure` | string |  | How the figure is tested. |  |
| `fcc_value` | string |  | The source's value (text: some are ranges or words). |  |
| `ours` | string |  | Our value. |  |
| `ours_detail` | string |  | Our counts behind the value. |  |
| `status` | string |  | match, consistent, differs, or shown, not scored. |  |
| `explanation` | string |  | Why a figure differs, where it does. |  |

## `data/derived/cause_carryover_check.csv`

Counties listed in both storms of a pair (Laura then Delta, Sally then Zeta, Helene then Milton): the earlier storm's last report listing the county against the later storm's first. Written by code/src/21_cause_quality_check.py. Descriptive; no causal claim.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `pair` | string |  | See the resource description. |  |
| `state` | string |  | See the resource description. |  |
| `county` | string |  | See the resource description. |  |
| `fips` | integer |  | See the resource description. |  |
| `before_doc_id` | string |  | See the resource description. |  |
| `before_report_date` | string |  | See the resource description. |  |
| `before_sites_out` | integer |  | See the resource description. |  |
| `before_damage` | integer |  | See the resource description. |  |
| `before_transport` | integer |  | See the resource description. |  |
| `before_power` | integer |  | See the resource description. |  |
| `after_doc_id` | string |  | See the resource description. |  |
| `after_report_date` | string |  | See the resource description. |  |
| `after_sites_out` | integer |  | See the resource description. |  |
| `after_damage` | integer |  | See the resource description. |  |
| `after_transport` | integer |  | See the resource description. |  |
| `after_power` | integer |  | See the resource description. |  |

## `data/derived/cause_quality_flags.csv`

anomalous or ok, with the reason; code/src/21_cause_quality_check.py.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `storm` | string |  | See the resource description. |  |
| `state` | string |  | See the resource description. |  |
| `flag` | string |  | See the resource description. |  |
| `reason` | string |  | See the resource description. |  |

## `data/derived/cause_shares_sensitivity.csv`

Chapter 5's pooled shares (percent of site-reports), reproduced, then without the two flagged storms; code/src/21_cause_quality_check.py.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `panel` | string |  | See the resource description. |  |
| `power` | number |  | See the resource description. |  |
| `transport` | number |  | See the resource description. |  |
| `damage` | number |  | See the resource description. |  |
| `unattributed` | number |  | See the resource description. |  |
| `overattributed` | number |  | See the resource description. |  |
| `sites_out_report_sum` | integer |  | See the resource description. |  |
| `n_storms` | integer |  | See the resource description. |  |
| `n_reports` | integer |  | See the resource description. |  |

## `data/derived/delta_zeta_pdf_check.csv`

Every county row of DOC-367454A1 and DOC-367895A1 re-read with poppler's pdftotext and compared with the panel; code/src/21_cause_quality_check.py (needs pdftotext).

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | See the resource description. |  |
| `storm` | string |  | See the resource description. |  |
| `state_county` | string |  | See the resource description. |  |
| `in` | string |  | See the resource description. |  |
| `sites_served_pdf` | integer |  | See the resource description. |  |
| `sites_out_pdf` | integer |  | See the resource description. |  |
| `out_damage_pdf` | integer |  | See the resource description. |  |
| `out_transport_pdf` | integer |  | See the resource description. |  |
| `out_power_pdf` | integer |  | See the resource description. |  |
| `sites_served_panel` | integer |  | See the resource description. |  |
| `sites_out_panel` | integer |  | See the resource description. |  |
| `out_damage_panel` | integer |  | See the resource description. |  |
| `out_transport_panel` | integer |  | See the resource description. |  |
| `out_power_panel` | integer |  | See the resource description. |  |
| `match` | string |  | See the resource description. |  |
| `fields_differing` | string |  | See the resource description. |  |

## `data/derived/external_headline_check.csv`

One row per figure; match y, n or partial, each mismatch explained; code/src/24_external_headline_check.py.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `source` | string |  | See the resource description. |  |
| `claim` | string |  | See the resource description. |  |
| `our_value` | string |  | See the resource description. |  |
| `match` | string |  | See the resource description. |  |
| `note` | string |  | See the resource description. |  |

## `data/derived/sensitivity_helene_milton_overlap.csv`

The plan's display, run late (M12, 2026-11-28): chapters 3, 4, 7 and 8 with and without the counties listed in both storms' reports; code/src/20_overlap_sensitivity.py. Values are text (some are intervals or 'no median').

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `panel` | string |  | See the resource description. |  |
| `measure` | string |  | See the resource description. |  |
| `value` | string |  | See the resource description. |  |
| `sample` | string |  | See the resource description. |  |

## `data/raw/why_citations_2026-11-28.csv`

One row per claim: the source, the quote that supports it and its status. The quotations are the sources' own words and are not covered by this dataset's licence.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `claim_id` | string |  | See the resource description. |  |
| `page_section` | string |  | See the resource description. |  |
| `claim_text` | string |  | See the resource description. |  |
| `source_title` | string |  | See the resource description. |  |
| `url` | string |  | See the resource description. |  |
| `retrieved_utc` | string |  | See the resource description. |  |
| `supporting_quote` | string |  | See the resource description. |  |
| `status` | string |  | See the resource description. |  |
| `note` | string |  | See the resource description. |  |

## `docs/storm_inventory.csv`

Every DIRS activation listed by the FCC or in the stored files, with its status; code/src/23_storm_inventory.py.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `event` | string |  | See the resource description. |  |
| `year` | integer |  | See the resource description. |  |
| `hazard_type` | string |  | See the resource description. |  |
| `states_or_territories` | string |  | See the resource description. |  |
| `in_dataset` | string |  | See the resource description. |  |
| `report_count_known` | string |  | See the resource description. |  |
| `has_county_tables` | string |  | See the resource description. |  |
| `has_cause_columns` | string |  | See the resource description. |  |
| `in_region` | string |  | See the resource description. |  |
| `status` | string |  | See the resource description. |  |
| `reason` | string |  | See the resource description. |  |
| `example_doc_url` | string |  | See the resource description. |  |
| `checked_utc` | string |  | See the resource description. |  |

## `docs/dirs_activations.csv`

Written by code/src/19_activations.py from the stored pages; an input to step 23.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `event` | string |  | See the resource description. |  |
| `year` | integer |  | See the resource description. |  |
| `event_type` | string |  | See the resource description. |  |
| `nhc_id` | string |  | See the resource description. |  |
| `dirs_activation_date` | string |  | See the resource description. |  |
| `first_report` | string |  | See the resource description. |  |
| `last_report` | string |  | See the resource description. |  |
| `geography` | string |  | See the resource description. |  |
| `n_reports` | string |  | See the resource description. |  |
| `table_columns` | string |  | See the resource description. |  |
| `decision` | string |  | See the resource description. |  |
| `reason` | string |  | See the resource description. |  |
| `page_url` | string |  | See the resource description. |  |
| `on_fcc_listing` | string |  | See the resource description. |  |
| `source` | string |  | See the resource description. |  |

## `docs/sensitivity_single_report_counties.csv`

code/src/22_single_report_sensitivity.py. Values are text (some are intervals).

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `panel` | string |  | See the resource description. |  |
| `measure` | string |  | See the resource description. |  |
| `value` | string |  | See the resource description. |  |
| `sample` | string |  | See the resource description. |  |

## `docs/changes_4_0_0_results.csv`

One row per changed value, before and after.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `version` | string |  | See the resource description. |  |
| `path` | string |  | See the resource description. |  |
| `before` | string |  | See the resource description. |  |
| `after` | string |  | See the resource description. |  |

## `docs/manual_downloads_needed.csv`

Requests refused or not made under the access rules, by part.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | See the resource description. |  |
| `url` | string |  | See the resource description. |  |
| `purpose` | string |  | See the resource description. |  |
| `part` | string |  | See the resource description. |  |

## `data/modules/wireline_psap/cable_wireline.csv`

One row per report and geography as printed in the reports' 'Cable Systems and Wireline (Combined)' section, read from the PDFs by code/src/25_wireline_psap.py. Subscribers out as reported in aggregate; not attributable to any provider; no county figures exist and none is estimated. The main cable/wireline table: since 5.0.0 data/analysis/context/dirs_cable_wireline.csv is built from it by step 17 and kept for continuity.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | The FCC report's document ID (EDOCS), as in code/manifest/dirs_reports.csv. |  |
| `storm` | string |  | Storm name, as in the manifest. |  |
| `report_date` | string |  | The report's date (YYYY-MM-DD), as in the manifest. |  |
| `geography` | string |  | As printed: 'disaster area' (a figure for the whole reporting area, or for several named states together), a two-letter state code (a state table row, a state list item, or a sentence naming one state), or 'none printed' (the section prints no figure). |  |
| `states_named` | string |  | For a 'disaster area' figure whose sentence names several states, their codes joined with ';'; else empty. |  |
| `subscribers_out` | integer |  | Cable and wireline subscribers out of service, as printed (commas removed). Empty where the report prints 'None' or no figure. Subscribers out as reported in aggregate; not attributable to any provider; never allocated to counties. |  |
| `printed` | string |  | The figure exactly as printed (for example '7,184,909' or 'None'). |  |
| `at_least` | string |  | y if printed as 'at least N' (2017 reports), a lower bound; else n. |  |
| `form` | string |  | sentence, state table, state list or statement only (no figure). |  |
| `previous_day_printed` | integer |  | The previous day's figure the report prints for this geography ('down from N yesterday'); empty if none. Checked in checks.csv, never corrected. |  |
| `shared_report` | string |  | Empty unless the report is shared by two storms (Ida and Nicholas, from 2021-09-15): then which storm the figure is given to and why, by the cell-site rule (a state whose every county in the report is one storm's goes to that storm; otherwise it stays with the report's own storm, covering both, and is not split). |  |

## `data/modules/wireline_psap/psap_status.csv`

One row per report, geography and status as printed in the reports' '911 Services' section; code/src/25_wireline_psap.py. A PSAP the reports never name is not 'unaffected': PSAP status comes from 911 service providers' filings and the FCC's contacts with state 911 administrators and PSAPs.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | The FCC report's document ID (EDOCS), as in code/manifest/dirs_reports.csv. |  |
| `storm` | string |  | Storm name, as in the manifest. |  |
| `report_date` | string |  | The report's date (YYYY-MM-DD), as in the manifest. |  |
| `geography` | string |  | A two-letter state code where the report gives the state (a heading, 'in Louisiana', or a state after every PSAP named; PR and VI for Puerto Rico and the U.S. Virgin Islands), else 'disaster area'. |  |
| `status` | string |  | The printed status, mapped to: down; rerouted with location; rerouted without location; rerouted, location not stated; operational without location; operational without location or number; operational with location; and, for statements that none are affected, down, rerouted (any) or affected (any) with psaps 0. Location means automatic location information (ALI). |  |
| `psaps` | integer |  | PSAPs (911 call centres) in this status: the printed count where one is printed for this row, else the number of PSAPs named; 0 for a statement that there are none. |  |
| `count_basis` | string |  | printed (a count printed for this row), named (counted from the names listed) or none statement. |  |
| `psaps_named` | string |  | The PSAPs named for this row, as printed, joined with '; ' (public agencies; no provider is named). |  |
| `previous_day_printed` | integer |  | The previous day's count printed for this row; empty if none. |  |
| `note` | string |  | partially re-routed, a secondary PSAP, evacuated, or a reroute in place before the storm, as printed. |  |

## `data/modules/wireline_psap/dirs_footprint_changes.csv`

Per storm (keyed as the panel keys it, so the shared Ida and Nicholas reports give each storm its own counties), each county that a report adds to or drops from the previous report's county table, with both reports' dates and documents; code/src/29_footprint_eaglei.py. A dropped county is censored, not recovered.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `storm_key` | string |  | NHC ID and DIRS activation date. |  |
| `storm` | string |  | Storm name. |  |
| `previous_doc_id` | string |  | The earlier report's FCC document ID. |  |
| `previous_report_date` | string |  | Its date. |  |
| `doc_id` | string |  | The later report's FCC document ID: the source of the change. |  |
| `report_date` | string |  | Its date. |  |
| `change` | string |  | added (in this report, not the previous one) or dropped (the reverse). |  |
| `state` | string |  | State. |  |
| `county` | string |  | County as printed. |  |
| `fips` | integer |  | 5-digit county FIPS code. |  |

## `data/modules/wireline_psap/eaglei_matched_to_dirs_area.csv`

One row per report and storm: EAGLE-I customers (meters) out summed over exactly that report's counties of the storm at its as-of time, zero-filled first (EAGLE-I omits zero rows; a county with EAGLE-I records but none within 30 minutes counts 0), with the counties that have no EAGLE-I coverage counted and listed, never filled; code/src/29_footprint_eaglei.py. No EAGLE-I release covers 2026, so Isaias has no sum.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `storm_key` | string |  | NHC ID and DIRS activation date. |  |
| `storm` | string |  | Storm name. |  |
| `doc_id` | string |  | FCC document ID. |  |
| `report_date` | string |  | Report date. |  |
| `as_of_utc` | string |  | The report's as-of time (UTC), as matched by step 6. |  |
| `counties` | integer |  | Counties in the report's cell-site table for this storm. |  |
| `counties_matched` | integer |  | Counties with an EAGLE-I record within 30 minutes of the as-of time. |  |
| `counties_zero_filled` | integer |  | Counties with EAGLE-I records but none within 30 minutes, counted as 0. |  |
| `counties_no_coverage` | integer |  | Counties EAGLE-I does not cover (or no release), left out of the sum. |  |
| `counties_low_coverage` | integer |  | Counties whose state's EAGLE-I coverage is low or unknown (step 6's flag). |  |
| `customers_out` | integer |  | EAGLE-I customers out, summed over the matched and zero-filled counties; empty with no release. |  |
| `eaglei_release` | string |  | True if an EAGLE-I release covers the report's year. |  |
| `no_coverage_fips` | string |  | The FIPS codes of the counties left out, joined with '; '. |  |
| `area_includes_out_of_scope` | string |  | The report's area includes places outside the ten study states. |  |
| `report_shared_by_storms` | string |  | The report is one of the FCC's combined reports for two storms. |  |

## `data/modules/wireline_psap/psap_printed_totals.csv`

Every printed PSAP total the rows can be checked against (checks.csv); code/src/25_wireline_psap.py.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | The FCC report's document ID (EDOCS), as in code/manifest/dirs_reports.csv. |  |
| `storm` | string |  | Storm name, as in the manifest. |  |
| `report_date` | string |  | The report's date (YYYY-MM-DD), as in the manifest. |  |
| `geography` | string |  | As in psap_status.csv; 'disaster area' for a total over every state the report covers. |  |
| `scope` | string |  | What the total counts: affected (any) for 'a total of N PSAPs affected', rerouted (any) for 'N PSAPs in <state> have their 911 calls rerouted', or one status, for a count printed for several states at once. |  |
| `printed_total` | integer |  | The total as printed (number words converted). |  |
| `previous_day_printed` | integer |  | The previous day's total as printed ('same as yesterday' gives the same number; 'up from none yesterday' gives 0); empty if none. |  |

## `data/modules/wireline_psap/unparsed.csv`

Sentences of the 911 section that the extraction rules do not read (a status no category fits, or a sentence that changes an earlier one); left out of psap_status.csv, never guessed.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | The FCC report's document ID (EDOCS), as in code/manifest/dirs_reports.csv. |  |
| `storm` | string |  | Storm name, as in the manifest. |  |
| `report_date` | string |  | The report's date (YYYY-MM-DD), as in the manifest. |  |
| `section` | integer |  | 911 (the section the sentence is in). |  |
| `sentence` | string |  | The sentence as printed. |  |

## `data/modules/wireline_psap/second_extraction_comparison.csv`

Step 25's rows against step 26's (code/src/26_wireline_psap_second.py: written separately from the same spec, docs/wireline_psap_spec.md, reading the PDFs with a different library); code/src/27_wireline_psap_check.py.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `table` | string |  | Which module table. |  |
| `doc_id` | string |  | The FCC report's document ID (EDOCS), as in code/manifest/dirs_reports.csv. |  |
| `key` | string |  | The row's key within the report (geography and status, form or scope). |  |
| `field` | string |  | The field compared, or (row) for a row in one extraction only. |  |
| `first` | string |  | Step 25's value. |  |
| `second` | string |  | Step 26's value. |  |
| `result` | string |  | match, differs, first only or second only. |  |

## `data/modules/wireline_psap/checks.csv`

Each cable previous-day figure against the previous report; each printed PSAP total against its rows; each printed PSAP count against the names listed; each total's previous-day figure against the previous report; code/src/27_wireline_psap_check.py.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `check` | string |  | Which check. |  |
| `doc_id` | string |  | The FCC report's document ID (EDOCS), as in code/manifest/dirs_reports.csv. |  |
| `storm` | string |  | Storm name, as in the manifest. |  |
| `report_date` | string |  | The report's date (YYYY-MM-DD), as in the manifest. |  |
| `key` | string |  | The geography (and status or scope) checked. |  |
| `printed` | integer |  | The figure as printed. |  |
| `found` | integer |  | What the module's rows give. |  |
| `result` | string |  | match, differs, or no earlier figure to check against. |  |

## `data/modules/wireline_psap/fcc_inconsistencies.csv`

Every row of checks.csv that differs: an FCC inconsistency, logged and never corrected, or a sentence the rules do not read; code/src/27_wireline_psap_check.py.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `check` | string |  | As in checks.csv. |  |
| `doc_id` | string |  | The FCC report's document ID (EDOCS), as in code/manifest/dirs_reports.csv. |  |
| `storm` | string |  | Storm name, as in the manifest. |  |
| `report_date` | string |  | The report's date (YYYY-MM-DD), as in the manifest. |  |
| `key` | string |  | As in checks.csv. |  |
| `printed` | integer |  | As in checks.csv. |  |
| `found` | integer |  | As in checks.csv. |  |
| `result` | string |  | differs. |  |
| `reading` | string |  | What reading the report found. |  |

## `data/modules/wireline_psap/external_check.csv`

Each FCC narrative figure on cable/wireline subscribers or PSAPs that the project already holds (the 2017 season report, DOC-353805A1), against the module; code/src/27_wireline_psap_check.py.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `id` | string |  | Figure ID. |  |
| `source` | string |  | The FCC document and page. |  |
| `fcc_text` | string |  | The FCC's words. |  |
| `fcc_value` | string |  | The FCC's figure. |  |
| `module` | string |  | What the module gives, and from which report. |  |
| `match` | string |  | y, n or partial. |  |
| `explanation` | string |  | Why they differ, where they do. |  |

## `data/modules/wireline_psap/second_extraction/cable_wireline.csv`

The module's second extraction (code/src/26_wireline_psap_second.py), coded separately from the same spec (docs/wireline_psap_spec.md, which defines every column) and reading the PDFs with a different library; compared with the first in second_extraction_comparison.csv. The first extraction's tables are the module's published values.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | See the resource description. |  |
| `storm` | string |  | See the resource description. |  |
| `report_date` | string |  | See the resource description. |  |
| `geography` | string |  | See the resource description. |  |
| `states_named` | string |  | See the resource description. |  |
| `subscribers_out` | integer |  | See the resource description. |  |
| `printed` | string |  | See the resource description. |  |
| `at_least` | string |  | See the resource description. |  |
| `form` | string |  | See the resource description. |  |
| `previous_day_printed` | integer |  | See the resource description. |  |

## `data/modules/wireline_psap/second_extraction/psap_status.csv`

The module's second extraction (code/src/26_wireline_psap_second.py), coded separately from the same spec (docs/wireline_psap_spec.md, which defines every column) and reading the PDFs with a different library; compared with the first in second_extraction_comparison.csv. The first extraction's tables are the module's published values.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | See the resource description. |  |
| `storm` | string |  | See the resource description. |  |
| `report_date` | string |  | See the resource description. |  |
| `geography` | string |  | See the resource description. |  |
| `status` | string |  | See the resource description. |  |
| `psaps` | integer |  | See the resource description. |  |
| `count_basis` | string |  | See the resource description. |  |
| `psaps_named` | string |  | See the resource description. |  |

## `data/modules/wireline_psap/second_extraction/psap_printed_totals.csv`

The module's second extraction (code/src/26_wireline_psap_second.py), coded separately from the same spec (docs/wireline_psap_spec.md, which defines every column) and reading the PDFs with a different library; compared with the first in second_extraction_comparison.csv. The first extraction's tables are the module's published values.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | See the resource description. |  |
| `storm` | string |  | See the resource description. |  |
| `report_date` | string |  | See the resource description. |  |
| `geography` | string |  | See the resource description. |  |
| `scope` | string |  | See the resource description. |  |
| `printed_total` | integer |  | See the resource description. |  |
| `previous_day_printed` | integer |  | See the resource description. |  |

## `data/modules/wireline_psap/second_extraction/unparsed.csv`

The module's second extraction (code/src/26_wireline_psap_second.py), coded separately from the same spec (docs/wireline_psap_spec.md, which defines every column) and reading the PDFs with a different library; compared with the first in second_extraction_comparison.csv. The first extraction's tables are the module's published values.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | See the resource description. |  |
| `section` | string |  | See the resource description. |  |
| `sentence` | string |  | See the resource description. |  |

## `docs/wireline_psap_inventory.csv`

One row per in-scope report: whether its cable/wireline section prints a figure and at what geography (never by county), whether its 911 section prints PSAP status and in what form, the totals it prints, and the layout notes the parser needs; code/src/25_wireline_psap.py.

Primary key: none. Missing value code: empty cell.

| Variable | Type | Unit | Description | Limitations |
|---|---|---|---|---|
| `doc_id` | string |  | The FCC report's document ID (EDOCS), as in code/manifest/dirs_reports.csv. |  |
| `storm` | string |  | Storm name, as in the manifest. |  |
| `nhc_id` | string |  | The storm's NHC ID. |  |
| `report_date` | string |  | The report's date (YYYY-MM-DD), as in the manifest. |  |
| `cable_printed` | string |  | y if a cable/wireline figure is printed. |  |
| `cable_geography` | string |  | total, state, total and state, or none. |  |
| `cable_form` | string |  | The printed forms. |  |
| `cable_total_printed` | string |  | Each sentence figure as printed, with its geography. |  |
| `psap_printed` | string |  | y if the report prints PSAP status. |  |
| `psap_form` | string |  | counts by status, names by status, printed total, or none-affected statements only. |  |
| `psap_geography` | string |  | The geographies the PSAP status is printed for. |  |
| `psap_totals_printed` | string |  | The printed totals, with geography and scope. |  |
| `layout_notes` | string |  | What the parser needs to know about this report's layout. |  |
| `as_of_time` | string |  | The time of the report's 'as of' line, as printed ('not printed' if there is none). |  |
| `as_of_zone` | string |  | The time zone printed with it (EDT, EST), or 'not printed'. |  |
| `cause_columns` | string |  | Where sites out by cause are printed: county rows (cause columns in the county tables), state total only, or none. |  |
| `backup_column` | string |  | The states whose county table has a 'Cell Sites Up but On Back-up Power' column, or none. |  |
| `cable_wording` | string |  | How the cable/wireline section defines its figure: R1 'users who get service from cable system or wireline providers', R2 'may include the loss of telephone, television, and/or Internet services', R3 'This includes the loss of ...', or none. |  |
| `broadcast_printed` | string |  | The Broadcast section's station counts as printed (its sentences, spaces normalised, without the lists of station call signs). |  |

## Corrections to the cable and wireline figures (5.0.0)

`data/analysis/context/dirs_cable_wireline.csv` and `results.json` chapter_3 as released in 4.0.1, against the report PDFs. Each row: the report (doc_id) and the line it prints, the value before and after, and why step 17's own extraction (used until 4.0.1) missed it. The same rows are in `ERRATA.md` and the CHANGELOG.

| Report and PDF line | Before | After | Why |
|---|---|---|---|
| context/dirs_cable_wireline.csv, Ida DOC-375778A1 (2021-09-15): "Louisiana Texas / 102,376 12,461" | none printed | LA 102,376 (Ida); TX 12,461 (Nicholas) | Step 17's state-list pattern needed "by state in the disaster area;"; this report adds "in Louisiana and Texas" before the semicolon. |
| context/dirs_cable_wireline.csv, Ida DOC-375808A1 (2021-09-16): "Louisiana Texas / 104,417 23,416" | none printed | LA 104,417 (Ida); TX 23,416 (Nicholas) | Step 17's state-list pattern needed "by state in the disaster area;"; this report adds "in Louisiana and Texas" before the semicolon. |
| context/dirs_cable_wireline.csv, Zeta DOC-367882A1 (2020-10-30): state table "AL 110,054 FL 1,434 GA 86,256 LA 181,885 MS 52,841 NC 126,416 SC 45,248" | AL 110,054 only | FL 1,434; GA 86,256; LA 181,885; MS 52,841; NC 126,416; SC 45,248 added | The report's text file has no cable section, and step 17's PDF reading put the FL to SC rows after the page number "10", away from the table header. |
| context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346381A1 (2017-08-28): "There are at least 189,487 subscribers (up from at least 148,565 yesterday) out of service in the affected area." | blank | 148,565 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346419A1 (2017-08-29): "There are at least 283,593 subscribers (up from at least 189,487 yesterday) out of service in the affected area." | blank | 189,487 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346445A1 (2017-08-30): "There are at least 267,426 subscribers (down from at least 283,593 yesterday) out of service in the affected area." | blank | 283,593 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346455A1 (2017-08-31): "There are at least 270,139 subscribers (slightly up from at least 267,426 yesterday) out of service in the affected area." | blank | 267,426 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346475A1 (2017-09-01): "There are at least 238,259 subscribers (down from at least 270,139 yesterday) out of service in the affected area." | blank | 270,139 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346477A1 (2017-09-02): "There are at least 197,142 subscribers (down from at least 238,259 yesterday) out of service in the affected area." | blank | 238,259 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346478A1 (2017-09-03): "There are at least 164,544 subscribers (down from at least 179,981 yesterday) out of service in the affected area." | blank | 179,981 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346482A1 (2017-09-04): "There are at least 158,086 subscribers (down from at least 164,544 yesterday) out of service in the affected area." | blank | 164,544 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Harvey DOC-346499A1 (2017-09-05): "There are at least 153,850 subscribers (down from at least 158,086 yesterday) out of service in the affected area." | blank | 158,086 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Irma DOC-346759A1 (2017-09-16): "There are at least 1,308,186 (down from at least 1,691,484 yesterday) subscribers out of service in the affected areas in Florida." | blank | 1,691,484 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Irma DOC-346761A1 (2017-09-17): "There are at least 1,115,752 (down from at least 1,308,186 yesterday) subscribers out of service in the affected areas in Florida." | blank | 1,308,186 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Irma DOC-346768A1 (2017-09-18): "There are at least 893,409 (down from at least 1,115,752 yesterday) subscribers out of service in the affected areas in Florida." | blank | 1,115,752 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Ian DOC-387727A1 (2022-09-29): "This is up from 26,716 subscribers out of service yesterday." | blank | 26,716 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Ian DOC-387791A1 (2022-09-30): "This is down from 525,966 subscribers out of service yesterday." | blank | 525,966 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Helene DOC-406099A1 (2024-10-02): "Cable and wireline companies reported 654,220 (down from 750,761) subscribers out of service in the disaster area." | blank | 750,761 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv previous_day_printed, Helene DOC-406144A1 (2024-10-03): "Cable and wireline companies reported 598,411 (down from 654,220) subscribers out of service in the disaster area." | blank | 654,220 | Step 17's pattern did not allow "at least", a figure without "yesterday", or "subscribers out of service yesterday". |
| context/dirs_cable_wireline.csv source column (118 rows) | txt | pdf | Every figure now comes from the module, which reads the PDFs only. |
| results.json chapter_3 > storms > Florence > cable_wireline_subs_out_at_peak (peak report 2018-09-15; cable_peak_basis "sum of printed states") | blank | 74,622 | The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13). |
| results.json chapter_3 > storms > Michael > cable_wireline_subs_out_at_peak (peak report 2018-10-11; cable_peak_basis "sum of printed states") | blank | 264,169 | The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13). |
| results.json chapter_3 > storms > Barry > cable_wireline_subs_out_at_peak (peak report 2019-07-14; cable_peak_basis "sum of printed states") | blank | 44,249 | The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13). |
| results.json chapter_3 > storms > Dorian > cable_wireline_subs_out_at_peak (peak report 2019-09-06; cable_peak_basis "sum of printed states") | blank | 147,772 | The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13). |
| results.json chapter_3 > storms > Ida > cable_wireline_subs_out_at_peak (peak report 2021-08-30; cable_peak_basis "sum of printed states") | blank | 354,699 | The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13). |
| results.json chapter_3 > storms > Nicholas > cable_wireline_subs_out_at_peak (peak report 2021-09-15, shared with Ida; cable_peak_basis "Texas only; Louisiana figure covers both storms and stays with Ida") | blank | 12,461 | The peak report prints the figure by state only; the value is now the sum of the printed state figures (Tim's decision, 2026-12-13). |
| context/dirs_cable_wireline.csv previous_day_check, Harvey DOC-346478A1 (2017-09-03): printed previous day 179,981; previous report 197,142 | blank | mismatch (179,981 printed; 197,142 in the previous report) | An FCC inconsistency, flagged and kept as printed; the check could not run while the previous-day figure was blank. |
| context/dirs_cable_wireline.csv previous_day_check, Helene DOC-406099A1 (2024-10-02): printed previous day 750,761; previous report 796,999 | blank | mismatch (750,761 printed; 796,999 in the previous report) | An FCC inconsistency, flagged and kept as printed; the check could not run while the previous-day figure was blank. |

## Cleaning levels (`clean_rows`)

`clean_rows(panel, level)` in `code/src/load.py` (since 3.1.0) drops rows of the analysis-ready panel at one of two levels; it never changes a value. The main analysis uses every row except as noted; the flags behind each report's status are in `data/analysis/validation/validation_dirs.csv`.

| Level | Drops | Why |
|---|---|---|
| `standard` | rows with a time_flag: pre_onset_likely_marco, Laura's Aug 25, 2020 report (the FCC's combined Marco and Laura report, before Laura's day 0) | The rows behind every time-based result (steps 10 and 12 filter them the same way, with timed()): a report from before the storm's day 0 cannot be placed on its clock. Flagged reports are kept, as in the main analysis, because most flags are benign (see validation/validation_dirs.csv). Chapters 5 to 7 (causes, power, exposure) use every row. |
| `strict` | everything standard drops, and every report whose report_status is flagged (keeping ok and known_fcc_inconsistency) | The sensitivity display 'without flagged reports': only reports that reconcile with their printed totals, or whose one inconsistency is a checked FCC misprint (manifest/known_fcc_inconsistencies.csv). It drops benign flags too (spelling variants, a footnote, causes over sites out), so it is cautious rather than a list of errors; serious flags alone are in validation/validation_dirs.csv. |

## Report counts

From the manifest to the reports in `dirs_county_day.csv` (4.0.0):

| Step | Reports | Which |
|---|---|---|
| In the manifest (`code/manifest/dirs_reports.csv`) | 181 | every FCC report listed from the FCC's storm pages (Nicholas's rows are in two of Ida's reports) |
| Out of scope | 3 | Fiona 2022-09-24 (DOC-387555A1); Fiona 2022-09-26 (DOC-387584A1); Dorian 2019-08-29 (DOC-359363A1): outside the study area (Puerto Rico; Dorian's also the U.S. Virgin Islands); not parsed |
| Validated (step 4) | 178 | parsed and checked |
| Excluded | 0 | none |
| Outside the study states | 4 | Irma 2017-09-07 (DOC-346607A1); Irma 2017-09-08 (DOC-346626A1); Irma 2017-09-09 (DOC-346632A1); Irma 2017-09-10 (DOC-346634A1): county rows only outside the ten study states |
| Used (in `dirs_county_day.csv`) | 174 |  |

In `storms.csv`, `n_reports` sums to 176, not 174: DOC-375778A1 and DOC-375808A1 are shared by Ida and Nicholas and counted for both.

Counts used across this repository and the page: 178 reports in scope (validated); 174 of them have county rows in the study states (the panel); 177 print a headline percent of sites out (Nate's DOC-347137A1 prints none), the base of the headline checks; and the per-storm counts sum to 176 (the shared reports above).

## County-level cause columns, by storm

Which reports print sites out by cause (damage, transport, power) on each county row, as parsed into `dirs_county_day.csv`. Reports without them print state totals only, or no causes at all. (Olukola et al. 2026 describe causes as state-level; in these reports, from 2019 on, they are printed per county.)

| Storm | DIRS activation | Reports | Reports with county causes | County rows | Rows with causes | Reports with backup power |
|---|---|---|---|---|---|---|
| Harvey | 2017-08-25 | 11 | 0 | 497 | 0 | 0 |
| Irma | 2017-09-06 | 8 | 0 | 603 | 0 | 0 |
| Nate | 2017-10-08 | 1 | 0 | 8 | 0 | 0 |
| Florence | 2018-09-12 | 11 | 0 | 849 | 0 | 0 |
| Michael | 2018-10-09 | 16 | 0 | 1,039 | 0 | 0 |
| Barry | 2019-07-12 | 2 | 2 | 146 | 146 | 0 |
| Dorian | 2019-08-27 | 5 | 5 | 363 | 363 | 0 |
| Laura | 2020-08-24 | 15 | 15 | 1,874 | 1,874 | 2 |
| Sally | 2020-09-14 | 7 | 7 | 136 | 136 | 0 |
| Delta | 2020-10-08 | 5 | 5 | 216 | 216 | 1 |
| Zeta | 2020-10-28 | 4 | 4 | 387 | 387 | 0 |
| Ida | 2021-08-29 | 22 | 22 | 951 | 951 | 0 |
| Nicholas | 2021-09-14 | 2 | 2 | 30 | 30 | 0 |
| Ian | 2022-09-27 | 13 | 13 | 517 | 517 | 13 |
| Nicole | 2022-11-09 | 2 | 2 | 68 | 68 | 2 |
| Idalia | 2023-08-29 | 6 | 6 | 160 | 160 | 6 |
| Beryl | 2024-07-08 | 6 | 6 | 33 | 33 | 6 |
| Debby | 2024-08-04 | 5 | 5 | 339 | 339 | 5 |
| Francine | 2024-09-11 | 3 | 3 | 105 | 105 | 3 |
| Helene | 2024-09-25 | 24 | 24 | 2,584 | 2,584 | 24 |
| Milton | 2024-10-07 | 5 | 5 | 260 | 260 | 5 |
| Isaias | 2026-10-08 | 3 | 3 | 131 | 131 | 3 |

## Reporting-regime boundaries

The rule periods in `rule_period` (by DIRS activation date) and which storms fall in each:

| Period | From | To | Storms |
|---|---|---|---|
| Voluntary DIRS, voluntary Framework | 2016-01-01 | 2024-04-30 | Barry, Delta, Dorian, Florence, Harvey, Ian, Ida, Idalia, Irma, Laura, Michael, Nate, Nicholas, Nicole, Sally, Zeta |
| MDRI in force, DIRS voluntary | 2024-05-01 | 2025-02-19 | Beryl, Debby, Francine, Helene, Milton |
| MDRI + mandatory DIRS | 2025-02-20 | 2026-06-29 | none in scope |
| Mandatory DIRS, with FCC 26-34 in effect from 2026-06-30 (its revised reporting list and public-safety networks paragraph, 47 CFR 4.18(a)(1)–(5) and (c), delayed indefinitely) | 2026-06-30 | open | Isaias |

- **Mandatory DIRS (FCC 24-5).** The rule itself took effect April 11, 2024 (Federal Register 2024-07402), with compliance deferred; the order allowed compliance no earlier than November 30, 2024. The Federal Register notice 2025-00495 (90 FR 6839) was published on January 21, 2025 and reads: "Effective February 20, 2025. Compliance with 47 CFR 4.18 ... is required as of February 20, 2025." No storm in scope has a DIRS activation in that period.
- **FCC 26-34.** 47 CFR 4.18 is the mandatory DIRS reporting rule itself. The Federal Register publication 2026-13155 (91 FR 39516, June 30, 2026) reads: "Effective June 30, 2026, except for amendatory instruction 3 (47 CFR 4.18), which is delayed indefinitely." In force from June 30, 2026 (amendatory instruction 2): daily reports from facilities-based providers even when nothing changed, no DIRS final report, and no reporting by providers without their own facilities (FCC 26-34, paras. 26 and 41). Delayed (instruction 3): the restated list of what each provider type reports and new paragraph (c), public safety voice and broadband networks, after Paperwork Reduction Act review and a Public Notice, not before November 30, 2026 (para. 52). The streamlined filing itself (a dynamic form, fewer fields, finer location) waits for changes to DIRS announced by a further Public Notice (para. 41); none was found in the Federal Register through 2026-12-13 (federalregister.gov, docket PS 21-346, searched 2026-12-13: after the rule itself, only two notices of petitions for reconsideration, 91 FR 64872 and its correction 91 FR 66069, October 2026, and no notice setting an effective date; the FCC's own site refuses automated requests and was not checked). So the stored label "Streamlined DIRS (FCC 26-34)" overstates what was in force when Isaias 2026, the only storm after the date, was reported (October 2026); it is shown here as "Mandatory DIRS, with FCC 26-34 in effect from 2026-06-30 (its revised reporting list and public-safety networks paragraph, 47 CFR 4.18(a)(1)–(5) and (c), delayed indefinitely)". The stored label is kept in `results.json`, the panel and every published file in 5.0.0 as well (Tim's decision, 2026-12-13): it is a published value in every P3 row, changing it is not one of this release's corrections, and the displayed wording above says what was in force.
- **Layout.** Every storm from Barry (2019) on, including Isaias, prints cause columns on county rows; backup-power columns appear from Ian (2022) on (and in a few earlier reports, table above). Isaias's reports carry the same county-row columns as 2024's (cause and backup power, table above).

## `data/analysis/results.json`

Nested JSON, one key per chapter (`chapter_1` to `chapter_9`, then `v2_1_public_record_misses`, `v2_2_backup_power`, `v2_3_power_cell_timing`, `v2_5_groups`, `v2_5_network_redundancy`, `v2_1_1_report_card`). Each number is stored with its interval (`ci_low`, `ci_high`), `n`, `unit` and `method` where it has them. Floats are written to 10 significant digits (since 2.2.0). The README maps each page section and figure to its key and script.

Intervals: The county bootstrap (chapters 3 to 6 within each storm; chapters 8 and 13 across storm-counties) resamples counties as if they were independent. Counties hit by the same storm share its wind, flooding, power grid and networks, so their outcomes are correlated, and these intervals may be somewhat narrow. The storm bootstrap (medians and pooled shares across storms, chapter 7's zone shares, chapter 12) resamples whole storms, and the models in chapters 7, 8 and 13 use storm- or county-clustered intervals. This is a note on the method, not a change to any result.

### Page chapters and results.json keys

The page numbers its chapters 1 to 12 (since November 25, 2026); the keys of `results.json` keep their original numbering and did not change. Dated entries in `docs/decisions.md` use the chapter numbers the page had when they were written (the last column).

| Page chapter | results.json key (unchanged) | Chapter number on the page before |
|---|---|---|
| The data (unnumbered) | `chapter_1` | 1. The question and the data (its heatmap is now in 10) |
| 1. Anatomy of a storm: Isaias, October 2026 | `chapter_2` | 2 |
| 2. How much goes dark | `chapter_3` | 3 |
| 3. How fast it comes back | `chapter_4` | 4 |
| 4. Why sites go dark | `chapter_5` | 5 |
| 5. The power coupling | `chapter_6`, `v2_3_power_cell_timing` | 6 (and 12, now a subsection) |
| 6. Running on backup power (Exploratory) | `v2_2_backup_power` | 11 |
| 7. Exposure | `chapter_7` | 7 |
| 8. Social vulnerability | `chapter_8` | 8 |
| 9. Mobile providers (Exploratory) | `v2_5_network_redundancy`, `v2_5_groups` | 13 |
| 10. Where the reports stop (Exploratory) | `v2_1_public_record_misses`, `chapter_1` | 10 (its heatmap was in 1) |
| 11. How complete the reports are (Exploratory) | `v2_1_1_report_card` | 14 |
| 12. Did the rules help? | `chapter_9` | 9 |
