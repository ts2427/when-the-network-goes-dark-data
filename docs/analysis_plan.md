# Analysis plan: "When the Network Goes Dark"

**Status: committed 2026-11-22, before any recovery outcome was computed. Not blind: see "Seen before registration". Open items are listed under "Before approval".**

Follows CLAUDE.md, docs/decisions.md and the step docstrings.

## Seen before registration
This plan was drafted, and revised, after outcome figures had been seen. **It is not blind to the reports below.** Claude Code, which drafted it, saw these while building and checking the parser, and showed some to the author:
- **Isaias, Oct 12, 2026:** every county row, all totals, the subscriber count, and the prior day's overall and state percents (so the one-day recovery).
- **Michael, Oct 20, 2018:** every county row, the total, the subscriber count, the prior day's percent, and the four-day fall from 12.7% to 5.5%.
- **Helene, Sep 30, Oct 1, 2 and 6, 2024:** every state total with causes and backup power, headlines, subscriber counts, prior-day percents (so the state recovery paths from Sep 29 to Oct 6), and some county rows.
- **Debby, Aug 5, 2024, and Ian, Sep 28, 2022:** totals with causes, headlines, subscriber counts, and some county rows.
- **Fiona, Sep 24 and 26, 2022 (out of scope):** totals, headlines, subscriber counts, and some county rows.
- **All reports with cause columns:** how many rows and sites had no cause, and the largest gaps.
- **Secondhand:** news and search summaries of Isaias outages (about 18% of sites out in Florida, 17% in Alabama, over 600 sites); a 3.6% Connecticut figure for Isaias 2020; the span of report dates for several 2017–2024 storms, which hints at recovery length; Helene's 4,562 sites out on Sep 28, 2024 and the pooled cause shares in Olukola et al. (both in the project docs).
- **Storm strength:** landfall category for Michael and Isaias, and wind speed for Isaias.
- **Not seen (at first registration):** EAGLE-I, SVI or county exposure data, any computed recovery time, and county tables from any other report.
- **Seen after registration, before chapter 3 was computed (added 2026-11-22):** while building steps 3-8, Claude Code saw every report's parsed county rows and totals, step 4's console output with each report's computed and stated overall % out (so each storm's day-by-day overall % out), the validation summaries shown to the author (status by storm; cause-gap counts), Helene's Sep 28 rows summing to 4,562 sites out, EAGLE-I match rates and state coverage by storm, the count of counties inside each storm's 34- and 64-kt radii and the median distance to track, FEMA declared-county counts by storm, and Michael's 261 sites served in Jefferson County, FL. Not seen: any computed peak by storm as defined in ch. 3, recovery times, site-days lost, cause shares by day, the power coupling, or any SVI breakdown.
- **The author, Timothy D. Spivey, in his own words:** "The author works in telecommunications operations on the Gulf Coast, has general professional familiarity with storm restoration from that work, and lived through several of these storms locally. No non-public data was used in this project. Beyond the items listed above, the author has seen only what Claude Code reported during setup: the full Isaias Oct 12 county table, the cause-gap counts for the ten validation reports, and the report date range for each storm, which hints at how long recovery took."

## Questions
1. How much of the network goes dark, and how long until it is back?
2. Why do cell sites go dark: damage, power, transport, or no cause given?
3. How closely do telecom outages co-move with power outages?
4. Are exposure and social vulnerability associated with how long counties wait?
5. Did the 2022–2025 FCC rules (MDRI, mandatory DIRS) coincide with faster recovery? **Descriptive only.**

