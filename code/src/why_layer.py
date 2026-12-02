"""The "Why this happens" layer, the backup-power section, the cause-field limitations and the Delta/Zeta sensitivity
(Tim's Parts A and B, 2026-11-28).

Each box keeps "what this data shows" (numbers from results.json or data/derived/) apart from "why, according to
published evidence" (quotes from primary sources opened on 2026-11-28; every claim and its source is in
data/raw/why_citations_2026-11-28.csv, copied to the data repository). No box presents a mechanism as something this
dataset proves, and none names a provider. Chapters are named by title, never "chapter N": step 11's renumbering
rewrites old chapter references across the page.
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def _derived(name: str) -> Path:
    """data/derived/ is beside src/ in the private project and at the data repository's root, beside code/."""
    for d in (HERE.parent, HERE.parents[1]):
        if (d / "data" / "derived" / name).exists():
            return d / "data" / "derived" / name
    return HERE.parent / "data" / "derived" / name


def f1(x, d=1):
    return f"{x:,.{d}f}"


def box(text: str) -> str:
    # a plain block, not <aside>: six asides with one label are six landmarks with the same name (axe landmark-unique)
    return f'<div class="why-box" markdown="1">\n\n**Why this happens.** {text}\n\n</div>\n'


# ---- references (APA 7), in the order first cited; every entry opened on 2026-11-28 ----
FCC_2007 = ("Federal Communications Commission. (2007). *Recommendations of the Independent Panel Reviewing the Impact "
            "of Hurricane Katrina on Communications Networks* (Order on reconsideration, FCC 07-177). "
            "https://docs.fcc.gov/public/attachments/FCC-07-177A1.pdf")
KWASINSKI = ("Kwasinski, A., Weaver, W. W., Chapman, P. L., & Krein, P. T. (2009). Telecommunications power plant damage "
             "assessment for Hurricane Katrina: Site survey and follow-up results. *IEEE Systems Journal, 3*(3), 277–287. "
             "https://doi.org/10.1109/JSYST.2009.2026783")
FCC_2025 = ("Federal Communications Commission. (2025a, January 16). *Letter from Chairwoman Jessica Rosenworcel to "
            "Representative Morgan Griffith on communications after Hurricane Helene*. "
            "https://docs.fcc.gov/public/attachments/DOC-409030A2.pdf")
NYC_2013 = ("City of New York. (2013). *A stronger, more resilient New York*, Chapter 9: Telecommunications. "
            "https://www.nyc.gov/assets/sirr/downloads/pdf/Ch_9_Telecommunications_FINAL_singles.pdf")
FCC_2019 = ("Federal Communications Commission, Public Safety and Homeland Security Bureau. (2019). *October 2018 "
            "Hurricane Michael's impact on communications: Preparation, effect, and recovery* (PS Docket No. 18-339). "
            "https://docs.fcc.gov/public/attachments/DOC-357387A1.pdf")
TX_RULE = ("Public Utility Commission of Texas. (2018). *Critical load industrial customers, critical load public safety "
           "customers, critical care residential customers, and chronic condition residential customers*, 16 Tex. "
           "Admin. Code § 25.497 (effective May 13, 2018). "
           "https://ftp.puc.texas.gov/public/puct-info/agency/rulesnlaws/subrules/electric/25.497/25.497.pdf")
FL_RULES = ("Florida Public Service Commission. *Continuity of service*, Fla. Admin. Code r. 25-6.044 (effective August "
            "17, 2006), https://flrules.org/gateway/RuleNo.asp?id=25-6.044; *Storm protection plan*, Fla. Admin. "
            "Code r. 25-6.030 (effective February 18, 2020), https://flrules.org/gateway/RuleNo.asp?id=25-6.030")
GANZ = ("Ganz, S. C., Duan, C., & Ji, C. (2023). Socioeconomic vulnerability and differential impact of severe "
        "weather-induced power outages. *PNAS Nexus, 2*(10), pgad295. https://doi.org/10.1093/pnasnexus/pgad295")
