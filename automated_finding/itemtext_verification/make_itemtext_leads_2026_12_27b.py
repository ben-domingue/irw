"""Item text for 49 tables of the leads pass 2026-12-27b.

Run from automated_finding/ after the data/ scripts: python3 -I itemtext_verification/make_itemtext_leads_2026_12_27b.py
Wording read from the raw files in runs/raw_cache where they hold it; the rest is typed from the source named at each block.
English in the _translated columns is by IRW unless the block says otherwise.
"""
import io
import re
import site
import sys
import zipfile

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402
import pyreadstat  # noqa: E402

RAW = "runs/raw_cache/"


def one(x):
    return " ".join(str(x).split())


COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "instructions_translated", "section_prompt", "section_prompt_translated", "item_text", "item_text_translated", "correct_response", "option_text", "option_text_translated", "resp"]


def build(table, instrument, stems, options, language, instructions=None, english=None, options_en=None, instructions_en=None, prompt=None, prompt_en=None):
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
            rows.append({"table": table, "section_id": f"{table}_1", "item": i, "instrument": instrument, "language": language, "instructions": instructions,
                         "instructions_translated": instructions_en, "section_prompt": prompt, "section_prompt_translated": prompt_en, "item_text": text, "item_text_translated": (english or {}).get(i), "option_text": opt[v], "option_text_translated": (options_en(i) if callable(options_en) else options_en or {}).get(v), "resp": v})
    out = pd.DataFrame(rows, columns=COLS)
    drop = [c for c in COLS if c.endswith("_translated") and out[c].isna().all()] + ([] if language else ["language"])
    out.drop(columns=drop).to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(stems), "items")


def ends(lo, hi, a, b):
    return {v: a if v == lo else b if v == hi else None for v in range(lo, hi + 1)}


AGREE = {1: "Strongly disagree", 2: "Disagree", 3: "Undecided", 4: "Agree", 5: "Strongly agree"}

# Bayır & Ayaz (2024): the first two lines of the sheet give statement and item code; English only, the survey was in Turkish
b = pd.read_excel(RAW + "bayir_2024_supplements/Data_Sheet_1.xlsx", header=None)
stem = {one(c): one(s) for s, c in zip(b.iloc[0], b.iloc[1])}
for name, code in (("attitude", "Att"), ("norms", "SN"), ("intention", "BI")):
    build("bayir_2024_" + name, "Food supplement survey (Bayır et al. 2024), " + name, {c: s for c, s in stem.items() if re.fullmatch(code + r"\d", c)}, AGREE, "Turkish")

# Baidoo et al. (2024): line 3 of the sheet holds the statements; the item code is the position in the block
b = pd.read_excel(RAW + "baidoo_2024_blood_donation/S2.xlsx", header=None)
WORDS = {**AGREE, 3: "Neither agree/disagree"}
assert set(WORDS.values()) <= set(b.iloc[3:, 16].dropna().map(one)) | set(b.iloc[3:, 18].dropna().map(one))
for name, code, first in (("attitude", "att", 16), ("challenges", "chal", 23)):
    build("baidoo_2024_blood_donation_" + name, "Blood donation survey of students in Ghana (Baidoo et al. 2024), " + name, {f"{code}_{i + 1}": one(b.iloc[2, first + i]) for i in range(7)}, WORDS, None)

# Hutagalung (2025): numbered headings, Indonesian then English; both are the depositor's
h = pd.read_excel(RAW + "hutagalung_2025_gamification/data.xlsx", header=None, nrows=1).iloc[0]
ind, eng = {}, {}
for c in h[5:]:
    m = re.match(r"(\d+)\. (.+?)(?:\.|(?<=online)) ((?:Gam|The|I |Us|My|Int).+)$", one(c))
    ind[int(m[1])], eng[int(m[1])] = m[2], m[3]
assert sorted(ind) == list(range(1, 36))
for k, name in enumerate(("features", "flow", "ease_of_use", "enjoyment", "usefulness", "attitude", "intention")):
    r = range(5 * k + 1, 5 * k + 6)
    build("hutagalung_2025_gamification_" + name, "Gamification in online shopping (Hutagalung 2025), " + name.replace("_", " "), {f"q{i}": ind[i] for i in r}, None, "Indonesian", english={f"q{i}": eng[i] for i in r})

# Distefano et al. (2024), PAICE: wording by question and order in descriptive_analysis.xlsx; the answer counts printed beside each line must equal those of the table
v = pd.read_excel(RAW + "distefano_text/descriptive_analysis.xlsx", sheet_name="descriptive analyses_2", header=None)
for name, q in (("sector_awareness", "Q7"), ("sector_attitude", "Q8"), ("regulation", "Q12"), ("trust", "Q14")):
    r = pd.read_csv(f"irw_output/distefano_2024_ai_{name}.csv")
    text = {}
    for i, row in enumerate(v[v[0].astype(str).str.startswith(q + " - ")].itertuples(index=False), 1):
        n = r.loc[r["item"] == f"{q}_{i}", "resp"].value_counts()
        assert [int(row[k]) for k in (1, 3, 5, 7, 9)] == [int(n.get(k, 0)) for k in range(1, 6)], (q, i)
        text[f"{q}_{i}"] = one(row[0]).split(" - ", 1)[1]
    build("distefano_2024_ai_" + name, "PAICE questionnaire on artificial intelligence, " + name.replace("_", " "), text, None, None)

