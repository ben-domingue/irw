"""Item text for 38 tables of the leads pass 2026-12-27d.

Run from automated_finding/ after the data/ scripts: python3 -I itemtext_verification/make_itemtext_leads_2026_12_27d.py
Wording read from the raw files in runs/raw_cache where they hold it; the rest is typed from the source named at each block.
The wording is English in every source.
"""
import re
import site
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402
import pyreadstat  # noqa: E402

RAW = "runs/raw_cache/"


def one(x):
    return " ".join(str(x).split())


COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "instructions_translated", "section_prompt", "section_prompt_translated", "item_text", "item_text_translated", "correct_response", "option_text", "option_text_translated", "resp"]


def build(table, instrument, stems, options, language, instructions=None, english=None, options_en=None, instructions_en=None, prompt=None, prompt_en=None, section=None):
    """stems {item: wording}; options {resp: label} or a function of the item; english/options_en go to the _translated columns."""
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(stems), (table, set(r["item"]) ^ set(stems))
    rows = []
    for i, text in stems.items():
        opt = options(i) if callable(options) else options
        seen = set(r.loc[r["item"] == i, "resp"])
        opt = opt or {v: None for v in seen}
        assert seen <= set(opt), (table, i, seen - set(opt))
        for v in sorted(opt):
            rows.append({"table": table, "section_id": f"{table}_{section(i) if section else 1}", "item": i, "instrument": instrument, "language": language, "instructions": instructions,
                         "instructions_translated": instructions_en, "section_prompt": prompt(i) if callable(prompt) else prompt, "section_prompt_translated": prompt_en, "item_text": text, "item_text_translated": (english or {}).get(i), "option_text": opt[v], "option_text_translated": (options_en(i) if callable(options_en) else options_en or {}).get(v), "resp": v})
    out = pd.DataFrame(rows, columns=COLS)
    drop = [c for c in COLS if c.endswith("_translated") and out[c].isna().all()] + ([] if language else ["language"])
    out.drop(columns=drop).to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(stems), "items")


NOYES = {0: "No", 1: "Yes"}
AGREE = {1: "Strongly disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly agree"}

# Ridenhour et al. (2022): questionnaire in README.txt; the number after each line is the column (2_1 = Q2_1)
OWN = "Survey on COVID-19 in rural states (Ridenhour et al. 2022)"
P = "ridenhour_2022_covid_"


def q(k, texts):
    return {f"Q{k}_{i}": t for i, t in enumerate(texts, 1)}


ACT = ["Gather indoors with close friends or family who do not live in your home", "Gather indoors with a large group of 20-30 friends or co-workers", "Eat inside at a restaurant", "Attend indoor church or faith services", "Go shopping in your town",
       "Go to an appointment for half an hour or longer (e.g. haircut, dental cleaning)", "Participate in community activities or events like sports, fairs, and festivals, or let your kids do so"]
MASK = ACT + ["Wear a face mask in public"]
build(P + "worry", OWN, q(2, ["Yourself", "Your family", "Others in your community"]), {1: "Not worried at all", 2: "Slightly worried", 3: "Moderately worried", 4: "Very worried"}, "English", "How worried are you about each of the following for getting sick with COVID-19?")
build(P + "threat", OWN, q(3, ["Your personal health", "Your personal financial situation", "Your local education system", "The economy of your community", "The health of your community", "The health of the US population as a whole", "The US economy"]),
      {1: "Not a threat", 2: "Minor threat", 3: "Major threat"}, "English", "How much of a threat do you believe the COVID-19 pandemic is for each of the following?")
build(P + "activities_before", OWN, q(4, ACT), {1: "Never", 2: "Occasionally", 3: "Often", 4: "Very often"}, "English", "Think about the 12 months PRIOR to when you first heard about COVID-19. How often did you engage in the below activities during that pre-COVID period?")
build(P + "activities_now", OWN, q(5, MASK), NOYES, "English", "Think about your COVID-19 situation right now. Given this situation, which of the following activities do you engage in currently?")
CASES = {"6": "Suppose that new cases of COVID-19 are increasing in your state but no new cases are reported in your community.", "7": "Suppose that new cases of COVID-19 are increasing in your community but no cases were reported among people you are around regularly.",
         "8": "Suppose that new cases of COVID-19 are increasing in your community and there were multiple cases reported among people you are around regularly."}
