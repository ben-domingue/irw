#!/usr/bin/env python3
"""Records for the 2026-12-16e item text pass over the 2026-12-16b lane (run once, from the repo root).

Writes: instrument_rights_register.csv rows (appended, skipped when the family is already there),
automated_finding/itemtext_hold_2026-12-16.csv, mapping_verification.csv rows for the shipped tables (replacing any
earlier row for the same table), and the existing itemtext_provenance.csv rows rewritten in place byte-wise (each
line keeps its own CRLF/LF ending; uploaded stays blank).
"""
import csv
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GEN = "automated_finding/itemtext_verification/make_itemtext_2026-12-16e.py"
DATE = "2026-12-16"
BATCH = "repos_leads_2026-12-16e"
HELD = "Dropbox data/itemtext/"


def q(fields):
    s = io.StringIO()
    csv.writer(s, quoting=csv.QUOTE_ALL, lineterminator="").writerow(fields)
    return s.getvalue()


# --------------------------------------------------------------------------- per-deposit facts
DEP = {
    "bauwens_2022": dict(ref="ScaleConstruction_B_Raw.sav / Study2_DLI_raw.sav / Study3_DLI_raw.sav SPSS variable "
                         "labels, Zenodo 10.5281/zenodo.7153449 (CC BY 4.0)",
                         map="item_text = the SPSS variable label of the table's own item code (study 1's label; "
                         "study 2/3 items were matched to study 1 codes by label text when the table was built), "
                         "with the label's block prefix ('Networked -', 'Technostressors -', the 'Please indicate...' "
                         "lead) moved to subscale/section_prompt; 1-7 value labels from the files.",
                         lang="English administration (Prolific employees, English Qualtrics labels)."),
    "hartmann_2026_bev": dict(ref="26 BEV health claims.sav SPSS variable and value labels, Zenodo "
                              "10.5281/zenodo.22035301 (CC BY 4.0)",
                              map="item_text = the SPSS variable label of the item's own code; option_text = its "
                              "value labels with the leading number dropped; unlabelled midpoints ('2', '3', '4') "
                              "left NA.", lang="English administration (US sample)."),
    "zhang_2019_ai": dict(ref="YALE0065_CODEBOOK.pdf (variable descriptions) + Appendix B topline questionnaire in "
                          "ai_public_opinion_us_2018_report_dataverse.Rmd, Dataverse 10.7910/DVN/SGFRYA (CC0 1.0)",
                          map="Each Q*_k is pinned to its risk / actor / challenge / issue by the codebook's own "
                          "description of that variable (Q1_risks_k, Q6_org_k, Q7_org_k, Q8_challenge_k, Q14_issue_k "
                          "checked against the list position, asserted in the generator); the wording is the "
                          "report's topline questionnaire, which prints the survey text as shown. Answer choices "
                          "without the report's numeric codings. Challenge 5 is 'Make autonomous vehicles safe' in "
                          "the codebook, 'Make sure autonomous vehicles are safe' in the report (report kept).",
                          lang="English administration (YouGov US panel)."),
    "sarker_2025": dict(ref="Qualtrics export's question-text row, Zenodo 10.5281/zenodo.17764567 (CC BY 4.0)",
                        map="item_text = the export's question-text cell for the item's own column (the text after "
                        "the battery lead, which goes to section_prompt); options = the export's choice text, as "
                        "the table was coded from it.", lang="English administration (US hotel guests)."),
    "weil_2023": dict(ref="Scientific Literacy Covid Risk Data.xlsx header rows, Zenodo 10.5281/zenodo.7806601 "
                      "(CC BY 4.0)",
                      map="item codes are column positions within each section (k01-k15, v01-v15, r01-r05), as the "
                      "table was built; item_text = the second header row of that column after the battery lead. "
                      "The deposit carries no anchor labels (agreement codes 6-10 recoded 1-5), so option_text is "
                      "NA; the risk items are 0-100 sliders, every observed value listed unlabelled.",
                      lang="English administration (US adults)."),
    "li_2025_hanfu": dict(ref="pone.0337228.s003.xlsx column headers = Table 9 of Li, Ding, Wu & Ye (2025) PLOS ONE "
                          "10.1371/journal.pone.0337228 (CC BY 4.0)",
                          map="item codes were assigned in column order when the table was built; item_text = that "
                          "column's header, identical to Table 9's statement (CI/PQ/MS/CD/WA/SME/PI). 7-point "
                          "strongly disagree-strongly agree per the paper; midpoints NA.",
                          lang="Deposited and published in English; respondents are Chinese consumers and the paper "
                          "does not say which language the online questionnaire used."),
    "dewara_2026": dict(ref="Operationalization Table of Variables.pdf, Zenodo 10.5281/zenodo.20513791 (CC BY 4.0)",
                        map="paper_order: the data's BS1-6 / BP1-6 / GI1-6 / CA1-6 are taken as the 1st-6th statements "
                        "printed under business strategy / performance / green innovation / competitive advantage "
                        "(block from the code prefix; order within the block is the printed order); dimension in "
                        "subscale; anchors not given, option_text NA.",
                        lang="Deposited in English; the deposit does not say which language was administered."),
    "alqerem_2025": dict(ref="train - Copy.sav SPSS variable and value labels, Zenodo 10.5281/zenodo.16206724 "
                         "(CC BY 4.0)",
                         map="item_text = the SPSS variable label of the item's own code (trailing reverse-marker * "
                         "dropped); option_text = that item's value labels, so v4/v5 read 1 = I strongly agree as "
                         "stored.", lang="Labels are English; the sample is adults with asthma in Jordan and the "
                         "deposit does not say which language was administered."),
}
OWN = {"bauwens_2022": "BAUWENS-2022-OWN", "hartmann_2026_bev": "HARTMANN-2026-BEV-OWN",
       "zhang_2019_ai": "ZHANG-DAFOE-2019-OWN", "sarker_2025": "SARKER-2025-OWN", "weil_2023": "WEIL-2023-OWN",
       "li_2025_hanfu": "LI-2025-HANFU-OWN", "dewara_2026": "DEWARA-2026-OWN", "alqerem_2025": "ALQEREM-2025-OWN"}