# O'Donoghue et al. (2026): sheet Variables gives the question, the stimulus and the question again for each variable
v = pd.read_excel(RAW + "odonoghue_2026_curiosity/data.xlsx", sheet_name="Variables")
v = {str(a): one(d) for a, d, lev in zip(v["Variable"], v["Descriptions"], v["Level"]) if lev == "Raw"}
for name, pat, title in (("headline_curiosity", r"(break|long)\d_c\d", "news headlines"), ("image_curiosity", r"(neg|pos)\d+_curio", "described images"), ("image_choice", r"(neg|pos)\d+_choice", "described images, choice"),
                         ("trivia_curiosity", r"Curio_trivia\d+", "trivia questions"), ("trivia_confidence", r"Conf_trivia\d+", "trivia questions, confidence")):
    text, asked = {}, set()
    for c, d in v.items():
        if re.fullmatch(pat, c):
            if name == "image_choice":
                text[c], q = d.rsplit(" - ", 1)
            else:
                q = d[:d.index("? - ") + 1]
                assert d.endswith(" - " + q), d
                text[c] = d[len(q) + 3:-len(q) - 3]
            asked.add(q)
    assert len(asked) == 1, asked
    build("odonoghue_2026_" + name, "Curiosity tasks (O'Donoghue et al. 2026), " + title, text, {0: "No", 1: "Yes"} if name == "image_choice" else None, None, prompt=asked.pop())

# Moes et al. (2024): variable labels of the .sav files, question then statement
m = pyreadstat.read_sav(RAW + "moes_2024_impulse_buying/" + "nl.sav", metadataonly=True)[1].column_names_to_labels
q, parts = None, {}
for i in (1, 2, 3):
    q, parts[f"Q35_{i}"] = [one(x) for x in m[f"Q35_{i}"].rsplit(" - ", 1)]
build("moes_2024_entitlement_nl", "Impulse buying study (Moes et al. 2024), feeling entitled to shop after the lockdown", parts, ends(1, 7, "Helemaal oneens", "Helemaal eens"), "Dutch", prompt=q,
      english={"Q35_1": "After all the measures I have had to follow, I now deserve to enjoy some shopping.", "Q35_2": "Because I had a hard time during the lockdown, I now treat myself to nice new products.",
               "Q35_3": "Because I was allowed to do so little during the lockdown, I now have the right to really spoil myself."},
      options_en=ends(1, 7, "Totally disagree", "Totally agree"), prompt_en="Please indicate below, on a seven-point scale, to what extent you agree with the statements below about how you feel now that the lockdown is over.")
m = pyreadstat.read_sav(RAW + "moes_2024_impulse_buying/" + "us.sav", metadataonly=True, encoding="latin1")[1].column_names_to_labels
pairs = {c: one(m[c]).rsplit(" - ", 1) for c in [f"Q4.1_{i}" for i in range(1, 6)] + [f"Q4.2_{i}" for i in range(1, 4)]}
build("moes_2024_promotion_attitude_us", "Impulse buying study (Moes et al. 2024), evaluation of the product and the promotion", {c: f"{p[0]} {p[1].replace(':', ' - ')}" for c, p in pairs.items()},
      lambda i: ends(1, 7, *pairs[i][1].split(":")), None)