build(P + "activities_comfort", OWN, {**q(6, MASK), **q(7, MASK), **q(8, MASK)}, NOYES, "English", prompt=lambda i: CASES[i[1]] + " Which of the following activities would you feel comfortable doing?", section=lambda i: int(i[1]) - 5)
SITUATION = {"1": "new cases of COVID-19 are increasing in your state, but there are no new cases in your community.", "2": "new cases of COVID-19 are increasing in your community, but there are no cases among people you interact with regularly.",
             "3": "new cases of COVID-19 are increasing in your community AND there are multiple cases among people you interact with regularly."}
SOCIAL = {"9": "Suppose your town has no mask-wearing requirement. You go to a store. Would you wear a mask if...", "10": 'Suppose a friend is having an indoor gathering. Would you decline (or say "no") to an invitation to this gathering if...',
          "11": 'Suppose a close relative is having an indoor birthday party of your family and close friends. Would you decline (or say "no") to an invitation to this party if...'}
WEAR = {1: "No other customer wears a mask", 2: "Some customers (1 in 4) wear a mask", 3: "Half of the customers (2 in 4) wear a mask", 4: "Most customers (3 in 4) wear a mask", 5: "Every customer wears a mask", 6: "I would NOT wear a mask even if all customers wear a mask"}
DECLINE = {1: "No one else declined", 2: "Some guests (1 in 4) declined", 3: "Half of the guests (2 in 4) declined", 4: "Most guests (3 in 4) declined", 5: "All guests declined", 6: "I would ACCEPT the invitation even if everyone else declined"}
build(P + "social_influence", OWN, {f"QSI{s}__{k}": t for s in "123" for k, t in SOCIAL.items()}, lambda i: WEAR if i.endswith("__9") else DECLINE, "English",
      prompt=lambda i: "You are about to be asked 3 questions about activities in daily life. To answer these questions, suppose that " + SITUATION[i[3]], section=lambda i: int(i[3]))
build(P + "symptom_response", OWN, q(19, ["Isolate at home for at least 10 days", "Isolate at home until the symptoms improve", "Try to get tested for COVID-19", "Go to work", "Continue seeing friends and family"]), NOYES, "English",
      "If you were to develop mild symptoms of a respiratory infection this week (e.g. cough or fever or shortness of breath), would you...")
build(P + "contact_tracing", OWN, q(21, ["Self-isolate at home for 10 days", "Get tested for the virus if you develop symptoms", "Get tested for the virus even if you do not develop symptoms", "Share with the contact tracer the names of people you have been in close contact with recently"]),
      {1: "Very Unlikely", 2: "Unlikely", 3: "Likely", 4: "Very Likely"}, "English",
      "Contact tracing is the idea that when someone tests positive for COVID-19, the people they have come in close contact with should be notified and tested. If a contact tracer called you because you may have been exposed, how likely are you to follow each of the recommendations below?")
build(P + "informed", OWN, q(24, ["Symptoms of COVID-19", "How to avoid getting COVID-19", "How to get tested for COVID-19", "Steps to take if someone in your household gets COVID-19"]), {1: "Very informed", 2: "Somewhat informed", 3: "Not at all informed"}, "English", "Indicate how informed you feel about the following.")
MUCH = {2: "A little bit", 3: "Some", 4: "A lot"}
build(P + "trust_sources", OWN, q(26, ["Governor of your state", "State/local public health officials", "Mayor or county commissioner", "Faith leaders", "A doctor or health care provider", "The Centers for Disease Control and Prevention (CDC)", "The World Health Organization (WHO)",
                                       "University researchers (e.g. epidemiologists)", "The Trump Administration"]), {1: "Not at all", **MUCH}, "English", "How much do you trust the following individuals/groups to provide you with accurate information about COVID-19?")
build(P + "media_use", OWN, q(27, ["Mainstream Media (Associated Press, New York Times, Wall Street Journal, USA Today, or Washington Post)", "Conservative Media (Fox News, Rush Limbaugh, Breitbart News, One America News, or The Drudge Report)", "Mainstream Broadcast Media (ABC News, CBS News, NBC News, Univision)",
                                   "Liberal Media (MSNBC, Vox, Vice, or Huffington Post)", "Online News Aggregators (Google News or Yahoo News)", "Social Media (Facebook, Twitter, WhatsApp, or YouTube)", "The radio"]), {1: "None", **MUCH}, "English", "How much information do you get from the following sources?")