INSTR = {"bauwens_2022": "Digital Leadership Inventory item pool (Bauwens 2022) / study-3 recycling statements",
         "hartmann_2026_bev": "study-authored BEV health-claims survey items, Hartmann (2026)",
         "zhang_2019_ai": "Zhang & Dafoe (2019) AI attitudes survey, topline questionnaire",
         "sarker_2025": "study-authored hotel-wellness / protection-motivation statements, Sarker (2025)",
         "weil_2023": "study-authored vaccine-hesitancy statements and COVID-19 risk sliders, Weil et al. (2023)",
         "li_2025_hanfu": "study-developed modern-Hanfu purchase-intention evaluation scale, Li et al. (2025) Table 9",
         "dewara_2026": "study-authored SME green-innovation statements, Dewara (2026)",
         "alqerem_2025": "study-authored vaccination attitude statements, Al-Qerem (2025)"}

SHIP = {  # table: deposit
    **{f"bauwens_2022_dli_{n}": "bauwens_2022" for n in ["networked", "open", "participative", "adaptive_agility",
                                                         "proactive_agility", "leader_trust", "digital_skills",
                                                         "adaptation"]},
    "bauwens_2022_s3_recycling": "bauwens_2022",
    **{f"hartmann_2026_bev_{n}": "hartmann_2026_bev" for n in ["climate_concern", "air_pollution_concern", "intention",
                                                               "barriers", "health_orientation"]},
    **{f"zhang_2019_ai_{n}": "zhang_2019_ai" for n in ["risk_likelihood", "risk_impact", "conf_develop", "conf_manage",
                                                       "challenge_us", "challenge_world", "challenge_importance",
                                                       "us_china_coop"]},
    **{f"sarker_2025_{n}": "sarker_2025" for n in ["protection_motivation", "imp_room_wellness",
                                                   "imp_wellness_facilities", "imp_health_safety",
                                                   "wellness_stay_intention", "willingness_to_pay", "word_of_mouth"]},
    "weil_2023_vaccine_hesitancy": "weil_2023", "weil_2023_covid_risk": "weil_2023",
    **{f"li_2025_hanfu_{n}": "li_2025_hanfu" for n in ["culture", "product_quality", "customer_service", "cocreation",
                                                       "page_design", "social_media"]},
    **{f"dewara_2026_{n}": "dewara_2026" for n in ["business_strategy", "business_performance", "green_innovation",
                                                   "competitive_advantage"]},
    "alqerem_2025_vaccine_attitudes": "alqerem_2025",
}
# table: (deposit, items, instrument, rights reason)
TS_C = "Technostress creators (Tarafdar, Tu, Ragu-Nathan & Ragu-Nathan 2007, J Manag Inf Syst 24(1):301-328)"
TS_I = "Technostress inhibitors (Ragu-Nathan, Tarafdar, Ragu-Nathan & Tu 2008, Inf Syst Res 19(4):417-433)"
SILENT = "no grant located; silence on a named or adapted instrument holds (2026-10-15)"
HOLD = {
    "bauwens_2022_s3_e_leadership": ("bauwens_2022", 12, "E-leadership competencies (Roman, Van Wart, Wang, Liu, Kim "
                                     "& McCarthy 2019, Public Administration Review)", SILENT),
    "bauwens_2022_s3_leader_effectiveness": ("bauwens_2022", 4, "Leader effectiveness items administered with the "
                                             "MLQ-style laissez-faire block (source not established)",
                                             "block presented with MLQ laissez-faire items; source not established; "
                                             + SILENT),
    "bauwens_2022_s3_laissez_faire": ("bauwens_2022", 3, "Laissez-faire leadership, MLQ (Bass & Avolio; Mind Garden) "
                                      "paraphrases", "MLQ items are Mind Garden licensed; " + SILENT),
    "bauwens_2022_s3_engagement": ("bauwens_2022", 3, "Utrecht Work Engagement Scale, UWES-3",
                                   "register row UWES = block"),
    "bauwens_2022_s3_exhaustion": ("bauwens_2022", 3, "Maslach Burnout Inventory - General Survey, exhaustion items",
                                   "register row MBI-GS = block (Mind Garden)"),
    "bauwens_2022_s3_tech_usefulness": ("bauwens_2022", 4, "TAM perceived usefulness (Davis 1989), adapted",
                                        "TAM batteries hold in the register; " + SILENT),
    "bauwens_2022_s3_tech_ease_of_use": ("bauwens_2022", 4, "TAM perceived ease of use (Davis 1989), adapted",
                                         "TAM batteries hold in the register; " + SILENT),
    "bauwens_2022_s3_techno_overload": ("bauwens_2022", 5, TS_C + ": techno-overload", SILENT),
    "bauwens_2022_s3_techno_invasion": ("bauwens_2022", 4, TS_C + ": techno-invasion", SILENT),
    "bauwens_2022_s3_techno_complexity": ("bauwens_2022", 5, TS_C + ": techno-complexity", SILENT),
    "bauwens_2022_s3_techno_insecurity": ("bauwens_2022", 5, TS_C + ": techno-insecurity", SILENT),
    "bauwens_2022_s3_techno_uncertainty": ("bauwens_2022", 4, TS_C + ": techno-uncertainty", SILENT),
    "bauwens_2022_s3_inhib_literacy": ("bauwens_2022", 5, TS_I + ": literacy facilitation", SILENT),
    "bauwens_2022_s3_inhib_tech_support": ("bauwens_2022", 4, TS_I + ": technical support provision", SILENT),
    "bauwens_2022_s3_inhib_involvement": ("bauwens_2022", 4, TS_I + ": involvement facilitation", SILENT),
    "sarker_2025_grit": ("sarker_2025", 8, "Short Grit Scale (Grit-S), Duckworth & Quinn (2009)",
                         "register row GRIT (Grit-S) = block"),
    "sarker_2025_resilience": ("sarker_2025", 10, "Connor-Davidson Resilience Scale, 10-item (CD-RISC-10)",
                               "register row CD-RISC = block"),
    "weil_2023_science_knowledge": ("weil_2023", 15, "Oxford scale of scientific literacy knowledge items (Durant, "
                                    "Evans & Thomas 1989; Miller 1998)", "register row 'Oxford scale of scientific "
                                    "literacy' = hold"),
    "li_2025_hanfu_purchase_intention": ("li_2025_hanfu", 3, "Purchase-intention items the paper says it took "
                                         "directly from published scales (refs 83-85)", SILENT),
    "alqerem_2025_vl_functional": ("alqerem_2025", 5, "HLVa-IT vaccine literacy scale (Biasio et al.), functional "
                                   "items", SILENT),
    "alqerem_2025_vl_interactive": ("alqerem_2025", 9, "HLVa-IT vaccine literacy scale (Biasio et al.), "
                                    "interactive-critical items", SILENT),
}
NOT_SHIPPED = {
    "kriner_2021_vaccine_beliefs": "NOT SHIPPED 2026-12-16e. The wording is only partly recoverable: the original "
    "Stata file (Dataverse file 5655742, ?format=original, cp1252) carries the stems as variable labels cut at 80 "
    "characters, so COR1B ('...are important for children to') and the shared question text ('Please indicate whet...') "
    "are truncated. COR1A-C are the three Vaccine Confidence Index statements (safe / important for children / "
    "effective) rephrased for the Pfizer and Moderna vaccines; value labels 1 = Strongly agree ... 7 = Strongly "
    "disagree. Full text needs NORC's AmeriSpeak questionnaire, not in the deposit; the paper (Vaccine 2022, "
    "PMC8888038) paraphrases.",
    "kriner_2021_mandate_venues": "NOT SHIPPED 2026-12-16e. The venue labels (School, Work, Government offices (e.g., "
    "Department of Motor Vehicles, libraries), Church, Restaurants, Movie theaters, Sporting events) and value labels "
    "(1 = Much less likely ... 7 = Much more likely) are in the original Stata file (Dataverse file 5655742, "
    "?format=original), but the question text is cut at 80 characters ('To what extent would a COVID-19 vaccine "
    "mandate make you more or less l...'); the paper (Vaccine 2022, PMC8888038) paraphrases. Needs NORC's "
    "questionnaire.",
}
AMELIA = ("NOT SHIPPED 2026-12-16e. The deposit has no item wording: Data Requirement.xlsx row 1 names the six "
          "constructs (Indonesian) and row 2 holds only the codes (X1.1 ...); 31 Dimension Data.xlsx Item_Dimension_Map "
          "maps codes to dimensions, not to statements. The questionnaire is not deposited and no article was located.")