# Döring et al. (2024): sheet Codebuch, label = block title and group, then the statement; _EA is the answer less 1, so 1 is "trifft überhaupt nicht zu"
c = pd.read_excel(RAW + "doring_2024_data_literacy/data.xlsx", sheet_name="Codebuch").drop_duplicates("Variable").set_index("Variable")["Variable Label"]
DE = {1: "trifft überhaupt nicht zu", 2: "trifft überwiegend nicht zu", 3: "trifft teils-teils zu", 4: "trifft überwiegend zu", 5: "trifft völlig zu"}
DEE = {1: "does not apply at all", 2: "mostly does not apply", 3: "applies partly", 4: "mostly applies", 5: "fully applies"}
ENG = {
    "AK01_01": "I know what is meant by the term \"research data\".", "AK01_02": "I know the term \"research data management\".", "AK01_03": "I know the various stages of the \"research data life cycle\".", "AK01_04": "I know what a \"data management plan\" is.",
    "AK01_05": "I know what is meant by the term \"metadata\".", "AK01_07": "I am familiar with the concept of \"open science\".", "AK01_08": "I know the difference between the principles \"open\" and FAIR.",
    "AK02_01": "I can define the term \"research data\" on my own and give examples.", "AK02_02": "I am familiar with the term \"research data management\" and can name aspects of it.", "AK02_03": "I can name the various stages of a \"research data life cycle\" and apply them to my own research.",
    "AK02_04": "I have already prepared a \"data management plan\" (with help).", "AK02_05": "I have already created metadata on my own.", "AK02_07": "I can explain the concept of \"open science\" using my own data.", "AK02_08": "I can show the difference between the principles \"open\" and FAIR using example data.",
    "AK03_01": "what is meant by the term \"research data\".", "AK03_02": "what the contents and aspects of \"research data management\" are.", "AK03_03": "what the various stages of a \"research data life cycle\" are.", "AK03_04": "what the contents and aspects of a \"data management plan\" are.",
    "AK03_05": "what metadata are and what functions they fulfil.", "AK03_07": "what is generally understood by the concept of \"open science\".", "AK03_08": "what the difference between the principles \"open\" and FAIR is.",
    "DE01_02": "I know different types of visualisation.", "DA01_01": "I know what is meant by the term \"data documentation\".", "DA01_02": "I know the term multimodality in the context of data.", "DA01_03": "I know tools and methods for data documentation.", "DA01_04": "I know what an ontology is.",
    "DA01_06": "I know \"metadata standards\" for my subject.", "DN01_01": "During the research process I think about whether data can be reused.", "DN01_02": "I know the acronym FAIR.", "DN01_03": "I am familiar with methods and strategies for making data (more) reusable.",
    "DS01_01": "I am familiar with the difference between qualitative and quantitative data.", "DS01_02": "I know different platforms for data searches in my subject.", "DS01_03": "I am familiar with search tools and strategies.", "DS01_04": "I am familiar with strategies for avoiding errors when handling data.",
    "ET01_02": "I know the guidelines for safeguarding good research practice.", "ET01_03": "I know what is meant by the term \"data ethics\".", "ET01_04": "I know the acronym CARE.", "RT01_01": "I know subject-specific legal aspects that have to be considered in my subject.",
    "RT01_02": "I know the term anonymisation with regard to data.", "RT01_03": "I know the term pseudonymisation with regard to data.", "RT01_04": "I know what informed consent is.", "RT01_05": "I know what encrypted data are.",
    "SP01_05": "what is generally meant by \"storage systems\".", "SP01_06": "what the basic principles of data backup are.", "SP01_07": "what a versioning tool is.", "SP01_08": "what the difference between storage and long-term archiving is.", "SP01_09": "what a database system is.",
    "DA04_01": "I can list and implement the contents and aspects of data documentation.", "DA04_02": "I am aware of the multimodality of data and therefore also of the different methods of preparation.", "DA04_03": "I can use tools and methods for data documentation.",
    "DA04_04": "I have already worked with subject-specific ontologies.", "DA04_06": "When creating and providing metadata I pay attention to metadata standards for my subject.", "DE03_01": "I integrate digital, subject-specific research methods into my work.",
    "DE03_02": "I actively use different types of visualisation and know their advantages and disadvantages.", "DN03_01": "I know which conditions must be met to make (my) data reusable.", "DN03_02": "I take care to observe the FAIR principles with regard to my data.",
    "DN03_03": "I use specific methods and strategies to make my data (more) reusable.", "DS02_01": "I am familiar with the differences between qualitative and quantitative data and with the different ways of processing them.", "DS02_02": "When searching for data I use different subject-specific platforms.",
    "DS02_03": "I use special search tools and strategies.", "DS02_04": "I actively use strategies for avoiding errors when handling data.", "ET02_02": "I apply the guidelines for safeguarding good research practice.", "ET02_03": "Checking ethical aspects is a fixed part of my own research practice.",
    "ET02_04": "I integrate the CARE principles into my work.", "RT03_01": "I take the subject-specific legal aspects into account during my work.", "RT03_02": "I have already anonymised data.", "RT03_03": "I have already pseudonymised data.", "RT03_04": "I have already drafted an \"informed consent\" on my own.",
    "RT03_05": "I have already encrypted data.", "SP02_01": "I use a storage system for my data.", "SP02_02": "I integrate the basic principles of data backup into my work with data.", "SP02_03": "I integrate versioning tools into my work.",
    "SP02_04": "I can clearly distinguish the terms storage and long-term archiving.", "SP02_05": "I know subject-specific database systems and can use their functions.",
    "DA05_01": "what the contents and aspects of \"data documentation\" are.", "DA05_02": "what the term \"multimodality\" means in the context of data.", "DA05_03": "what tools and methods there are for data documentation.", "DA05_04": "how an ontology is structured and used.",
    "DA05_06": "which metadata standards are relevant for my subject(s).", "DE04_01": "what the benefit of digital, subject-specific research methods is.", "DE04_02": "what the advantages and disadvantages of different types of visualisation are.", "DN05_01": "why the reusability of data is relevant.",
    "DN05_02": "what is behind the acronym FAIR.", "DN05_03": "with which methods and strategies data can be made (more) reusable.", "DS03_01": "what the difference between qualitative and quantitative data is.", "DS03_02": "what platforms there are for data searches in my subject.",
    "DS03_03": "what benefit the use of search tools and strategies has.", "DS03_04": "what strategies there are for avoiding errors when handling data.", "ET03_02": "what the guidelines for safeguarding good research practice say about research data management.",
    "ET03_03": "what contents and aspects are covered by the term \"data ethics\".", "ET03_04": "what the acronym CARE stands for.", "RT04_01": "which subject-specific legal aspects have to be considered for my subject(s).", "RT04_02": "how to anonymise data.", "RT04_03": "how to pseudonymise data.",
    "RT04_04": "how to prepare an informed consent.", "RT04_05": "how to encrypt data.", "SP03_01": "what storage systems are and what benefits they have.", "SP03_02": "what the basic principles of data backup are.", "SP03_03": "how versioning tools are used and what benefits they have.",
    "SP03_04": "what the difference between storage and long-term archiving is.", "SP03_05": "how database systems are structured and what subject-specific benefits they have."}
PICK = {"metadata_standards": ["TEI (texts)", "CEI (charters)", "EAD (archival data)", "DDI (interviews)", "IIIF (image, audio and video material)", "CMIF (letters)", "METS/MODS, DC (bibliographic information)", "CIDOC CRM (cultural objects and museum documentation)", "Others"],
        "preparation_methods": ["Transcription", "Annotation", "Automatic text recognition (OCR, HTR)", "Linked open data", "Data cleaning/consolidation", "Named entity recognition", "Lemmatisation", "PoS tagging (grammatical annotation)", "Graph technology", "Reference management", "Text mining", "Data modelling", "Visualisation methods", "Others"],
        "analysis_methods": ["Structural analysis", "Spatial analysis", "Analysis of relations", "Network analysis", "Content analysis", "Stylistic analysis", "Statistics", "Simulation", "Discourse analysis", "Topic modelling", "Distant reading", "Natural language processing", "Photogrammetry", "Others"]}
for name in ("knowledge_students", "practice_students", "knowledge_phd", "practice_phd", "knowledge_teachers", "practice_teachers", *PICK):
    t = "doring_2024_data_" + name
    codes = list(pd.read_csv(f"irw_output/{t}.csv", usecols=["item"])["item"].unique())
    de = {i: one(c[i.replace("_EA", "")]).split(": ", 1)[1] if i != "DE01_01_EA" else None for i in codes}  # DE01_01 has no line in the codebook
    if name in PICK:
        codes.sort()
        assert len(codes) == len(PICK[name])
        build(t, "Research data literacy survey (Döring et al. 2024), " + name.replace("_", " "), {i: de[i] for i in codes}, {0: "nicht gewählt", 1: "ausgewählt"}, "German", english=dict(zip(codes, PICK[name])), options_en={0: "not chosen", 1: "chosen"})
    else:
        build(t, "Research data literacy survey (Döring et al. 2024), " + name.replace("_", " of ") + (" students" if "phd" in name else ""), de, DE, "German", english={i: ENG[i.replace("_EA", "")] for i in codes if de[i]}, options_en=DEE)