## Scope and keys
- Gulf and Southeast hurricanes, 2017–2026, in the ten states in `config.STUDY_STATES`, with public DIRS county tables.
- The storm list is fixed from activation notices before recovery is computed. Every exclusion is listed with a reason.
- Puerto Rico is out of scope. Both Fiona reports are marked `out_of_scope`.
- **Storm key:** NHC ID plus DIRS activation date (the first notice's release date), never the name.
- **Unit:** county (5-digit FIPS) × report, with each report's as-of time.

## Validation
- **Every report in scope must pass step 4 before use,** not a sample. A failure stops the build.
- `flagged` and `known_fcc_inconsistency` reports are used, with each reason from `validation_dirs.csv` stated in the page's methods.
- Exceptions come only from the three checked lists in `manifest/`.
- Excepted counties stay in sites served, as printed. The page uses the computed % out and records the stated one.

## Reporting rules
- Every outage figure is given as a count and a percent, with its sites-served denominator.
- Every headline number carries its uncertainty and comes from `results.json`.
- A gap of one day may be interpolated for display, and is marked. Longer gaps are never interpolated. Event times across any gap are interval-censored.
- A county that leaves the reports, or is still out at deactivation, is censored, not recovered.
- Every time chart marks the rule periods.
- Wording is "is associated with", "co-moves with" or "coincides with".

## Outcomes
- **Peak (ch. 3):** most sites out, as a count and a percent, by days since landfall, with cable and wireline subscribers out.
- **Recovery (ch. 4):** share of affected sites restored by day since peak, where affected means the number out at the peak. Report time to 50% and to 90% restored and site-days lost, with county-bootstrap bands. Where counties leave the reports, show bounds.
- **Waiting time (ch. 8):** time until a county is below 5% of sites out.
- **Rebound rule (decided 2026-11-22, before any chapter 4 result was seen):** a county (or a storm's total) counts as reaching 50% or 90% restored, or below 5% out, at the first report from which it stays past that threshold in every later report that includes it. If it leaves the reports before then, it is censored. Times are interval-censored between that report and the one before. The first crossing is a sensitivity display.

## Causes (ch. 5)
- Damage, power, transport and "unattributed" shares are reported together, by day and storm.
- **Every cause share is a share of sites out, not just of attributed sites.**
- `out_overattributed` is shown beside the shares and never netted against unattributed sites. It is described as consistent with sites out for more than one cause, not as an FCC error. Eleven reports (Idalia 2023, Beryl 2024) print the FCC's note that totals "may differ from the sum of numbers of cell sites out by cause" because of "sites being out due to multiple causes or because providers are still assessing the causes"; `validation_dirs.csv` records which (`fcc_multiple_causes_note`). Earlier reports carry no such note, so for them the reading is an inference, and the page says so.
- A report without cause columns (Michael, Oct 20, 2018) is "not collected", not zero, and is left out of the share denominators.
- Shares published on an attributed-only base, as in Olukola et al., are not directly comparable.

## Power (ch. 6)
- EAGLE-I value nearest each report's as-of time, within 30 minutes, plus 6, 12 and 24 hours earlier for lead and lag.
- Use the coverage and modeled-customer files, and flag low-coverage counties on every result. "Customers" means meters.
- EAGLE-I covers 2014–2025, so **Isaias 2026 has no power match or overlay** until a 2026 release exists. poweroutage.us is not a substitute.

## Exposure and waiting time (ch. 7–8)
- **Exposure:** distance to track, wind at the nearest track point, and 34/50/64-kt radii, from HURDAT2 through 2025 and the NHC GIS best track for 2026.
- **Chapter 7:** a simple calibrated model of peak % out on exposure.
- **Chapter 8:** time to below 5% out by SVI 2022 quartile. Discrete-time hazard (complementary log-log) with exposure, storm fixed effects, county-clustered standard errors, and interval and right censoring.
- **This model is not used for the rules:** storm fixed effects absorb the rule periods.

## Rule periods
| Period | Storm's DIRS activation date | Known storms (confirm from FCC activation notices) |
|---|---|---|
| P0: neither rule | Before 2024-05-01 | Michael and other earlier storms |
| P1: MDRI only | 2024-05-01 to 2025-02-19 | Beryl, Debby, Francine, Helene, Milton |
| P2: MDRI and mandatory DIRS | 2025-02-20 to 2026-06-29 | Possibly no hurricane |
| P3: both, DIRS modified | 2026-06-30 onward | Isaias (October 2026) |

The FCC's Third Report and Order (FCC 26-34) removed DIRS final reports and exempted non-facilities-based filers from 2026-06-30. Form and field changes follow at dates still to be announced. **The only post-mandate hurricane identified so far falls after that change.**

## Policy chapter (ch. 9): descriptive only
- Show each storm's peak, time to 50% and 90%, site-days lost and censoring, grouped by period, with its band and exposure.
- For each period, give the number of storms and the median and range across storms. A period with one storm is shown as that storm.
- No regression on period, hazard ratio, significance test, p-value or adjusted difference between periods.
- The strongest permitted wording is "recovery in storms after the rule coincided with shorter (or longer) times".

## Sensitivity displays (all reported, whatever they show)
1. Drop one storm at a time, and separately the Helene-Milton overlap counties.
2. Hold each county's sites served at its peak-day value.
3. Best and worst cases for censored counties.
4. With and without low-coverage EAGLE-I counties (state's minimum covered share below 0.75 that year; 2017, 2023 and 2024 are coverage_unknown and shown separately) (ch. 6).
5. With and without flagged reports.
5b. Without reports with a serious flag only (deviation, added 2026-11-22 after the chapter 3 result: see docs/decisions.md). Serious: headline_mismatch, state_total_missing, no_printed_totals, outside_notice_area, table_not_in_list (and the names check's "in table, not in the report's county list"). Benign: causes short of sites out, spelling variants, over-attribution confirmed by the second reading, a name the FCC lists twice, and entries on the checked exception lists.
6. With and without reports kept by the state_total_missing rule (Helene Sep 28, 2024), which was made after seeing that it would restore that report.
7. EAGLE-I with a missing record treated as zero customers out, only for counties with at least one EAGLE-I record in that storm's window (the main results leave it blank) (ch. 6).

## Red flags (any one means "coincided with faster recovery" is not written)
- Dropping any one storm reverses the ordering of periods.
- The ordering depends on 50% versus 90%, or on the treatment of censoring.
- Recovery was already shortening across P0 by a similar amount.
- The county site denominators jump at a rule date, or move more than 10% within a storm.
- Activations end systematically sooner, or with more counties still out, in one period.
- Wind exposure or peak outage has no overlap across periods.

## What this design can't rule out
**With few storms per period, this is association, not proof.**
- Anything else that changed over time: hardening, backup power, 5G build-out, satellite backhaul, utility practice, the voluntary framework that preceded MDRI.
- Differences between storms that wind, intensity and power data do not capture, such as flooding, road access and fiber cuts.
- A change in measurement rather than in restoration. Mandatory reporting changes who reports, so measured outages can move with no change on the ground.
- Mandatory DIRS, the June 2026 changes and Isaias itself coincide and can't be told apart.
- Anticipation, since MDRI was adopted in 2022 and some carriers may have complied early.
- Carrier-level behavior, since public tables combine all providers.
- Seeing no difference between periods does not show that there was none.

## Before approval
- [ ] Add the daily reports to the manifest and pass step 4 on all of them.
- [x] Set the low-coverage threshold for EAGLE-I (0.75, 2026-11-22).
- [x] Decide how a rebound after crossing 50%, 90% or 5% is timed: the first report from which the threshold holds in every later report (2026-11-22); first crossing is a sensitivity display.
- [x] Resolve Virginia's "Franklin, Franklin" (county or city) for FIPS: a plain name is the county; the tables write cities as "X CITY".
- [x] Check Michael's 261 sites served in Jefferson County, FL (Isaias reports 40): printed in all 16 Michael reports with 0 out, confirmed by the second reading. Kept as printed and flagged as an apparent FCC denominator error; Michael's peak is also given without it (2026-11-22).
- [ ] Complete "Seen before registration", then commit before computing any outcome.

## When it publishes
- Follow the threshold-site demos convention: the public snapshot (code, tests, manifests, docs, results) goes in `demos/hurricane_resilience/`, and the page goes on the Work page with the demonstration tag.
- The publish step copies `output/validation_summary.csv` into the snapshot.
- Each chapter uses the retention playbook's layout: claim, exhibit, what it means. Then methods, data, licenses and sources.
- The cleaned county-day panel is published under CC BY 4.0 with the parser, keeping `out_unattributed` and `out_overattributed`.
- Show the OpenFEMA disclaimer, cite the EAGLE-I DOIs, and don't redistribute the Olukola et al. dataset.
- An independent check of every number and claim against `results.json` comes before publishing.

## Sources
Only entries marked VERIFIED in `docs/literature.md` are cited. For the rules: FCC 21-34, FCC 22-50 (MDRI), FCC 24-5 and DA 25-74 (mandatory DIRS), FCC 26-34. Rule identifiers and dates checked 2026-11-22: DA 25-74 is the PSHSB notice (adopted Jan 21, 2025) setting February 20, 2025 as the compliance date for mandatory DIRS (Federal Register 2025-00495); FCC 26-34 (adopted May 20, released May 21, 2026) was published in the Federal Register on June 30, 2026 (2026-13155), and the FCC says its final-report removal and non-facilities-based exemption take effect on publication. The MDRI date (May 1, 2024) is from the November 16 research. FCC 21-34 is not used.

## Future covariates (not in this version)
- FCC Broadband Map county summaries (cable, fiber, fixed wireless availability): dropped from this version on 2026-11-22 after broadbandmap.fcc.gov/robots.txt returned 403.

## Addendum — proposed, not yet run (2026-11-28)

Tim's Part G, 2026-11-28. Six analyses are pre-specified here before any of them is computed. None has been run, and no
number below is a result. Each will run only after this addendum is committed. Each is exploratory: its results go in
new files and change no existing value. Each reports its result whatever it is.

### (a) Battery-to-outage transition (day resolution, county level)
- **Outcome:** a county's first report with at least 5% of its cell sites out (onset), in a discrete-time hazard over
  its reports.
- **Exposure:**
  - EAGLE-I's share of customers out, matched to each report's "as of" time (the nearest prior 15-minute record, within
    15 minutes), at lags of 0, 4, 8, 24 and 48 hours;
  - the county's share of sites on backup power in the previous report.
- **Model:** a discrete-time complementary log-log hazard, with an interval-length offset, storm fixed effects and
  county-clustered intervals; one model per lag.
- **Storms:** those with the backup-power column and an EAGLE-I release: Laura and Delta (2020); Ian and Nicole (2022);
  Idalia (2023); Beryl, Debby, Francine, Helene and Milton (2024). Isaias 2026 has no EAGLE-I release yet.
- **Support:** the hazard ratio for power out is above 1, with its 95% interval excluding 1, at the 4-hour or 8-hour
  lag, and larger there than at lag 0 (consistent with batteries lasting four to eight hours, per the FCC's January 16,
  2025 letter).
- **No support:** every lag's interval includes 1, or the lags show no ordering.
- **Labelling:** day resolution and county level. The data see one snapshot a day and no individual battery.

### (b) Social vulnerability, measured three ways
- **Outcome:** the main chapter-8 outcome: the time for a storm-county to stay below 5% of sites out.
- **Exposure:**
  - primary: the quartile of SVI Theme 1 (socioeconomic, `svi_socioeconomic`);
  - alternate: overall SVI (`svi_overall`, the published model);
  - alternate: FEMA National Risk Index social vulnerability. It is not yet in the project; downloading it needs Tim's
    approval.
- **Control:** RUCA. It is tract-level, so the county's population share in metropolitan tracts (RUCA 1 to 3) is used.
- **Model:** the published chapter-8 model (cloglog, storm fixed effects, wind zone, distance and wind) plus RUCA; the
  same storms.
- **Support:** the most vulnerable quartile's hazard ratio has a 95% interval excluding 1 under the primary measure.
- **No support:** the interval includes 1.
- **Reporting:** all three measures are reported, whatever the results, with the plan's censoring sensitivities.

### (c) Hazard layers and the slow tail
- **Outcome:** whether a storm-county is still at or above 5% of sites out 7 days after its first report at or above 5%
  (the slow tail). Counties that leave the reports before day 7 are censored, as in chapter 8.
- **Exposure:**
  - county maximum storm surge or high-water mark (the NHC Tropical Cyclone Reports' tables; USGS ScienceBase STN
    releases where they exist);
  - storm-total rainfall (Stage IV, or MRMS where available, averaged over the county);
  - NFIP claims per housing unit (OpenFEMA).
- **Model:** the chapter-8 hazard with each layer added in turn and then together, with leave-one-storm-out
  calibration.
- **Storms:** those with each layer (surge applies to coastal counties only); downloads need Tim's approval
  (`docs/STORM_COVERAGE.md`).
- **Support:** a layer's hazard ratio is below 1 (slower recovery), with its 95% interval excluding 1, and adding it
  improves held-out calibration.
- **No support:** intervals include 1, or calibration does not improve.

### (d) Carry-over of damage coding (a formal version of Part B)
- **Outcome:** a county's damage-coded sites in the later storm's first report that lists it, as a share of its sites
  out.
- **Exposure:** the county was in the earlier storm's reports, and its sites out and damage-coded sites at the earlier
  storm's last report.
- **Controls:** the later storm's wind zone, distance and wind.
- **Model:** a binomial GLM (damage among sites out), with storm-pair fixed effects and county-clustered intervals.
- **Storm pairs:** every pair in the panel whose DIRS activations are at most 60 days apart and whose reports share
  counties: Laura and Delta, Sally and Zeta, Helene and Milton, and any other pair the rule finds, listed before
  fitting.
- **Support:** the odds ratio for overlap counties is above 1, with its 95% interval excluding 1.
- **No support:** the interval includes 1.
- **Wording:** descriptive. A higher damage share would show that coding differs in overlap counties, not why.

### (e) California, exploratory
- **Outcome:** a county's peak share of cell sites out in each California DIRS activation (wildfires, power shutoffs).
- **Exposure:** the county's share of area in Tier 2 or Tier 3 High Fire-Threat Districts, before and after July 16,
  2021, the 72-hour rule's deadline.
- **Model:** a pre/post comparison by HFTD share, with event fixed effects (difference in differences, descriptive).
- **Events:** California activations, which are not in the panel; their reports need manual download (pending).
- **Support:** a post-period reduction in high-HFTD counties relative to low ones, with an interval excluding 0.
- **No support:** otherwise.
- **Caveats, stated with any result:**
  - heavy confounding (events differ in kind and size);
  - compliance was incomplete by the deadline (CPUC Public Advocates Office, 2022);
  - mobile generators count toward the requirement;
  - power-shutoff reports have no site counts (Tim's research summary).

### (f) IODA as an independent recovery signal
- **First:** read IODA's terms of use. If they forbid redistribution, only derived summary statistics are published.
- **Outcome:** for each storm and state, the time for IODA's active-probing signal to return to its pre-storm
  baseline.
- **Comparison:** the time for the state's DIRS restored share to reach 50% and 90%.
- **Model:** a Spearman rank correlation across storm-states, with a storm-bootstrap interval. It is kept as a separate
  layer and never merged into the panel.
- **Storms:** 2017 to 2026 in the study states, where IODA has data.
- **Support:** a positive correlation, with its interval excluding 0.
- **No support:** otherwise.

## Addendum — proposed, not run (2026-12-02)

Tim's prompt for 4.1.0, Part B5, 2026-12-02 (released as 5.0.0; Tim's decision of 2026-12-13). The release adds the cable/wireline and PSAP module
(`data/modules/wireline_psap/`) as data only: no finding, analysis or page claim is drawn from it in 4.1.0. The two
analyses below are proposed, not run. No number below is a result. Each runs only in a later release, after this
addendum is committed, and reports its result whatever it is. Both are exploratory, and their results go in new files.

### (g) Wireline and cell outages: do they move together?
- **What the module allows:** cable/wireline subscribers out are printed for the whole report area in most reports,
  and by state in some (Florence, Michael, Barry, Dorian, Zeta, Ida, Ian); never by county. So the unit is the storm's
  report area (or the state where a report prints states), by report day, never the county.
- **Outcome:** a report's cable/wireline subscribers out, as a share of the storm's own peak printed figure for the
  same geography.
- **Comparison:** the same report's cell sites out, summed from the panel's county rows over the same geography, as a
  share of that storm's peak.
- **Model:** within each storm, the Spearman correlation between the two daily series, then the median across storms
  with a storm-bootstrap interval; and the lag (in report days) between the two series' peaks, by storm.
- **Storms:** those with at least four reports that print a cable/wireline figure for a geography that does not change
  across those reports (a change of geography, such as Irma's on 2017-09-12, ends the series).
- **Support:** a median correlation above 0, with its interval excluding 0.
- **No support:** otherwise. Either way, "move together" is the most it supports: no direction or cause.
- **Limits:** "subscribers out as reported in aggregate; not attributable to any provider"; figures printed as "at
  least" (2017) are lower bounds and are reported as such.

### (h) PSAP disruption and wind exposure
- **First:** a hand-kept table placing each PSAP the reports name in its county (5-digit FIPS), from the name as
  printed and public sources only, with every unmatched name listed. Without it, only the state is known, and this
  analysis does not run.
- **Outcome:** for each storm and county, whether any PSAP there was reported down, re-routed, or operational without
  location information in any report.
- **Exposure:** the county's wind zone (inside the 34-, 50- and 64-knot radii), as the panel already defines it.
- **Model:** the share of storm-counties with a disrupted PSAP by wind zone, with storm-bootstrap intervals; no
  regression.
- **Support:** a share that rises from outside 34 knots to inside 64 knots, with the 64-knot and outside-34-knot
  intervals not overlapping.
- **No support:** otherwise.
- **Limits:** PSAP status comes from 911 service providers' filings, coordination with state 911 administrators and
  direct contact with PSAPs, as each report says. A PSAP that was never reported is not "unaffected". The reports list
  PSAPs by name in most storms but print only counts in some, so storm-counties are counted only where names are
  printed.

## Addendum — pre-registered before any result is computed (2026-12-13)

Tim's finishing prompt for the 5.0.0 release (Step 3.4), 2026-12-13. Written and committed on its own before the
analysis below is run; its results go in a new `results.json` namespace, `v5_0_cable_power_lag`, and no existing key
changes. Every result is labelled **Exploratory**. It reports its result whatever it is.

### (i) Cable/wireline and power recovery: the lag (run in 5.0.0)
- **Series.** For each storm with an EAGLE-I release (2017 to 2025), each geography for which the module table
  (`data/modules/wireline_psap/cable_wireline.csv`) prints a cable/wireline figure: the whole reporting area ("disaster
  area") or one state. One series per storm and geography, in report order, using only the reports that print a figure
  for that geography. Figures printed for different geographies are never added together. In a report shared by two
  storms a figure belongs to the storm it is attributed to in the module table (Texas to Nicholas, Louisiana to Ida).
- **Splicing.** A series never splices across the cable wording regimes (R1, R2, R3; `docs/wireline_psap_inventory.csv`,
  `cable_wording`): where the regime changes within a storm and geography, each regime's reports form their own series.
- **Power series.** For the same reports: EAGLE-I customers out at each report's as-of time, zero-filled (step 6's
  match), summed over that report's counties for the same geography (all its counties for "disaster area", that
  state's counties for a state); the counties of the storm's key only. Counties with no EAGLE-I coverage are left out
  and counted.
- **Peak.** The maximum value over the series' reports (ties: the earliest).
- **t50 / t90.** The first report after the peak at or below 50% / 10% of the peak; its time is its as-of time, in days
  since the peak report's as-of time.
- **Lag.** t50 for cable/wireline minus t50 for power, in days (positive: cable/wireline later).
- **Censoring.** A series that has not reached the threshold by its last report (DIRS deactivation, or the last report
  printing a figure for that geography) is censored at that report; a lag with a censored side is reported as censored,
  with its bound, and is not a number in any summary.
- **Eligible series.** At least 3 reports, and the peak is not the series' last report.
- **Sensitivity.** A fixed-footprint power series: only the counties present in every report of the series.
- **Summary.** Per series: both peaks, t50 and t90 for each, the lag, censoring. Across series: the number of series,
  the number with an uncensored lag, and the median of the uncensored lags (with its minimum and maximum). No
  interval, no test, no comparison between periods.
- **Never.** No percent out for cable/wireline: the reports print no denominator. No county-level figure. No claim of
  direction or cause: "comes back later/earlier than", never "because of".

### (j) Proposed, not run
- **Cable/wireline and transport-caused cell outages.** For the reports that print both, a cable/wireline series against
  the same report's cell sites out due to transport (summed over the same geography), each as a share of its own peak;
  Spearman correlation within storm, median across storms. Proposed, not run.
- **The 34–64 kt middle wind band for Finding 2.** The panel's wind zones split into outside 34 kt, 34–64 kt and inside
  64 kt, and Finding 2's peak share of sites out shown for the middle band beside the two others. Proposed, not run.

### Note, 2026-12-13 (after (i) was run): proposed for the next version, not applied in 5.0.0
- **Zero-peak series.** A series whose cable/wireline figure is zero in every report (in 5.0.0, Florence's Virginia
  series) has no recovery to time, yet the rules of (i) make it eligible with a lag of 0. Proposed for the next version:
  such a series is not eligible. In 5.0.0 the result of (i) stays as pre-registered, and its exclusion is shown beside it
  as a labelled sensitivity (median 0.98 days over 21 series; fixed footprint 0.49), not as the result.