for n in ["ignatian_pedagogy", "teacher_spirituality", "training_needs", "school_culture", "work_motivation",
          "interpersonal_skills"]:
    NOT_SHIPPED[f"amelia_2026_{n}"] = AMELIA

DAC = ("NOT SHIPPED 2026-12-16e. The deposit (Qualtrics workbook, sheet hybrid_changed) holds codes only and no "
       "article was located. Every battery is a published instrument: DASS-21 stress/anxiety (register DASS = ship, but "
       "which DASS-21 item each DASS1-7 / DASA1-7 column is cannot be established: no labels, no paper, no per-item "
       "statistics); SWLS (register SWLS = block); Brief Resilience Scale (register BRS = hold); Carlson, Kacmar & "
       "Williams (2000) work-family conflict (no grant located, would hold); Tarafdar et al. (2007) technostress "
       "creators (register TECHNOSTRESS-CREATORS = hold).")
for n in ["dass_anxiety", "dass_stress", "resilience", "swls", "techno_complexity", "techno_insecurity",
          "techno_invasion", "techno_overload", "techno_uncertainty", "wfc_behaviour", "wfc_strain", "wfc_time"]:
    NOT_SHIPPED[f"dacorte_2025_{n}"] = DAC
LV = ("NOT SHIPPED 2026-12-16e. The deposit holds codes only and the four scales are published instruments: LSS = "
      "Satisfaction With Life Scale (register SWLS = block); Heartland Forgiveness Scale (register HFS = block); Dual "
      "Filial Piety Scale (Yeh & Bedford 2003; no grant located, would hold); GQ-6 (register GQ-6 = ship) but the "
      "administered language of the Chinese and Muslim student samples is not stated and items 3 and 6 arrive "
      "already reversed, so the canonical English cannot be tied to what was answered.")