# Holt et al. (2022): README.md gives the question and the option of each variable
OWN = "Survey on My Health Record (Holt et al. 2022)"
HOLT = {"useful": ["Test results (lab work, blood work, x-rays or nuclear imaging results)", "Physician notes from my medical visit or about my medical condition in general", "Prescription medication history", "Immunisation history", "Personal information", "Billing history", "Other"],
        "benefits": ["Improved my care because my doctor had better information about my needs", "My medical history can be accessed at different healthcare services", "Convenience of having all my information in one place", "Saved me time", "Helped me make medical decisions", "Helped me keep track of my medications",
                     "Helped me make medical decisions about someone I care for", "Improved the care of a family member or friend"],
        "whyoptout": ["I do not trust that all health professionals will treat me with respect and care if they can access my personal health data", "I am not confident the government will protect my data privacy adequately", "My data might be used for commercial purposes",
                      "My data might be used for research without my consent", "My data might be shared between government agencies without my consent", "My medical information might be hacked or leaked", "My data might be used by the government in ways that disadvantage me",
                      "My doctor told me I should opt out", "Another person or organisation told me to opt out"]}
for key, name, question in (("useful", "useful", "What types of information in My Health Record are useful to you? (select all that apply)"), ("benefits", "benefits", "What are the benefits of having a My Health Record? (select all that apply)"),
                            ("whyoptout", "optout_reasons", "What are your reasons for opting out of or deleting your My Health Record? (select all that apply)")):
    build("holt_2022_mhr_" + name, OWN, {f"mhr_{key}_{i}": t for i, t in enumerate(HOLT[key], 1)}, NOYES, "English", question)

# Carreira et al. (2021): READ ME; the Portuguese wording is not in the deposit
BAD = {0: "Very Bad", 1: None, 2: None, 3: None, 4: "Very Good"}
SA = {0: "Strongly Disagree", 1: None, 2: None, 3: None, 4: "Strongly Agree"}
build("carreira_2021_physician_clothing", "Statements on medical clothing (Carreira et al. 2021)", {"clothing_1": "The regular clothes worn by the physician make the environment more relaxed compared to the white coat.", "clothing_2": "It would be easier to communicate with a physician dressed in regular clothing.",
      "clothing_3": "The white coat is the only clothing acceptable to a physician."}, lambda i: BAD if i.endswith("1") else SA, "Portuguese")

# Jetten et al. (2016), study 4: variable labels
V = pyreadstat.read_sav(RAW + "jetten_2016_group_identity/study4.sav", metadataonly=True)[1]
build("jetten_2016_self_esteem", "Rosenberg Self-Esteem Scale", {f"self{i}": one(V.column_names_to_labels[f"self{i}"]) for i in range(1, 11)}, None, "English")

# Triplette (2023): first line under the headings; the item code is the position of the statement in its block
H = pd.read_csv(RAW + "triplette_2023_lung_screening/data.csv", header=None, dtype=str, nrows=2).iloc[1]
FOUR = {1: "Strongly Disagree", 2: "Somewhat Disagree", 3: "Somewhat Agree", 4: "Strongly Agree"}
for table, lead, first, n in (("triplette_2023_scan_understanding", "scan", 7, 11), ("triplette_2023_information_wishes", "info", 62, 8)):
    build(table, "Survey after lung cancer screening (Triplette 2023)", {f"{lead}{i + 1}": one(H[first + 4 * i]).split(" (choice=")[0] for i in range(n)}, FOUR, "English")

# Shitu et al. (2022): README; statement k is column k
HBM = "Health belief model questionnaire on COVID-19 (Shitu et al. 2022)"
SHITU = {("benefits", "BEN"): ["Keeping social distancing at least 1 meter can help me to prevent COVID-19 infection.", "Frequent hand washing for at least 20 seconds can save me from COVID-19 infection.", "Wearing a facemask when I go out can prevent me from COVID-19 infection.",
                               "Avoiding touching the eye, face and nose can benefit me to prevent COVID-19 infection.", "When I do preventive behaviors daily, I don\u2019t worry as much about developing COVID-19 infection.", "Doing preventive behaviors daily may decrease my chances of getting the COVID-19 infection."],
         ("barriers", "BAR"): ["It is difficult to wash hands regularly with soap and water.", "My poor economic status will preclude me from doing recommended preventive behaviors.", "It is difficult not to touch hands, mouth, nose, and eyes.", "For me, staying at home to prevent the disease is difficult.",
                               "I have limited knowledge about recommended preventive health behaviors.", "My poor economic status will preclude me from doing self-care behaviors.", "Doing preventive behaviors daily will interfere with my routine activities."],
         ("cues", "CA"): ["For me, TV and radio information about the disease has been helpful to follow the recommended preventive behaviors.", "Watching people like me die because of COVID-19 makes me do preventive behaviors.", "Posters and public health communication messages help me to engage in preventive behaviors."],
         ("behavior", "PHB"): ["I keep a distance of at least two meters from others.", "I place a tissue paper or bending elbow in front of my mouth and nose when coughing or sneezing.", "I don't shake hands with others and don't kiss them.", "I don't leave the house unless necessary.",
                               "I wash my hands regularly with soap and water for at least 20 seconds every hour.", "I do not touch my eyes, nose, and mouth by hand.", "I wash my hands with soap and water without touching anything after entering a home.", "I wear a facemask consistently whenever I go out to my home."]}