COLEMAN = ("Coleman, N., Esmalian, A., Lee, C.-C., Gonzales, E., Koirala, P., & Mostafavi, A. (2023). Energy inequality "
           "in climate hazards: Empirical evidence of social and spatial disparities in managed and hazard-induced power "
           "outages. *Sustainable Cities and Society, 92*, 104491. https://doi.org/10.1016/j.scs.2023.104491")
MITSOVA_2018 = ("Mitsova, D., Esnard, A.-M., Sapat, A., & Lai, B. S. (2018). Socioeconomic vulnerability and electric "
                "power restoration timelines in Florida: The case of Hurricane Irma. *Natural Hazards, 94*(2), 689–709. "
                "https://doi.org/10.1007/s11069-018-3413-x")
GUPTA = ("Gupta, Y., Liu, Z., & Mostafavi, A. (2024). Examining spatial and socioeconomic disparities in internet "
         "resilience during extreme weather events: A case study of Hurricane Harvey and Winter Storm Uri. *Urban "
         "Informatics, 3*(1), 19. https://doi.org/10.1007/s44212-024-00051-x")
MITSOVA_2019 = ("Mitsova, D., Escaleras, M., Sapat, A., Esnard, A.-M., & Lamadrid, A. J. (2019). The effects of "
                "infrastructure service disruptions and socio-economic vulnerability on hurricane recovery. "
                "*Sustainability, 11*(2), 516. https://doi.org/10.3390/su11020516")
FCC_2021 = ("Federal Communications Commission. (2021). *Resilient networks* (Notice of proposed rulemaking, FCC 21-99). "
            "https://docs.fcc.gov/public/attachments/FCC-21-99A1.pdf")
CAL_ADVOCATES = ("Public Advocates Office, California Public Utilities Commission. (2022, April 1). *Opening comments of "
                 "the Public Advocates Office on Administrative Law Judge's ruling requesting comment on closing "
                 "Rulemaking 18-03-011*. https://docs.cpuc.ca.gov/PublishedDocs/Efile/G000/M465/K594/465594846.PDF")
CPUC_OIR = ("California Public Utilities Commission. (2025). *Order instituting rulemaking to update communications "
            "emergency preparedness and network resiliency program* (R.25-07-014; issued August 1, 2025). "
            "https://docs.cpuc.ca.gov/PublishedDocs/Published/G000/M575/K209/575209768.PDF")
NHC_DELTA = ("Cangialosi, J. P., & Berg, R. (2021). *Hurricane Delta (AL262020)* (Tropical cyclone report). National "
             "Hurricane Center. https://www.nhc.noaa.gov/data/tcr/AL262020_Delta.pdf")
FCC_2025B = ("Federal Communications Commission. (2025b). *Resilient networks* (Third further notice of proposed "
             "rulemaking and order on reconsideration, FCC 25-45), Appendix E. "
             "https://docs.fcc.gov/public/attachments/FCC-25-45A1.pdf")
FCC_2026_FACT = ("Federal Communications Commission. (2026, April 29). *Disaster Information Reporting System (DIRS) "
                 "modernization report and order* (Fact sheet and draft). "
                 "https://docs.fcc.gov/public/attachments/DOC-421207A1.pdf")
FCC_2026 = ("Federal Communications Commission. (2026). *Resilient networks* (Third report and order, FCC 26-34; adopted "
            "May 20, 2026). https://docs.fcc.gov/public/attachments/FCC-26-34A1.txt")
BENTON = ("Andrews, J. R. (2026, July 7). Which communities go dark in a storm? *Digital Beat*. Benton Institute for "
          "Broadband & Society. https://www.benton.org/blog/which-communities-go-dark-storm")

# 2026-11-28 (review, domain expert): checked against their DOI metadata and the publishers' abstracts (R3 to R17 in
# manifest/downloads.csv). Coleman, Esmalian & Mostafavi (2020) was dropped: no abstract could be read (publisher 403).
BRUNEAU = ("Bruneau, M., Chang, S. E., Eguchi, R. T., Lee, G. C., O'Rourke, T. D., Reinhorn, A. M., Shinozuka, M., "
           "Tierney, K., Wallace, W. A., & von Winterfeldt, D. (2003). A framework to quantitatively assess and enhance "
           "the seismic resilience of communities. *Earthquake Spectra, 19*(4), 733–752. https://doi.org/10.1193/1.1623497")