# ORCETRASA (Martín-Santana et al. 2024): the donor and staff questionnaires (PDF) of the deposit, item code = question number and line; the donor questions 8 and 9 are worded for each group of donors
O = "ORCETRASA blood donation survey (Martín-Santana et al. 2024), "
SI, SIE = {0: "No", 1: "Sí"}, {0: "No", 1: "Yes"}
AC, ACE = ends(1, 7, "Totalmente en desacuerdo", "Totalmente de acuerdo"), ends(1, 7, "Totally disagree", "Totally agree")


def orce(name, title, q, pairs, options, options_en, prompt, prompt_en):
    build("martinsantana_2024_" + name, O + title, {f"{q}_{i}": p[0] for i, p in enumerate(pairs, 1)}, options, "Spanish", english={f"{q}_{i}": p[1] for i, p in enumerate(pairs, 1)}, options_en=options_en, prompt=prompt, prompt_en=prompt_en)


orce("barriers", "barriers to donating", "P8", [
    ("Falta de información del proceso de donación de sangre o requisitos para donar", "Lack of information about the blood donation process or the requirements for donating"),
    ("Falta de información de los lugares u horarios de los centros o puntos de donación", "Lack of information about the locations or opening hours of the donation centres or points"),
    ("Falta de información sobre la necesidad constante de sangre", "Lack of information about the constant need for blood"),
    ("No ser apto para donar (medicación, anemia, enfermedad, haber viajado a determinados países, tener tatuajes o piercings recientes, peso mínimo, embarazo, etc.)", "Not being eligible to donate (medication, anaemia, illness, having travelled to certain countries, having recent tattoos or piercings, minimum weight, pregnancy, etc.)"),
    ("Razones culturales, religiosas o éticas", "Cultural, religious or ethical reasons"),
    ("Tener una experiencia negativa en alguna donación de sangre anterior", "Having had a negative experience in an earlier blood donation"),
    ("Falta de voluntad, interés y/o motivación hacia la donación de sangre", "Lack of willingness, interest and/or motivation regarding blood donation"),
    ("Desconfianza sobre el uso que se le puede dar a mi sangre", "Distrust of the use that may be made of my blood"),
    ("Falta de tiempo libre", "Lack of free time"),
    ("Incompatibilidad de horarios con los centros o puntos de donación", "Incompatible opening hours of the donation centres or points"),
    ("Lejanía de los centros o puntos de donación", "Distance to the donation centres or points"),
    ("Mala ubicación de los centros o puntos de donación", "Bad location of the donation centres or points"),
    ("Dificultad para aparcar en los centros o puntos de donación", "Difficulty parking at the donation centres or points"),
    ("Tiempo de espera superior a media hora", "Waiting time of more than half an hour"),
    ("Volver a rellenar mis datos personales en cada donación", "Filling in my personal details again at every donation"),
    ("Duración del proceso de extracción de sangre superior a media hora", "Blood extraction process lasting more than half an hour"),
    ("Sufrir malestar físico (náuseas, vómitos, mareos, etc.)", "Suffering physical discomfort (nausea, vomiting, dizziness, etc.)"),
    ("Sufrir heridas en los brazos derivadas de la punción con la aguja (hematomas, irritación, etc.)", "Suffering injuries to the arms from the needle puncture (bruises, irritation, etc.)"),
    ("Miedo general y ansiedad hacia la donación de sangre", "General fear and anxiety about blood donation"), ("Miedo a las agujas y/o al dolor", "Fear of needles and/or pain"), ("Miedo a la visión de la sangre", "Fear of the sight of blood"), ("Miedo a sufrir anemia", "Fear of getting anaemia"),
    ("Opiniones negativas hacia la donación de sangre de amigos, familiares, etc.", "Negative opinions of friends, relatives, etc. about blood donation"),
    ("Ausencia de campañas de promoción para donar sangre (TV, radio, redes sociales, etc.)", "Absence of campaigns promoting blood donation (TV, radio, social networks, etc.)"),
    ("Ausencia de incentivos a la donación de sangre (análisis de sangre, regalos, reconocimiento social, entradas a eventos, etc.)", "Absence of incentives for blood donation (blood tests, gifts, social recognition, tickets to events, etc.)"),
    ("Ausencia de un recordatorio del centro para ir a donar", "Absence of a reminder from the centre to go and donate")], SI, SIE,
    "Por favor, indique para cada uno de los siguientes motivos si puede impedir o no que incremente el número de donaciones de sangre que hace al año.", "Please indicate for each of the following reasons whether or not it may prevent you from increasing the number of blood donations you make per year.")