for (name, lead), texts in SHITU.items():
    build("shitu_2022_covid_" + name, HBM, {f"{lead}{i}": t for i, t in enumerate(texts, 1)}, None if lead == "PHB" else AGREE, None)

# Kruger & Segosapelo (2025): the second data file has the questions as headings in the same column order; answers from Instrument.docx
K = pd.read_excel("runs/raw_cache/kruger_2025_public_sector_ai/data.xlsx", nrows=0).columns
KT = pd.read_excel("runs/raw_cache/kruger_2025_public_sector_ai/questions.xlsx", nrows=0).columns
assert len(K) == len(KT) and all(K[i] == KT[i] for i in (0, 1, 2, 23, 25, 27, 29))
KQ = {c: one(t) for c, t in zip(K, KT)}
for table in ("kruger_2025_ai_attitudes", "kruger_2025_ai_management_support"):
    build(table, "Survey on artificial intelligence in the public service (Kruger & Segosapelo 2025)", {i: KQ[i] for i in pd.read_csv(f"irw_output/{table}.csv")["item"].unique()}, AGREE, "English")

# Gazu et al. (2025): labels in the first line under the headings, cut after the question; spelling after Supplementary Table S1
GAZU = {"signs": ("What are the signs of CL?", "K16", ["Fever with chills", "Plaque", "Skin rash", "Pus containing", "Papule"]), "body_parts": ("Which part of the body is most likely to be affected by CL?", "K17", ["Forehead", "Face", "Nose", "Hand", "Leg", "Ear", "More than one place"]),
        "breeding_places": ("Where do you think is the breeding place of the vector?", "K22", ["Dirty places", "Crevices in the house", "Thatched roof", "Damp and dark places", "Water ponds", "Garbage collection site", "Cattle sheds"]),
        "treatments": ("How can someone with CL be treated?", "P37", ["Herbal remedies", "Home rest without medicine", "Praying", "Specific drugs given by health centre", "Vaccination", "Holy water"]),
        "prevention": ("What are the preventive/control measures against CL?", "P39", ["Using insecticides", "Early diagnosis and treatments", "Using covered clothes", "Use of bed nets", "Use of insect repellents", "Reduce outdoor activities", "Avoiding contact with animals", "Cleanliness", "Covering of the ulcers", None, None, "Herbal medicine"])}
for name, (question, lead, texts) in GAZU.items():
    build("gazu_2025_leishmaniasis_" + name, "Questionnaire on cutaneous leishmaniasis (Gazu et al. 2025)", {f"{lead}.{i}": t for i, t in enumerate(texts, 1) if t}, NOYES, None, question)

# Bhatti et al. (2025): README.md
build("bhatti_2025_field_course_confidence", "Self-efficacy survey for field courses (Bhatti et al. 2025)", {"Flora": "I am familiar with the flora, fauna, and ecosystems of California", "ExpDesign": "I have strong experimental design skills", "OralPres": "I have strong oral presentation skills",
      "FieldResearch": "I know how to conduct field research projects from start to finish", "CareerScience": "I am interested in pursuing a career in science", "GradDegree": "I plan to pursue a graduate degree"}, {**AGREE, 3: "Neither Agree Nor Disagree"}, "English")

# Antelman (2025): datadictionary.csv, short wording
build("antelman_2025_hiv_knowledge", "Questions on HIV (Antelman 2025)", {"i_know_u_u": "Taking ARVs can reduce transmission risk", "i_know_cd4": "Low CD4 is bad for health", "i_know_pmtct": "Pregnant woman can transmit HIV", "i_know_bf": "Breastfeeding can transmit HIV",
      "i_know_hivaids": "HIV transmission possible from someone looks healthy"}, {0: "incorrect", 1: "correct"}, None)