for n in ["filial_piety_dfps", "forgiveness_hfs", "gratitude_gq6", "life_satisfaction"]:
    NOT_SHIPPED[f"lv_2021_{n}"] = LV
NOT_SHIPPED["song_2018_nk_health_literacy"] = (
    "HELD, NOT SHIPPED 2026-12-16 (not extracted). instrument: short form of the Korean Health Literacy Scale, 12 "
    "items (5 health-term cloze items + 7 comprehension/numeracy items), as used by Song et al. (2018); rights: a "
    "named third-party instrument printed in the article's CC BY supplement, no grant from its originators located; "
    "silence on a named instrument holds (2026-10-15), register row KHLS written 2026-12-16. Where it is: PLOS ONE "
    "10.1371/journal.pone.0195964 S2 File (English rendering of the item sheets, incl. the care-guide, schedule and "
    "prescription stimuli) and S1 File (item names). Mapping would be clean: I_1_1 = term item 1, I_2_1_1-I_2_4_1 = "
    "terms 2-1 to 2-4, I_3_1-I_9_1 = comprehension/numeracy 1-7.")

# --------------------------------------------------------------------------- 1. register
REG = ROOT / "itemtext/instrument_rights_register.csv"
have = {r["family"] for r in csv.DictReader(open(REG, encoding="utf-8", newline=""))}
RULE = f"{DATE} repos leads 2026-12-16e (automated_finding Step 3.5)"