orce("motives", "motives for donating", "P9", [
    ("Solidaridad humana, ayudar a alguien o salvar vidas", "Human solidarity, helping someone or saving lives"), ("Cumplir con el deber social o la obligación moral de ayudar a otros", "Fulfilling the social duty or moral obligation to help others"),
    ("Donar sangre no supone un esfuerzo", "Donating blood is no effort"), ("Puesto que la sangre no se fabrica, todos debemos colaborar", "Since blood cannot be manufactured, we must all cooperate"), ("Satisfacción personal de ayudar a otros", "Personal satisfaction of helping others"),
    ("Puede ser bueno para mi salud", "It may be good for my health"), ("Donar sangre me hace sentir necesario y útil ante la sociedad", "Donating blood makes me feel needed and useful to society"), ("Los demás tendrán una buena opinión de mí", "Others will have a good opinion of me"),
    ("Podría llegar a ser yo o un familiar el que necesitase sangre", "It could be me or a relative who needs blood"), ("Conocer los resultados del análisis de mi sangre", "Knowing the results of my blood test"), ("Conocer si padezco alguna enfermedad infecciosa", "Knowing whether I have an infectious disease"),
    ("Recibir consejos médicos sobre mi estado de salud", "Receiving medical advice about my state of health"), ("Recibir un reconocimiento social por ser donante habitual (acto público, diplomas, medallas, certificados, etc.)", "Receiving social recognition for being a regular donor (public ceremony, diplomas, medals, certificates, etc.)"),
    ("Recibir regalos simbólicos por donar (camisetas, pins, toallas, tazas, etc.)", "Receiving symbolic gifts for donating (T-shirts, pins, towels, mugs, etc.)"), ("Premiar mi trayectoria como donante con regalos simbólicos", "Having my record as a donor rewarded with symbolic gifts"),
    ("Disponer de 1-2 horas libres en el trabajo para ir a donar", "Having 1-2 hours off work to go and donate"), ("Tener un grupo sanguíneo poco común o muy demandado", "Having a rare blood group or one in high demand"), ("Un llamamiento urgente de necesidad de sangre", "An urgent appeal for blood"),
    ("Ver u oír una campaña publicitaria en TV, radio o redes sociales", "Seeing or hearing an advertising campaign on TV, radio or social networks"), ("Recibir una llamada o mensaje del centro de donación", "Receiving a call or message from the donation centre"),
    ("Conocer el testimonio de personas que hayan recibido una transfusión de sangre", "Hearing the testimony of people who have received a blood transfusion"),
    ("Encontrarme con unidades móviles cercanas al domicilio, lugar de trabajo/estudio o en lugares concurridos", "Coming across mobile units near my home or place of work/study or in busy places"), ("Mi religión o mis creencias me animan a donar sangre", "My religion or beliefs encourage me to donate blood"),
    ("Donar sangre es una tradición en mi familia", "Donating blood is a tradition in my family"), ("Ayudar a un familiar o amigo que necesita sangre", "Helping a relative or friend who needs blood")], SI, SIE,
    "Por favor, indique para cada uno de los siguientes motivos si puede llegar a motivarle a incrementar el número de donaciones que hace al año.", "Please indicate for each of the following reasons whether it could motivate you to increase the number of donations you make per year.")
AD = [("Perjudicial", "Beneficioso", "Harmful", "Beneficial"), ("Innecesario", "Necesario", "Unnecessary", "Necessary"), ("Insatisfactorio", "Satisfactorio", "Unsatisfying", "Satisfying"), ("Me da miedo", "No me da miedo", "It scares me", "It does not scare me"), ("Desagradable", "Agradable", "Unpleasant", "Pleasant")]
build("martinsantana_2024_attitude", O + "attitude to donating", {f"P10_{i}": f"{a[0]} - {a[1]}" for i, a in enumerate(AD, 1)}, lambda i: ends(1, 7, *AD[int(i[4:]) - 1][:2]), "Spanish", english={f"P10_{i}": f"{a[2]} - {a[3]}" for i, a in enumerate(AD, 1)},
      prompt="Donar sangre es…", prompt_en="Donating blood is…", instructions="Puntúe los siguientes adjetivos relacionados con donar sangre en una escala de 1 a 7 según su opinión se acerque más al adjetivo de la derecha o de la izquierda.",
      instructions_en="Rate the following adjectives related to donating blood on a scale from 1 to 7 according to whether your opinion is closer to the adjective on the right or on the left.")
orce("service_quality", "quality of the service", "P11", [
    ("Las instalaciones facilitan la intimidad durante la entrevista y la donación", "The facilities allow privacy during the interview and the donation"), ("Las instalaciones están lo suficientemente limpias", "The facilities are clean enough"), ("Las instalaciones son cómodas y confortables", "The facilities are convenient and comfortable"),
    ("El centro o punto de donación (fijo o móvil) es accesible y fácilmente localizable", "The donation centre or point (fixed or mobile) is accessible and easy to find"), ("Es fácil aparcar en los centros o puntos de donación (fijo o móvil)", "It is easy to park at the donation centres or points (fixed or mobile)"),
    ("El tiempo de espera antes de la extracción es como máximo de media hora", "The waiting time before the extraction is half an hour at most"), ("El horario de los centros o puntos de donación es adecuado", "The opening hours of the donation centres or points are suitable"), ("El personal hace bien su trabajo", "The staff do their job well"),
    ("El personal siempre me explica los requisitos para donar, el procedimiento de donación y las recomendaciones para evitar posibles efectos negativos después de la donación", "The staff always explain to me the requirements for donating, the donation procedure and the recommendations for avoiding possible negative effects after the donation"),
    ("El trato que da el personal es amable y cordial", "The staff are kind and friendly"), ("El personal se preocupa por mi bienestar en todo momento", "The staff care about my well-being at all times"), ("El personal me transmite confianza durante la donación", "The staff give me confidence during the donation"),
    ("El personal contesta con precisión a las preguntas que hago", "The staff answer my questions precisely"), ("El tiempo de duración de la donación es adecuado", "The duration of the donation is suitable"), ("Al final de la donación, el personal me muestra su gratitud y agradecimiento", "At the end of the donation the staff show me their gratitude and thanks"),
    ("El refrigerio que ofrecen después de la donación está bien", "The refreshments offered after the donation are fine"), ("Recibo una carta o mensaje de agradecimiento después de cada donación", "I receive a letter or message of thanks after every donation"),
    ("La información que envían de los resultados analíticos es útil", "The information they send about the test results is useful"), ("La información que me envían de los resultados analíticos es fácil de comprender", "The information they send me about the test results is easy to understand")],
    ends(1, 7, "Muy negativa", "Muy positiva"), ends(1, 7, "Very negative", "Very positive"), "Según su experiencia como donante de sangre y en relación al lugar donde habitualmente dona, valore los siguientes aspectos en una escala de 1 a 7, donde 1 es una valoración muy negativa y 7, muy positiva.",
    "Based on your experience as a blood donor and in relation to the place where you usually donate, rate the following aspects on a scale from 1 to 7, where 1 is a very negative rating and 7 a very positive one.")