# Small et al. (2026): README.md
build("small_2026_ai_draft_challenges", "Survey on AI-generated draft replies (Small et al. 2026)", {"Economic_Constraints": "Economic/budget constraints", "Technology_Constraints": "Technology constraints", "IB_Workflow_Heterogeneity": "In Basket (IB) workflow heterogeneity",
      "User_Adoption_Attitudes": "User adoption and attitudes", "AI_Draft_Style": "AI draft style/tone", "AI_Draft_Quality": "AI draft quality", "Metrics_for_monitoring_draft_usage": "Availability of metrics for monitoring draft usage", "Expertise_limitations": "Staff expertise limitations",
      "Internal_Rules_Regulations": "Internal rules/regulations/governance", "External_Rules_Regulations": "External (federal/state) rules/regulations"}, {1: "not at all challenging", 2: None, 3: None, 4: None, 5: None, 6: None, 7: "extremely challenging"}, "English")

# Arthur et al. (2022): README.docx, questions 1-6 of the columns TF1-TF6 and sources 1-6 of trust_source1-6
OWN = "Survey after the Ebola epidemic in Liberia (Arthur et al. 2022)"
build("arthur_2022_ebola_knowledge", OWN, {f"TF{i}": t for i, t in enumerate(["A dead body can infect others.", "Ebola is caused by witchcraft", "Ebola originally came from wild animals", "Body fluids can contain Ebola", "Ebola can be carried by mosquitoes", "Ebola can be found in drinking water"], 1)}, NOYES, "English")
build("arthur_2022_ebola_trust_sources", OWN, {f"trust_source{i}": t for i, t in enumerate(["Radio", "Armed Forces Liberia", "Community health workers", "Community leader", "Other friends/contacts in the community", "Text messages"], 1)},
      {1: "Completely trust", 2: "Somewhat trust", 3: "Neither trust nor distrust", 4: "Somewhat distrust", 5: "Completely distrust"}, "English")

# Pritchard & Bliss-Moreau (2024): the adjectives of the data file; the item code is the adjective in lower case
ADJ = open("itemtext_verification/pritchard_2024_adjectives.txt").read().split("\n")
for table in ("pritchard_2024_macaque_general", "pritchard_2024_macaque_to_humans"):
    have = set(pd.read_csv(f"irw_output/{table}.csv")["item"])
    build(table, "Adjectives for the personality of macaques", {re.sub("[^a-z]+", "_", a.lower()): a for a in ADJ if re.sub("[^a-z]+", "_", a.lower()) in have}, None, "English")

# Frantz et al. (2024): metadata file, question and answers of each variable
OWN = "Questions on climate change after protection motivation theory (Frantz et al. 2024)"


def eight(noun, low):
    return {1: f"No {noun} at all", 2: f"Very {low} {noun}", 3: f"{low.capitalize()} {noun}", 4: f"Between {low} and moderate {noun}", 5: f"Moderate {noun}"}


IMPACT = {**eight("impact", "small"), 6: "Between moderate and large impact", 7: "Large impact", 8: "Very large impact"}
RISK = {**eight("risk", "low"), 6: "Between moderate and high risk", 7: "High risk", 8: "Very high risk"}
EASY = dict(enumerate(["Extremely hard", "Moderately hard", "Slightly hard", "Slightly easy", "Moderately easy", "Extremely easy"], 1))
EFFECT = dict(enumerate(["Extremely ineffective", "Moderately ineffective", "Slightly ineffective", "Slightly effective", "Moderately effective", "Extremely effective"], 1))
build("frantz_2024_climate_threat", OWN, {"p_severity": "How much negative impact will climate change have on you?", "c_severity": "How much negative impact will climate change have on people in general?",
      "p_vulnerability": "How much risk do you believe climate change poses to YOUR health, safety, or prosperity?", "c_vulnerability": "Overall, how much risk do you believe climate change poses to human health, safety, or prosperity?"}, lambda i: IMPACT if "sev" in i else RISK, "English")
build("frantz_2024_climate_efficacy", OWN, {"p_per_efficacy": "How easy or hard would it be for you personally to address climate change through your actions?", "p_res_efficacy": "How effective would it be for you personally to address climate change through your actions?",
      "c_per_efficacy": "How easy or hard would it be for people in the United States to address climate change through their actions?", "c_res_efficacy": "How effective would it be for people in the United States to address climate change through their actions?"}, lambda i: EASY if "_per_" in i else EFFECT, "English")