def ship_row(dep, fam, inst, why, url, tables):
    return [inst, fam, "ship", f"{RULE}: {why}", "", url, "", DATE, "", "",
            "Tables: " + ", ".join(tables) + ". match_* left empty on purpose so the row cannot sweep."]


def tables_of(dep):
    return [t for t, d in SHIP.items() if d == dep]


new = [
    ship_row("bauwens_2022", "BAUWENS-2022-OWN", "Digital Leadership Inventory (DLI) item pool, Bauwens (2022) "
             "validation studies 1-3, and the study-3 recycling statements",
             "the depositor's own inventory under construction, deposited under CC BY 4.0; four DLI stems searched "
             "verbatim (networked, participative, trust, adaptation), no published source",
             "https://zenodo.org/records/7153449", tables_of("bauwens_2022")),
    ship_row("hartmann_2026_bev", "HARTMANN-2026-BEV-OWN", "BEV health-claims survey items (climate and air-pollution "
             "concern, EV intention, barriers, health orientation), Hartmann (2026)",
             "study-authored items deposited under CC BY 4.0; health-orientation stems searched verbatim, no "
             "published source", "https://zenodo.org/records/22035301", tables_of("hartmann_2026_bev")),
    ship_row("zhang_2019_ai", "ZHANG-DAFOE-2019-OWN", "Artificial Intelligence: American Attitudes and Trends survey "
             "questionnaire, Zhang & Dafoe (2019), Center for the Governance of AI",
             "the authors' own questionnaire, printed as Appendix B of the report, replication deposit CC0 1.0",
             "https://doi.org/10.7910/DVN/SGFRYA", tables_of("zhang_2019_ai")),
    ship_row("sarker_2025", "SARKER-2025-OWN", "Hotel wellness / COVID protection-motivation statements, Sarker (2025) "
             "Ohio University survey", "study-authored statements deposited under CC BY 4.0 (the Grit-S and "
             "CD-RISC-10 blocks of the same survey are held separately)", "https://zenodo.org/records/17764567",
             tables_of("sarker_2025")),
    ship_row("weil_2023", "WEIL-2023-OWN", "Vaccine-hesitancy statements (15) and COVID-19 risk sliders (5), Weil, "
             "McHugh & Castellani (2023)", "deposited under CC BY 4.0; two vaccine-hesitancy stems searched verbatim "
             "('Vaccines are a way for pharmaceutical companies to extort money from people', 'We are being told that "
             "vaccines are useful, but in reality they are used against people'), no published source; the Oxford "
             "knowledge items of the same survey are held", "https://zenodo.org/records/7806601",
             tables_of("weil_2023")),
    ship_row("li_2025_hanfu", "LI-2025-HANFU-OWN", "Consumer purchase intention evaluation scale for modern Hanfu, six "
             "study-developed dimensions (19 statements), Li, Ding, Wu & Ye (2025) PLOS ONE Table 9",
             "statements developed by the authors from review coding and focus groups, published CC BY 4.0 (the PI "
             "dimension, taken from cited scales, is held)", "https://doi.org/10.1371/journal.pone.0337228",
             tables_of("li_2025_hanfu")),
    ship_row("dewara_2026", "DEWARA-2026-OWN", "SME business strategy / performance / green innovation / competitive "
             "advantage statements, Dewara (2026), Operationalization Table of Variables",
             "study-authored statements (dimensions cite frameworks, not item sources) deposited under CC BY 4.0; "
             "stem searched verbatim, no published source", "https://zenodo.org/records/20513791",
             tables_of("dewara_2026")),
    ship_row("alqerem_2025", "ALQEREM-2025-OWN", "Attitudes to vaccination among adults with asthma, 6 statements, "
             "Al-Qerem (2025)", "study-authored statements deposited under CC BY 4.0 (the HLVa-IT literacy items "
             "of the same file are held)", "https://zenodo.org/records/16206724", tables_of("alqerem_2025")),
]