REED = ("Reed, D. A., Kapur, K. C., & Christie, R. D. (2009). Methodology for assessing the resilience of networked "
        "infrastructure. *IEEE Systems Journal, 3*(2), 174–180. https://doi.org/10.1109/JSYST.2009.2017396")
KRISHNAMURTHY = ("Krishnamurthy, V., & Kwasinski, A. (2014). Empirically validated availability model of information and "
                 "communication technologies facilities under hurricane conditions. In *2014 IEEE 36th International "
                 "Telecommunications Energy Conference (INTELEC)* (pp. 1–8). IEEE. "
                 "https://doi.org/10.1109/INTLEC.2014.6972189")
KWASINSKI_2011 = ("Kwasinski, A. (2011). Effects of notable natural disasters from 2005 to 2011 on telecommunications "
                  "infrastructure: Lessons from on-site damage assessments. In *2011 IEEE 33rd International "
                  "Telecommunications Energy Conference (INTELEC)* (pp. 1–9). IEEE. "
                  "https://doi.org/10.1109/INTLEC.2011.6099777")

CTIA_2008 = ("CTIA—The Wireless Association v. Federal Communications Commission, 530 F.3d 984 (D.C. Cir. 2008). "
             "https://media.cadc.uscourts.gov/opinions/docs/2008/07/07-1475-1126058.pdf")

REFERENCES = [FCC_2007, KWASINSKI, FCC_2025, NYC_2013, FCC_2019, BRUNEAU, REED, KRISHNAMURTHY, KWASINSKI_2011,
              TX_RULE, FL_RULES, GANZ, COLEMAN, MITSOVA_2018, GUPTA, MITSOVA_2019, FCC_2021, CTIA_2008, CAL_ADVOCATES,
              CPUC_OIR, NHC_DELTA, FCC_2025B, FCC_2026_FACT, FCC_2026, BENTON]


# ---- the seven boxes ----

def causes_box(r: dict) -> str:
    d = r["chapter_5"]["headlines"]["pooled_all_storms"]["damage"]["value"]
    return box(
        "This data shows only the providers' own codes: power and transport (backhaul) account for most sites out, and "
        f"damage to the site for {f1(d)}%. Published evidence points the same way: after Hurricane Katrina the FCC's "
        "review panel found that base stations were in general \"not destroyed\" and that most wireless outages were "
        "\"due to a lack of commercial power or a lack of transport connectivity\" (FCC, 2007), and a site survey found "
        "the main cause of outage was \"lack of power due to fuel supply disruptions, flooding and security issues\" "
        "(Kwasinski et al., 2009). Most cell sites have batteries that \"can power the cell sites for four to eight "
        "hours\", and the use of fixed generators \"varies by company and by site\" (FCC, 2025a; on batteries, also City "
        "of New York, 2013), so a grid outage that lasts longer can take a standing site off the air. The mix can "
        "differ by terrain: for Helene, Olukola et al. (2026) find power dominant when pooled but transport ahead of "
        "power in mountainous North Carolina (52.2% against 47.3%, an ordering they report is not robust to how "
        "unattributed outages are allocated) and in Tennessee (69.9%), where \"fibre follows a small number of valley "
        "routes\". This dataset cannot show what happened at any one site.")