orce("trust", "trust in the centre", "P12", [("siempre actúa para garantizar el suministro adecuado de sangre", "always acts to guarantee an adequate supply of blood"), ("actúa de manera ética", "acts ethically"), ("utiliza la sangre de forma apropiada", "uses the blood appropriately"),
    ("no presiona sus donantes", "does not put pressure on its donors"), ("utiliza campañas de captación de donantes adecuadas y efectivas", "uses suitable and effective campaigns to recruit donors")], AC, ACE, "Confío en que el centro o lugar de donación…", "I trust that the donation centre or place…")
orce("intention", "intention to donate and recommend", "P14", [("Voy a donar sangre en los próximos cuatro meses", "I am going to donate blood in the next four months"), ("Me gustaría convertirme en un donante de sangre habitual (2 o más veces al año)", "I would like to become a regular blood donor (2 or more times a year)"),
    ("Animo a mis familiares, amigos y compañeros de trabajo a que donen sangre", "I encourage my relatives, friends and workmates to donate blood"), ("Comento aspectos positivos de la donación de sangre entre mis familiares, amigos y compañeros de trabajo", "I mention positive aspects of blood donation to my relatives, friends and workmates")], AC, ACE,
    "A continuación se recoge una serie de afirmaciones para que indique su grado de acuerdo con cada una de ellas", "Below is a series of statements; please indicate how much you agree with each of them")
IM = "Imagine que se encuentra en este momento ante una unidad móvil de donación de sangre y el promotor le invita a donar."
IME = "Imagine that you are now in front of a mobile blood donation unit and the promoter invites you to donate."
orce("emotions_not_donating", "emotions expected on not donating", "P15", [("me sentiría decepcionado/a", "I would feel disappointed"), ("me sentiría culpable", "I would feel guilty"), ("me enfadaría conmigo mismo/a", "I would be angry with myself"), ("me sentiría aliviado/a", "I would feel relieved"),
    ("estaría convencido/a de mi decisión", "I would be convinced of my decision"), ("me sentiría tranquilo/a", "I would feel calm")], AC, ACE, IM + " Si yo decidiera NO DONAR…", IME + " If I decided NOT TO DONATE…")
orce("emotions_donating", "emotions expected on donating", "P16", [("me sentiría feliz", "I would feel happy"), ("me sentiría orgulloso/a", "I would feel proud"), ("me sentiría satisfecho/a", "I would feel satisfied"), ("me preocuparía", "I would worry"), ("me arrepentiría", "I would regret it"), ("me sentiría nervioso/a", "I would feel nervous")],
    AC, ACE, IM + " Si yo decidiera DONAR…", IME + " If I decided TO DONATE…")