def hold_row(inst, fam, why, url, mtext, tables):
    return [inst, fam, "hold", f"{RULE}: {why}", "", url, "", DATE, mtext, "", "Tables: " + ", ".join(tables)]


new += [
    hold_row("Health Literacy about Vaccination of adults in Italian (HLVa-IT), Biasio et al. (2017/2018), functional "
             "and interactive-critical items, incl. adaptations", "HLVA", "named third-party instrument, " + SILENT,
             "https://doi.org/10.1080/21645515.2017.1376143",
             "did you find words you didn’t know|have you consulted more than one source of information|have you "
             "considered the credibility of the sources|did you check whether the information was correct",
             ["alqerem_2025_vl_functional", "alqerem_2025_vl_interactive"]),
    hold_row("E-leadership competencies scale, Roman, Van Wart, Wang, Liu, Kim & McCarthy (2019), Public "
             "Administration Review 79(6):853-866", "E-LEADERSHIP-ROMAN", "named third-party instrument, " + SILENT,
             "https://doi.org/10.1111/puar.12980",
             "uses a rich variety of virtual communication methods|can hold teams that work in a virtual mode "
             "accountable|is aware and active in terms of cyber-security efforts", ["bauwens_2022_s3_e_leadership"]),
    hold_row(TS_C, "TECHNOSTRESS-CREATORS", "named third-party instrument, " + SILENT,
             "https://doi.org/10.2753/MIS0742-1222240109",
             "i am forced by this technology to work much faster|i spend less time with my family due to this "
             "technology|i feel constant threat to my job security due to new technologies",
             [t for t in HOLD if t.startswith("bauwens_2022_s3_techno_")]),
    hold_row(TS_I, "TECHNOSTRESS-INHIBITORS", "named third-party instrument, " + SILENT,
             "https://doi.org/10.1287/isre.1070.0165",
             "help desk is well staffed by knowledgeable individuals|employees are encouraged to try out new "
             "technologies|emphasizes teamwork in dealing with new technology-related problems",
             [t for t in HOLD if t.startswith("bauwens_2022_s3_inhib_")]),
    hold_row("Leader effectiveness + MLQ-style laissez-faire block, as administered by Bauwens (2022) study 3",
             "BAUWENS-2022-LEF-LAF", "laissez-faire items paraphrase the MLQ (Mind Garden); the effectiveness items' "
             "source is not established (one stem searched verbatim, no match); " + SILENT, "",
             "no one could perform my supervisor’s job better|my supervisor delays the answers to urgent questions",
             ["bauwens_2022_s3_leader_effectiveness", "bauwens_2022_s3_laissez_faire"]),
    hold_row("TAM perceived usefulness and ease of use (Davis 1989), adapted to work technology, as administered by "
             "Bauwens (2022) study 3", "TAM-BAUWENS-2022", "TAM batteries hold in the register; " + SILENT,
             "https://doi.org/10.2307/249008",
             "using technology in my job increases my productivity|interacting with technology at work does not "
             "require a lot of my mental effort",
             ["bauwens_2022_s3_tech_usefulness", "bauwens_2022_s3_tech_ease_of_use"]),
    hold_row("Purchase-intention items taken from published scales (Li, Ding, Wu & Ye 2025 PLOS ONE refs 83-85)",
             "LI-2025-HANFU-PI", "the paper says the PI dimension directly referenced mature scales from the "
             "literature; adapted third-party items, " + SILENT, "https://doi.org/10.1371/journal.pone.0337228",
             "i plan to spend more on modern hanfu rather than conventional clothing",
             ["li_2025_hanfu_purchase_intention"]),
]
new.append(hold_row("Korean Health Literacy Scale (KHLS), 12-item short form as used by Song et al. (2018) PLOS ONE "
                    "e0195964 (S1/S2 Files)", "KHLS", "named third-party instrument printed in a CC BY supplement; "
                    "no grant from its originators located; " + SILENT, "https://doi.org/10.1371/journal.pone.0195964",
                    "", ["song_2018_nk_health_literacy"]))