def power_box(r: dict) -> str:
    o = r["v2_3_power_cell_timing"]["headlines"]["orders"]
    cell, power = o["cell_first"]["count"], o["power_first"]["count"]
    more = "more often than" if cell > power else ("as often as" if cell == power else "less often than")
    return box(
        "This data shows cell outages moving with power outages within a storm, and, where the order could be "
        f"determined, cell outages falling below 5% first {more} power outages ({cell} storm-counties against "
        f"{power}; the order could not be determined for {o['undetermined']['count']}). Published evidence suggests a "
        "possible reason: in Bay County after Hurricane Michael, the FCC's figure shows sites out for lost power \"were "
        "restored much more quickly\" than sites out for backhaul; the report, citing a provider filing, suggests "
        "generators, being \"easier to pre-deploy and activate\", \"could account for the fast decline\" in power-caused outages (FCC, 2019); providers also deploy cells on wheels for supplemental "
        "coverage (FCC, 2019) and portable generators at sites without fixed ones (FCC, 2025a). I found no published evidence that utilities systematically put "
        "cell sites at the front of the restoration queue: Texas's critical-load rule gives listed customers notice of "
        "interruptions and says designation \"does not guarantee the uninterrupted supply of electricity\" (Public "
        "Utility Commission of Texas, 2018), and Florida's continuity-of-service rule asks utilities to restore "
        "service \"within the shortest time practicable\" without setting an order (Florida Public Service "
        "Commission, r. 25-6.044).")


def recovery_box(r: dict) -> str:
    lr = r["v2_1_public_record_misses"]["headlines"]
    n_out, n = lr["n_storms_with_sites_out_at_last_report"], lr["n_storms"]
    seen = f"in all {n} storms" if n_out == n else f"in {n_out} of {n} storms"
    return box(
        f"This data shows the first half of recovery coming fast and the last stretch rarely seen: {seen} the FCC's "
        "last public report still showed sites out (Where the reports stop). Published evidence: in Bay County after "
        "Hurricane Michael, power-caused outages fell faster than backhaul-caused ones (FCC, 2019), and backhaul "
        "outages \"began to increase in the days following the storm\", many from the recovery itself, as crews "
        "clearing debris or replacing utility poles cut fiber; one backhaul provider told the FCC that crews restoring "
        "utility poles had cut its property \"at least 33 times\", and the power company told the FCC its own "
        "investigation found it had cut newly installed fiber \"four (4) times\" (both in FCC, 2019). The sites left also face flooding and blocked roads: after "
        "Helene one provider reported \"denial of site access due to flooded roads\" (FCC, 2025a). The FCC's public "
        "reports end when DIRS is deactivated, so the last sites are usually not seen coming back. Engineering "
        "frameworks count \"reduced time to recovery\" among the measures of resilience (Bruneau et al., 2003), and "
        "have characterised power and telecommunications networks after Hurricane Katrina (Reed, Kapur & Christie, "
        "2009); site-days lost here is a measure of that kind. An availability model checked against field data from "
        "Katrina, Ike and Sandy found the expected availability of telecommunications sites' standby power \"below "
        "accepted standards in the telecom industry\" (Krishnamurthy & Kwasinski, 2014; on lessons from on-site damage "
        "assessments, Kwasinski, 2011).")


def exposure_box(r: dict) -> str:
    return box(
        "This data shows much larger outages inside a storm's strongest winds than outside them; it shows the "
        "association, not the mechanism. Published evidence: after Hurricane Michael the FCC's report, citing one "
        "provider's comments, says that \"aerial fiber "
        "was most susceptible to damage during the hurricane (e.g., wind damage, trees on wires)\" (FCC, 2019), and "
        "after Katrina the review panel found that \"the duration of power outages far outlasted most generator fuel "
        "reserves\" (FCC, 2007). Outside the strongest winds those failures are plausibly fewer, which would fit the "
        "smaller share there; this dataset does not test it. Wind is not the only hazard: Helene \"drove more than 400 "
        "miles inland\", and in the mountains, as Andrews (2026) describes it for the Benton Institute, \"a narrow valley routinely carries "
        "the road and the fiber along the same few miles, so when the road washes out, the lines beside it are often "
        "left inoperable as well\". The wind zones here do not measure inland flooding.")