orce("staff_orientation", "orientation of the centre to donors", "P1", [
    ("Creemos que los donantes de sangre son el recurso más importante de todos", "We believe that blood donors are the most important resource of all"), ("Un objetivo prioritario es mantener a los donantes de sangre satisfechos", "A priority goal is to keep blood donors satisfied"),
    ("Existe una comunicación regular con los donantes (carta, SMS, MMS, call center, emailing, etc.)", "There is regular communication with donors (letter, SMS, MMS, call centre, e-mailing, etc.)"), ("Desarrollamos un programa de fidelización de donantes de sangre todos los años", "We run a blood donor loyalty programme every year"),
    ("Tenemos la convicción de que cuesta menos retener a un donante que captar a uno nuevo", "We are convinced that it costs less to retain a donor than to recruit a new one"), ("Dedicamos bastantes recursos a recuperar a los donantes inactivos o en retirada", "We devote considerable resources to winning back inactive or lapsing donors"),
    ("Todos los años actualizamos la información de la evolución de las donaciones, así como el número de donantes y sus perfiles, de forma detallada", "Every year we update in detail the information on the development of donations and on the number of donors and their profiles"),
    ("Todos los años analizamos con cierta regularidad indicadores de fidelidad de los donantes (perdidos, recuperados, nuevos, retirados, etc.)", "Every year we analyse with some regularity indicators of donor loyalty (lost, recovered, new, retired, etc.)"),
    ("Todos los años encuestamos con cierta regularidad a los donantes actuales para evaluar la calidad de nuestros servicios y su satisfacción", "Every year we survey current donors with some regularity to assess the quality of our services and their satisfaction"),
    ("Todos los años encuestamos con cierta regularidad a los donantes inactivos para conocer los factores por los que han dejado de donar sangre", "Every year we survey inactive donors with some regularity to learn why they have stopped donating blood"),
    ("Cada cierto tiempo (no más de cinco años) encuestamos con cierta regularidad a los no donantes para conocer los factores por los que no donan sangre", "Every so often (no more than five years) we survey non-donors with some regularity to learn why they do not donate blood"),
    ("Todos los años se realizan con cierta regularidad reuniones con el personal vinculado con la extracción de sangre para recabar información sobre los donantes", "Every year meetings are held with some regularity with the staff involved in drawing blood to gather information about donors"),
    ("Todos los años se realizan con cierta regularidad reuniones entre las diferentes áreas o departamentos para analizar la información sobre los donantes", "Every year meetings are held with some regularity between the different areas or departments to analyse the information about donors"),
    ("Tenemos una relación fluida con centros/servicios de transfusión de otras comunidades autónomas para intercambiar información y experiencias", "We have a smooth relationship with transfusion centres/services of other regions for exchanging information and experiences"),
    ("A menudo recogemos y analizamos información sobre las acciones que realizan otros centros/servicios de transfusión de otras comunidades autónomas", "We often collect and analyse information about what transfusion centres/services of other regions do"),
    ("Las personas encargadas de las actividades de marketing (o equivalentes) comparten y discuten en reuniones periódicas la información recabada sobre los donantes con otras áreas o departamentos", "The people in charge of marketing activities (or equivalent) share and discuss the information gathered about donors with other areas or departments in regular meetings"),
    ("La información sobre los donantes es accesible al personal que necesite usarla respetando la LOPD", "The information about donors is accessible to the staff who need to use it, in compliance with the data protection act (LOPD)"),
    ("Cuando sucede algún problema importante con uno de nuestros donantes, se informa a los departamentos/áreas en un corto periodo de tiempo", "When an important problem occurs with one of our donors, the departments/areas are informed within a short time"),
    ("La información relativa a los donantes (calidad percibida, satisfacción, fidelidad, quejas, etc.) se comunica de forma regular a todos los niveles", "Information about donors (perceived quality, satisfaction, loyalty, complaints, etc.) is communicated regularly at all levels"),
    ("El personal que desarrolla las funciones de marketing (o equivalentes) ejerce de motor de la donación", "The staff who perform the marketing functions (or equivalent) act as the driving force of donation"),
    ("Nuestro personal comparte y debate cualquier nueva información de utilidad sobre los centros/servicios de transfusión de sangre de otras comunidades autónomas", "Our staff share and discuss any useful new information about the blood transfusion centres/services of other regions"),
    ("Usamos la información recabada de los donantes para realizar acciones que mejoren nuestros resultados", "We use the information gathered from donors to take action that improves our results"),
    ("Se responde rápidamente a las consultas y sugerencias planteadas por los donantes por teléfono, redes sociales, página web, etc.", "Queries and suggestions made by donors by telephone, social networks, website, etc. are answered quickly"), ("Los empleados siempre están dispuestos a atender a los donantes", "Employees are always willing to attend to donors"),
    ("Estudiamos anualmente los diferentes perfiles de donantes para diseñar planes de actuación adaptados a cada uno de ellos", "Every year we study the different donor profiles to design action plans adapted to each of them"), ("Animamos a los donantes a aportar sugerencias que mejoren el servicio", "We encourage donors to make suggestions that improve the service"),
    ("Intentamos resolver las quejas y reclamaciones de los donantes pensando en la forma en la que queden más satisfechos", "We try to resolve donors' complaints and claims in the way that leaves them most satisfied"), ("Desarrollamos un plan anual de marketing con criterios profesionales", "We develop an annual marketing plan based on professional criteria"),
    ("Cuando los donantes demandan una mejora en el servicio, todas las áreas o departamentos implicados se esfuerzan por hacerla", "When donors ask for an improvement in the service, all the areas or departments involved make an effort to carry it out"),
    ("Seleccionamos cuidadosamente al personal que interactúa con los donantes para garantizar la calidad profesional y humana del servicio", "We carefully select the staff who interact with donors to guarantee the professional and human quality of the service"),
    ("Formamos continuamente a nuestro personal para que dé un servicio de calidad a los donantes", "We continuously train our staff to give donors a quality service"),
    ("Utilizamos incentivos simbólicos para premiar la fidelización de la donación (reconocimiento social, diplomas, regalos simbólicos, etc.)", "We use symbolic incentives to reward loyal donation (social recognition, diplomas, symbolic gifts, etc.)"),
    ("Evaluamos la eficacia de los planes o programas de captación y retención de donantes", "We evaluate the effectiveness of the plans or programmes for recruiting and retaining donors"),
    ("Dedicamos bastantes recursos para desarrollar programas informáticos destinados a planificar, gestionar y controlar las colectas de sangre", "We devote considerable resources to developing software for planning, managing and monitoring blood drives"),
    ("Dedicamos bastantes recursos para desarrollar un programa informático destinado a gestionar la relación con los donantes (Customer Relationship Management)", "We devote considerable resources to developing software for managing the relationship with donors (Customer Relationship Management)"),
    ("A menudo realizamos actividades conjuntamente con centros/servicios de transfusión de sangre de otras comunidades autónomas con el objetivo de mejorar la captación y fidelización del donante", "We often carry out activities jointly with blood transfusion centres/services of other regions with the aim of improving donor recruitment and loyalty"),
    ("El personal de las diferentes áreas o departamentos interactúa con frecuencia con el objetivo de mejorar la captación y fidelización del donante", "The staff of the different areas or departments interact frequently with the aim of improving donor recruitment and loyalty"),
    ("Las actividades de las diferentes áreas o departamentos están bien coordinadas para ofrecer un servicio satisfactorio a los donantes", "The activities of the different areas or departments are well coordinated to offer donors a satisfactory service"),
    ("Los miembros de todas las áreas o departamentos contribuyen a satisfacer al donante", "The members of all areas or departments contribute to satisfying the donor"),
    ("Todas las áreas o departamentos son importantes para conseguir buenos resultados para incrementar la donación de sangre", "All areas or departments are important for achieving good results in increasing blood donation"),
    ("Todas las áreas o departamentos se implican en la planificación y las estrategias para incrementar la donación de sangre en nuestra organización", "All areas or departments are involved in the planning and strategies for increasing blood donation in our organisation")], AC, ACE, "En mi centro/servicio de transfusión…", "In my transfusion centre/service…")
orce("staff_job_facets", "satisfaction with aspects of the job", "P3", [("El volumen de trabajo burocrático (papeleo, llamadas, etc.)", "The amount of administrative work (paperwork, calls, etc.)"), ("Las relaciones con los compañeros con los que trabajo habitualmente", "Relations with the colleagues I usually work with"),
    ("Las relaciones con mis superiores o supervisores", "Relations with my superiors or supervisors"), ("El salario", "The salary"), ("Mis posibilidades de promoción profesional", "My chances of promotion")], ends(1, 7, "Totalmente insatisfecho", "Totalmente satisfecho"), ends(1, 7, "Totally dissatisfied", "Totally satisfied"),
    "¿cuál es su grado de satisfacción con los siguientes aspectos relacionados con su trabajo?", "How satisfied are you with the following aspects of your job?")