add = [r for r in new if r[1] not in have]
if add:
    with open(REG, "a", encoding="utf-8", newline="") as f:
        for r in add:
            f.write(q(r) + "\n")
print("register rows added:", len(add))

# --------------------------------------------------------------------------- 2. hold list
with open(ROOT / f"automated_finding/itemtext_hold_{DATE}.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["table", "items", "instrument", "rights_basis_recorded", "recommendation", "reason"])
    for t, (dep, n, inst, why) in HOLD.items():
        w.writerow([t, n, inst, "none", "HOLD", f"{why}. Register row written {DATE}. File at {HELD}{t}__items.csv."])

# --------------------------------------------------------------------------- 3. mapping_verification
MV = ROOT / "itemtext/mapping_verification.csv"
lines = MV.read_bytes().decode("utf-8").splitlines(keepends=True)
keep = [l for l in lines if not re.match(r'^"?(' + "|".join(SHIP) + r')"?,', l)]
with open(MV, "w", encoding="utf-8", newline="") as f:
    f.writelines(keep)
    for t, dep in SHIP.items():
        if dep == "dewara_2026":
            row = [t, BATCH, "paper_order", "", "none (no article, no per-item statistics)", "NO_ROUTE",
                   "Block membership is the data's own code prefix (Respondents Data.xlsx headers BS1-6, BP1-6, GI1-6, "
                   "CA1-6, asserted) and matches the PDF's four variables of six statements; order within a block is "
                   "the printed order. No article was located and the deposit has no per-item statistics, so nothing "
                   "distinguishes statement k from statement j within a block."]
        else:
            row = [t, BATCH, "data_labels", "", "none", "NOT_NEEDED",
                   f"item_text is looked up by the table's own item code in {DEP[dep]['ref'].split(',')[0]} "
                   f"({GEN}); no order inference."]
        f.write(q(row) + "\n")

# --------------------------------------------------------------------------- 4. provenance, in place
PV = ROOT / "automated_finding/itemtext_provenance.csv"
raw = PV.read_bytes()
out, done = [], set()
for line in raw.splitlines(keepends=True):
    body = line.rstrip(b"\r\n")
    end = line[len(body):]
    m = re.match(rb'^"([^"]+)",', body)
    t = m.group(1).decode() if m else None
    old = next(csv.reader([body.decode("utf-8")])) if t else None
    if t in SHIP:
        dep = SHIP[t]
        mb = "paper_order" if dep == "dewara_2026" else "data_labels"
        note = (f"instrument: {INSTR[dep]}; rights: study-authored under the deposit's licence, register row "
                f"{OWN[dep]} (ship). {DEP[dep]['map']} {DEP[dep]['lang']} Built by {GEN} {DATE}; see "
                f"mapping_verification.csv.")
        body = q([t, mb, "study_materials", DEP[dep]["ref"], note, "", ""]).encode("utf-8")
        done.add(t)
    elif t in HOLD:
        dep, n, inst, why = HOLD[t]
        note = (f"HELD, NOT SHIPPED {DATE}. instrument: {inst}; rights: {why}. Extracted from {DEP[dep]['ref']} by "
                f"{GEN}; file at {HELD}{t}__items.csv; listed in automated_finding/itemtext_hold_{DATE}.csv.")
        body = q([t, "data_labels", "study_materials", old[3], note, "", ""]).encode("utf-8")
        done.add(t)
    elif t in NOT_SHIPPED:
        body = q([t, old[1], old[2], old[3], NOT_SHIPPED[t], "", ""]).encode("utf-8")
        done.add(t)
    out.append(body + end)
missing = (set(SHIP) | set(HOLD) | set(NOT_SHIPPED)) - done
assert not missing, missing
PV.write_bytes(b"".join(out))
print("provenance rows rewritten:", len(done), "| ship", len(SHIP), "hold", len(HOLD), "not shipped",
      len(NOT_SHIPPED))