def svi_box(r: dict) -> str:
    return box(
        "This data shows no clear difference by social vulnerability under the main model (the claim above gives the "
        "intervals). Published evidence on power outages, not cell service, finds a gap: across eight Atlantic "
        "hurricanes from 2017 to 2020, a one-decile change in the SVI's socioeconomic theme was associated with a 6.1% "
        "change in how long counties waited for power to return to 95% of customers (Ganz et al., 2023, abstract), and "
        "after Winter Storm Uri and Hurricane Ida, areas with lower incomes had longer median outages (Coleman et al., "
        "2023); Mitsova et al. (2018) studied power restoration timelines and vulnerability in Florida after Irma. For "
        "internet service, a study of Harris County, Texas, found vulnerable communities faced worse disruptions in "
        "Harvey and Uri (Gupta et al., 2024, abstract), and a Florida household survey finds losing power and cell "
        "phone or internet service to be significant predictors of recovery (Mitsova et al., 2019, abstract). I found no published study "
        "of the FCC's cell-site outages by social vulnerability. The closest is HABRI, an index of broadband outage risk "
        "for North Carolina and Tennessee built by Andrews and Hollman and published by the Benton Institute, which "
        "includes a community coping-capacity component and was checked against the outages providers reported to the "
        "FCC after Helene across North Carolina's 100 counties (Andrews, 2026); it "
        "estimates risk rather than comparing recovery by vulnerability, so this result has no direct comparison.")


def providers_box(r: dict) -> str:
    return box(
        "This data shows no consistent difference between counties served by more or fewer mobile providers. A "
        "plausible explanation, not a finding: providers in a county often depend on the same towers, utility poles, "
        "fiber routes, electric feeders and roads, so a storm that cuts one of them can cut several networks at once (a "
        "common-mode failure). After Hurricane Michael the FCC found that third-party crews clearing debris or "
        "restoring power lines and utility poles damaged communications assets, bringing restored service down again "
        "(FCC, 2019). This dataset cannot test it: the public tables combine all providers.")


BACKUP_HEADING = "### Why backup-power mandates stalled {#why-backup-power-mandates-stalled}"


def backup_section(r: dict) -> list:
    text = (
        "**What the record shows.** After Hurricane Katrina the FCC adopted a rule in 2007 requiring backup power, "
        "\"eight hours for cell sites\"; the wireless industry asked the FCC to reconsider and petitioned for review in "
        "court (an industry position: CTIA's petition, cited in FCC, 2021). In July 2008 the D.C. Circuit did not rule "
        "on the merits: because none of the rule's requirements would take effect unless and until the Office of "
        "Management and Budget approved its information collections, it held that \"the case is unripe\" and would \"hold it in abeyance "
        "pending OMB's decision\" (*CTIA v. FCC*, 530 F.3d 984, D.C. Cir. 2008). OMB then \"rejected the proposed "
        "information collection that was a prerequisite to the rules taking effect\"; in the FCC's words, the "
        "Commission \"stated its intent to revise the backup power requirements, and the D.C. Circuit Court dismissed "
        "the petitions for review as moot and vacated the challenged rules\", and it \"ultimately deleted its backup "
        "power requirements in 2011\" (FCC, 2021). California adopted a 72-hour backup-power requirement for wireless sites in "
        "its Tier 2 and Tier 3 High Fire-Threat Districts in 2020 (Decision 20-07-011, as described in Public Advocates "
        "Office, 2022); the CPUC's Public Advocates Office, a party to the proceeding, argued in April 2022 comments "
        "that the facilities-based wireless providers it reviewed had not met it by the July 16, 2021 deadline (Public "
        "Advocates Office, 2022). The CPUC's 2025 rulemaking order (R.25-07-014) reported that from 2021 to 2023 \"the "
        "percentage of wireless HFTD Tier 2 and 3 Facilities with 72 hours of backup power increased 54%\", that about "
        "28% of those wireless sites \"remain susceptible to service outages\" at sites deemed infeasible for backup "
        "power (the order notes the program does not \"establish a process to confirm infeasibility\"), and that the "
        "CPUC \"has allowed the use of mobile backup generators\" to count toward the requirement (California Public "
        "Utilities Commission, 2025). This section describes the rules' history; this dataset does not measure "
        "their effect.")
    return [f"{BACKUP_HEADING}\n", text + "\n"]


# ---- Part B: the sensitivity line and the cause-field limitations ----