orce("staff_resources", "resources and staff of the centre", "P9", [("Disponemos de los recursos necesarios para lograr el autoabastecimiento de sangre", "We have the resources needed to achieve self-sufficiency in blood"), ("Disponemos de los recursos necesarios para la promoción de la donación de sangre", "We have the resources needed to promote blood donation"),
    ("Contamos con las herramientas suficientes para poder fidelizar adecuadamente", "We have sufficient tools to build donor loyalty properly"), ("En general, el personal de este centro/servicio está altamente capacitado para su trabajo", "In general, the staff of this centre/service are highly qualified for their work"),
    ("En general, el personal de este centro/servicio tiene la experiencia necesaria para realizar su trabajo con éxito", "In general, the staff of this centre/service have the experience needed to do their work successfully")], AC, ACE, None, None)

# Blanc & Rojas (2024), TASB: variable and value labels of the two .sav files; the second sample has slightly different labels and three answers
TE = ["Caressing, casual partner", "Coitus, casual partner", "Mutual masturbation, casual partner", "Oral sex, casual partner", "Anal sex, casual partner", "Sexting, casual partner", "Cybersex, casual partner", "Caressing, steady partner", "Coitus, steady partner",
      "Mutual masturbation, steady partner", "Oral sex, steady partner", "Anal sex, steady partner", "Sexting, steady partner", "Cybersex, steady partner", "Solitary masturbation, without a partner", "Solitary masturbation, with a partner", "Sexual fantasies, without a partner",
      "Sexual fantasies, with a partner", "Erotic magazines or books", "Erotic films", "Threesome"]
for n, last, opt in ((1, "Orgy", {1: "Very negative", 2: "Negative", 3: "Neither positive nor negative", 4: "Positive", 5: "Very positive"}), (2, "Group sex", {1: "Negative", 2: "Neither negative nor positive", 3: "Positive"})):
    m = pyreadstat.read_sav(RAW + f"blanc_2024_tasb/Sample_{n}.sav", metadataonly=True)[1]
    codes = [f"TASB{i}" for i in range(1, 23)]
    values = {int(k): one(x) for k, x in m.variable_value_labels["TASB1"].items()}
    build(f"blanc_2024_tasb_sample{n}", "Attitudes Toward Sexual Behaviours scale (TASB; Blanc & Rojas)", {c: one(m.column_names_to_labels[c]) for c in codes}, values, "Spanish", english=dict(zip(codes, TE + [last])), options_en=opt)

# Abraham et al. (2021): sheet Questionnaire, Indonesian and the depositors' English
q = pd.read_excel(RAW + "abraham_2021_water/Revision_2.xlsx", sheet_name="Questionnaire", header=None)
q = {one(r[0]): (one(r[1]), one(r[2])) for r in q.itertuples(index=False) if re.fullmatch(r"(DIR|KNO|EXT|AFC|CER|IMP|REL|ACC)\d", one(r[0]))}
build("abraham_2021_water_attitude", "Attitude towards water purification technology (Abraham et al. 2021)", {k: x[0] for k, x in q.items()}, None, "Indonesian", english={k: x[1] for k, x in q.items()})

# Barzykowski et al. (2019): column headings of the workbook, in English; the survey was in Polish. The font tag openpyxl refuses is removed in memory.
buf = io.BytesIO()
with zipfile.ZipFile(RAW + "barzykowski_2019_cqs/S2.xlsx") as z, zipfile.ZipFile(buf, "w") as w:
    for n in z.namelist():
        w.writestr(n, re.sub(rb"<family[^>]*/>", b"", z.read(n)))
buf.seek(0)
cols = [str(x) for x in pd.read_excel(buf, nrows=0).columns]
build("barzykowski_2019_marriage", "Willingness to marry members of other groups (Barzykowski et al. 2019)", {f"marriage_{i}": one(x.split(": ", 1)[1]) for i, x in enumerate([x for x in cols if x.startswith("Would you be willing to marry: ")], 1)}, {0: "no", 1: "yes"}, "Polish", prompt="Would you be willing to marry:")
build("barzykowski_2019_refugees", "Attitudes to refugees and to free services for other groups (Barzykowski et al. 2019)", {f"refugees_{i}": one(x) for i, x in enumerate([x for x in cols if x.startswith(("Should refugees", "Granting free"))], 1)}, {0: "no", 1: "yes"}, "Polish")

# Panduro (2026): Danish questionnaire (PDF) of the deposit, the six private measures in the order of the columns s_48 to s_53
build("panduro_2026_flood_measures", "Survey on perceived flood risk (Panduro 2026), effectiveness of private measures",
      {"s_48": "Højvandslukker", "s_49": "Private diger om en enkelt ejendom", "s_50": "Faskiner", "s_51": "Høje kanter ved trappenedgange", "s_52": "Et lager af sandsække", "s_53": "En pumpe, der kan tilsluttes i tilfælde af oversvømmelse"},
      ends(1, 6, "Meget effektive", "Slet ikke effektive"), "Danish", options_en=ends(1, 6, "Very effective", "Not effective at all"),
      english={"s_48": "Backwater valve", "s_49": "Private dikes around a single property", "s_50": "Soakaways", "s_51": "High edges at stairwells", "s_52": "A stock of sandbags", "s_53": "A pump that can be connected in the event of flooding"},
      prompt="Hvor effektivt vurderer du, at følgende private tiltag er til at reducere skader fra oversvømmelse? Du kender måske nogen af dem. Hvis du ikke kender dem, så sæt kryds i \"ved ikke\"",
      prompt_en="How effective do you think the following private measures are at reducing damage from flooding? You may know some of them. If you do not know them, tick \"don't know\"")