def cause_sensitivity_line(r: dict) -> str:
    s = pd.read_csv(_derived("cause_shares_sensitivity.csv"))
    head = r["chapter_5"]["headlines"]["pooled_all_storms"]
    pub = s[s.panel.str.startswith("all storms")].iloc[0]
    for k in ("power", "transport", "damage"):
        if round(pub[k], 6) != round(head[k]["value"], 6):
            raise ValueError("data/derived/cause_shares_sensitivity.csv is not from this results.json: rerun "
                             "src/21_cause_quality_check.py")
    x = s[s.panel == "without Delta and Zeta"].iloc[0]
    return (f"**Sensitivity.** Without Delta and Zeta, flagged for their damage coding (data/derived/"
            f"cause_quality_flags.csv): power {f1(x.power)}%, transport {f1(x.transport)}%, damage {f1(x.damage)}% "
            f"({int(x.n_storms)} storms, {int(x.n_reports)} reports; data/derived/cause_shares_sensitivity.csv). The "
            f"headline shares above include every storm; without Delta and Zeta, damage falls from "
            f"{f1(head['damage']['value'])}% to {f1(x.damage)}%.\n")


def cause_field_limitations(r: dict, first_cause_storm: str, first_cause_year: int, note: str) -> str:
    return (
        "**Cause-field limitations.** "
        "Causes are reported by the providers themselves: each report \"incorporates network outage data submitted by "
        "communications providers\" to DIRS. Only transport is defined in the reports, in a footnote: \"These are cell "
        "sites that are out due to issues with the (typically wireline) networks that route communications traffic to "
        "and from the cell sites\" (Hurricane Ida report, August 31, 2021, DOC-375367A1); damage and power are not "
        "defined. The FCC's proposed worksheet list names the fields \"Cell Sites Out Due to Cell Site Damage by "
        "County\", \"Cell Sites Out Due to Transport by County\" and \"Cell Sites Out Due to No Power at Cell Site by "
        "County\" (FCC 25-45, Appendix E; the same list is in the draft attached to the FCC 26-34 fact sheet). I "
        "found no published rule for counting a site with several causes; reports for Idalia (2023) and Beryl (2024) "
        f"say \"{note}\" The public reports print no cause columns before {first_cause_year} ({first_cause_storm}); "
        "the FCC's Hurricane Michael report shows that DIRS recorded causes in 2018 (Figure 4), but the public reports "
        "did not print them. " + carryover_text() + "\n")


def carryover_text() -> str:
    """The carry-over test, reported plainly (Tim's wording, 2026-11-28); the numbers come from
    data/derived/cause_carryover_check.csv. The landfall quote is context only, not the explanation."""
    c = pd.read_csv(_derived("cause_carryover_check.csv"))
    d = c[c.pair == "Laura to Delta"]
    z = c[c.pair == "Sally to Zeta"]
    before_out, before_dmg, after_dmg = int(d.before_sites_out.sum()), int(d.before_damage.sum()), int(d.after_damage.sum())
    if not before_out < after_dmg:
        raise ValueError("the carry-over numbers changed: reword the cause-field limitations")
    zeta_states = set(z.state)
    if "Georgia" in zeta_states:
        raise ValueError("Sally's reports now share Georgia counties with Zeta: reword the cause-field limitations")
    return (f"I tested whether outages left from Laura and Sally explain the damage codes. They explain at most "
            f"{before_out} of Delta's {after_dmg} damage-coded sites in shared counties ({before_dmg} if only "
            f"damage-coded sites carried over), and Zeta's largest damage count is in Georgia, which Sally's reports "
            f"never covered. The high damage shares remain unexplained (data/derived/cause_carryover_check.csv); Delta "
            f"and Zeta are flagged anomalous (data/derived/cause_quality_flags.csv). For context only, Delta made "
            f"landfall \"only about 10 n mi east of where Hurricane Laura's eye struck the coast\" (Cangialosi & Berg, "
            f"2021).")


GAP_AUDIT = ("**Gap audit.** What was searched for and not found, source by source, with what has not been searched "
             "yet: `docs/gap_audit_2026-11-28.md` in the data repository. The storm coverage inventory and the candidate "
             "hazard datasets are in `docs/STORM_COVERAGE.md`.\n")
