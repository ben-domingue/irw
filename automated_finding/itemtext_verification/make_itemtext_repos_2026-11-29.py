#!/usr/bin/env python3
"""Item text for the 2026-11-27 repos sweep and its 2026-11-28 leads (automated_finding Step 3.5, built after the
response tables were published).

    python3 make_itemtext_repos_2026-11-29.py <src_root> [<resp_dir>] [<builder,builder,...>]

<src_root> holds one sub-directory per deposit with that deposit's files exactly as downloaded:
  lainidi/   figshare 35134597: "TPB 2026 study data.xlsx" (Variable codebook sheet),
             "TPB Questionnaire Lainidi et al. (2026).docx"
  phillips/  Zenodo 7576685: README.md (the deposit's codebook)
  madhya/    figshare 31711435: "Underlying Data.xlsx" (Questionnaire_Items sheet), Questionnaire.docx
  zhang/     figshare 33365931: "Questionnaire survey.pdf", "Variable details.pdf" (needs pdftotext)
  manansala/ figshare 32587425: "Value Co-Creation.dataset.xlsx"
  mola/      Zenodo 15843914: Diccionario_variables_GE_Cordoba.xlsx
  prihandoko/ Zenodo 20927847: Data_SmartPLS_Cyberloafing_DigitalDisconnectedness_AcademicAlienation.xlsx
  rajandran/ Dataverse 10.7910/DVN/NZHDQX: data_original (the .sav, format=original)
  park/      Dataverse 10.7910/DVN/OH8PKW: codebook.xlsx (datafile 12100298)
  maier/     Mendeley 10.17632/47jrp8w56h v4: raw.xlsx ("2021-11-02 Survey raw and imputed (english).xlsx"),
             appendix.pdf (Product_Safety_Culture_APPENDIX.pdf; needs pdftotext)
  dewi/      Zenodo 18138574: data.xlsx (the record's one workbook)
  demo/      Dataverse 10.7910/DVN/VUFJWS: instrument.pdf ("Research Instrument - without identification.pdf",
             datafile 5371934; needs pdftotext)
<resp_dir> defaults to automated_finding/irw_output and must hold the published response tables.

Each builder ties text to the IRW item code by the SAME derivation the data/ script uses (the code printed beside
the wording, or the column's position inside its block), and write() asserts the item set and the resp set equal the
published response table exactly.

Rights (itemtext/instrument_rights_register.csv rows dated 2026-11-29): every block shipped here is study-authored
wording with no named source in the deposit, shipped on the deposit's own licence. Blocks the deposit ties to a
named third-party instrument (or that reproduce one) are not built here; see itemtext_provenance.csv. The one
exception is demo(): two published Brazilian scales whose own authors deposited them under CC0 (Ben's 2026-11-29
ruling, register row DEMO-2021-OWN).
English in *_translated for mola_2025_*, prihandoko_2026_* and demo_2021_* is IRW's own translation.
"""
import csv
import difflib
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pandas as pd
import pyreadstat

HERE = Path(__file__).resolve().parent.parent          # automated_finding/
RESP_DIR = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "irw_output"
OUT_DIR = HERE / "itemtext_output"
COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt",
        "item_text", "correct_response", "option_text", "resp", "instructions_translated",
        "section_prompt_translated", "item_text_translated", "option_text_translated"]
EN_COLS = [c for c in COLS if c != "language" and not c.endswith("_translated")]


def norm(s):
    return re.sub(r"\s+", " ", str(s)).strip()


def resp_of(table):
    return pd.read_csv(RESP_DIR / f"{table}.csv", usecols=["item", "resp"])


def write(table, rows, translated):
    resp = resp_of(table)
    got = {r["item"] for r in rows}
    want = set(resp["item"].astype(str))
    assert got == want, (table, sorted(got ^ want))
    assert {r["resp"] for r in rows} == set(resp["resp"].dropna().unique()), table
    assert all(r["item_text"] for r in rows), table
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = OUT_DIR / f"{table}__items.csv"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS if translated else EN_COLS, quoting=csv.QUOTE_ALL,
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"{p.name}: {len(rows)} rows, {len(got)} items")


def rows_for(table, instrument, items, anchors, section=None, language=None, instructions="",
             instructions_tr="", item_anchors=None):
    """items: {code: text | (text, text_en)}; anchors: {resp: label | (label, label_en)}, or per item via
    item_anchors {code: {resp: label}}; section: {code: (section_id, prompt, prompt_en)}.
    One row per item x observed resp level."""
    levels = sorted(resp_of(table)["resp"].dropna().unique().tolist())
    out = []
    for code, txt in items.items():
        t, t_en = txt if isinstance(txt, tuple) else (txt, "")
        sid, sp, sp_en = (section or {}).get(code, (f"{table}_1", "", ""))
        an = (item_anchors or {}).get(code, anchors)
        for k in levels:
            lab = an.get(k, "")
            o, o_en = lab if isinstance(lab, tuple) else (lab, "")
            out.append({"table": table, "section_id": sid, "item": code, "instrument": instrument,
                        "language": language or "", "instructions": norm(instructions), "section_prompt": norm(sp),
                        "item_text": norm(t), "correct_response": "", "option_text": norm(o), "resp": k,
                        "instructions_translated": norm(instructions_tr), "section_prompt_translated": norm(sp_en),
                        "item_text_translated": norm(t_en), "option_text_translated": norm(o_en)})
    return out


def blocks(script):
    src = (HERE.parent / "data" / f"{script}.py").read_text(encoding="utf-8")
    m = re.search(r"^BLOCKS = (\{.*?\})\n", src, re.S | re.M)
    return eval(m.group(1))  # a literal dict in our own repo script


def docx_paras(path):
    x = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
    ps = [norm(re.sub(r"<[^>]+>", "", p)) for p in re.findall(r"<w:p[ >].*?</w:p>", x, re.S)]
    return [p for p in ps if p]


# ---------------------------------------------------------------------------------------------
LAINIDI_HEAD = {"QID52": "Voice – Types of concerns or suggestions", "QID53": "Voice – Attitudes",
                "QID55": "Voice – Injunctive norms", "QID56": "Voice – Descriptive norms",
                "QID57": "Voice – Moral norms", "QID58": "Voice – Perceived behavioural control (PBC)",
                "QID59": "Voice – Behavioural intentions", "QID60": "Voice – Intention strength and felt ambivalence",
                "QID63": "Silence – Types of concerns or suggestions", "QID64": "Silence – Attitudes",
                "QID65": "Silence – Injunctive norms", "QID66": "Silence – Descriptive norms",
                "QID67": "Silence – Moral norms", "QID68": "Silence – Perceived behavioural control (PBC)",
                "QID69": "Silence – Behavioural intentions",
                "QID70": "Silence – Intention strength and felt ambivalence"}


def lainidi(src):
    """figshare 35134597, CC BY 4.0. The workbook's Variable codebook sheet gives every Qualtrics item
    (T1_QIDxx_k) beside its wording and its coding; the IRW code is the Qualtrics code without its wave prefix,
    as data/lainidi_2026_voice_silence_tpb.py derives it, so the tie is by name. The questionnaire docx (the
    deposit's "study-specific questionnaire ... open-access research material") supplies each block's prompt:
    the paragraphs between the block heading and its first item. The burnout block (QID21, the BAT-12 wording)
    is not built: BAT is a named third-party instrument (register row 'Burnout Assessment Tool', block)."""
    cb = pd.read_excel(Path(src) / "lainidi" / "TPB 2026 study data.xlsx", sheet_name="Variable codebook")
    cb = cb[cb["Variable"].astype(str).str.startswith("T1_QID")]
    text = {v[3:]: m for v, m in zip(cb["Variable"], cb["Item or variable meaning"])}
    coding = {v[3:]: c for v, c in zip(cb["Variable"], cb["Coding / scoring"])}
    paras = docx_paras(Path(src) / "lainidi" / "TPB Questionnaire Lainidi et al. (2026).docx")
    inst = ("Theory of Planned Behaviour questionnaire for employee silence and voice in healthcare "
            "(Lainidi, Keyworth & O'Connor 2026)")

    def anchors_of(code):
        out = {}
        for part in str(coding[code]).split(";"):
            bits = [b.strip() for b in part.split("=")]
            k, lab = int(bits[0]), bits[-1]
            out[k] = "" if lab == str(k) else lab
        return out

    for table, codes in blocks("lainidi_2026_voice_silence_tpb").items():
        q = codes[0].rsplit("_", 1)[0]
        if q == "QID21":
            continue
        i = paras.index(LAINIDI_HEAD[q]) + 1
        first = norm(text[codes[0]])
        labels = {norm(v) for c in codes for v in anchors_of(c).values() if v} | {first.split(" - ")[0]}
        prompt = []
        while not (paras[i].isdigit() or re.match(r"\d+\. ", paras[i]) or paras[i] in labels
                   or paras[i] == first):
            prompt.append(paras[i])
            i += 1
        assert prompt, table
        for c in codes:     # the codebook wording is the questionnaire's
            assert norm(text[c]).split(" - ")[0] in " ".join(paras), c
        section = {c: (f"{table}_1", " ".join(prompt), "") for c in codes}
        write(table, rows_for(table, inst, {c: text[c] for c in codes}, {}, section,
                              item_anchors={c: anchors_of(c) for c in codes}), translated=False)


# ---------------------------------------------------------------------------------------------
PH = {
    "phillips_2023_nature_engagement": (
        "To begin, please think about some of the activities that you do. How often do you engage in each of the "
        "following activities.",
        {0: "Never", 1: "A few times", 2: "Monthly", 3: "1-2 times per week", 4: "Almost daily"}),
    "phillips_2023_pandemic_stress": (
        "While we have all been impacted by the COVID-19 pandemic, it has affected people in different ways. Please "
        "indicate the extern to which you agree or disagree with each of the statements below regarding how the "
        "pandemic has affected you.",
        {1: "strongly disagree", 2: "disagree", 3: "neither agree nor disagree", 4: "agree", 5: "strongly agree"}),
    "phillips_2023_covid_health_exp": (
        "Next, we would like to understand what impact the Covid-19 pandemic has had on your own health or on the "
        "health of people close to you. Please answer Yes or No to the following seven statements.",
        {1: "Yes", 0: "No"}),
    "phillips_2023_compliance": (
        "For each statement, please indicate how often you did this behavior, if applicable, in response to the "
        "pandemic. In response to the pandemic, I…",
        {1: "Strongly disagree", 2: "Disagree", 3: "neither agree nor disagree", 4: "Agree", 5: "Strongly agree"}),
    "phillips_2023_behavior_change": (
        "Some people report that the pandemic experience has changed them, or more specifically, changed their "
        "behavior. For each of the following please indicate the extent to which you did this more or less, or if it "
        "remained about the same, during the time when the pandemic was more severe in your area.",
        {1: "Much less", 2: "Somewhat less", 3: "About the same", 4: "Somewhat more", 5: "Much more"}),
}


def phillips(src):
    """Zenodo 7576685, CC0. README.md is the deposit's codebook: one tab-separated line per item, code then
    wording; each block's quoted prompt and anchors are copied above verbatim (the README's typo "extern" kept).
    A few README codes are mistyped (LNE9, PS__6, PS__9) and are read as LNE_9, PS_6, PS_9; the README's
    reverse-scoring marker "(-)" after four PS statements is an annotation and is dropped. Only the study's own
    blocks are built; the nature-connection (Richardson et al. 2019 NCI), loneliness (RULS-6 / UCLA), rumination
    (Trapnell & Campbell 1999), K10 and Pandemic Emotional Impact (Palsson et al. 2020) blocks are named
    third-party instruments and are not."""
    text = {}
    for line in (Path(src) / "phillips" / "README.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Z]+)_*(\d+)\t([^\t]+)", line)
        if m:
            text.setdefault(f"{m.group(1)}_{m.group(2)}", re.sub(r"\s*\(-\)\s*$", "", m.group(3)).strip())
    inst = ("Nature and well-being during the SARS-CoV-2 pandemic survey (Phillips, Wells, Brown, Tralins & "
            "Bonter 2023)")
    for table, (prompt, anchors) in PH.items():
        codes = sorted(resp_of(table)["item"].unique(), key=lambda s: int(s.rsplit("_", 1)[1]))
        section = {c: (f"{table}_1", prompt, "") for c in codes}
        write(table, rows_for(table, inst, {c: text[c] for c in codes}, anchors, section), translated=False)


# ---------------------------------------------------------------------------------------------
def madhya(src):
    """figshare 31711435, CC BY 4.0. Questionnaire.docx numbers every question with the code the data uses
    (FQ1., AU1., ...), so the tie is by code; the Questionnaire_Items sheet carries the same wording (it
    abbreviates PE4's "local food tourism" as "LFT"; the docx wording is shipped). Anchors from the docx
    instruction (1 = Strongly Disagree .. 5 = Strongly Agree)."""
    paras = docx_paras(Path(src) / "madhya" / "Questionnaire.docx")
    ins = next(p for p in paras if p.startswith("This questionnaire aims"))
    anchors = {int(k): v.strip() for k, v in re.findall(r"(\d) = ([A-Za-z ]+?)(?=\d = |$)", ins)}
    assert sorted(anchors) == [1, 2, 3, 4, 5], anchors
    text = {}
    for p in paras:
        m = re.match(r"^([A-Z]{2}\d)\. (.+)$", p)
        if m:
            text[m.group(1)] = m.group(2)
    inst = "Local Food Tourism Experience Survey (Madhyamapurush 2026)"
    for table, codes in blocks("madhyamapurush_2026_local_food_tourism").items():
        write(table, rows_for(table, inst, {c: text[c] for c in codes}, anchors, instructions=ins),
              translated=False)


# ---------------------------------------------------------------------------------------------
ZHANG_ORDER = [("CHV", 3), ("DA", 4), ("PP", 3), ("EC", 4), ("KA", 3), ("EA", 3), ("CI", 3)]


def zhang(src):
    """figshare 33365931, CC BY 4.0. "Questionnaire survey.pdf" numbers the rated items Q3-Q25 without codes;
    "Variable details.pdf" lists the seven constructs in the order CHV, DA, PP, EC, KA, EA, CI, and the item
    counts per construct in the data (3, 4, 3, 4, 3, 3, 3) add to the 23 questions in that order. So CHV1-3 =
    Q3-5, DA1-4 = Q6-9, PP1-3 = Q10-12, EC1-4 = Q13-16, KA1-3 = Q17-19, EA1-3 = Q20-22, CI1-3 = Q23-25. The
    construct assignment is pinned by content and count (326.sav stores KA1-3 before EC1-4, but Q13-16 are the
    four emotional-connection statements and Q17-19 the three knowledge statements); the order WITHIN each
    construct (code k = the construct's k-th question) is IRW's reading, stated in provenance."""
    t = subprocess.run(["pdftotext", str(Path(src) / "zhang" / "Questionnaire survey.pdf"), "-"],
                       capture_output=True, text=True, check=True).stdout
    order = subprocess.run(["pdftotext", str(Path(src) / "zhang" / "Variable details.pdf"), "-"],
                           capture_output=True, text=True, check=True).stdout
    found = re.findall(r"^\s*(CHV|DA|PP|EC|KA|EA|CI)\s*-", order, re.M)
    assert found == [c for c, _ in ZHANG_ORDER], found
    qs = {}
    for chunk in re.split(r"\n(?=Q\d+\. )", t):
        m = re.match(r"Q(\d+)\. (.*?)\n\s*\[1\]\[2\]", chunk, re.S)
        if m:
            qs[int(m.group(1))] = norm(m.group(2))
    assert sorted(qs) == list(range(3, 26)), sorted(qs)
    ins = norm(re.search(r"(Instructions: .*?Strongly Agree\)\.)", t, re.S).group(1))
    anchors = {1: "Strongly Disagree", 4: "Neutral", 7: "Strongly Agree"}
    code_of, q = {}, 3
    for c, n in ZHANG_ORDER:
        for k in range(1, n + 1):
            code_of[f"{c}{k}"] = q
            q += 1
    inst = "Questionnaire on Player Experience and Cultural Identity in MMORPGs (Sword of Justice Mobile; Zhang 2026)"
    for table, codes in blocks("zhang_2026_ich_mmorpg").items():
        write(table, rows_for(table, inst, {c: qs[code_of[c]] for c in codes}, anchors, instructions=ins),
              translated=False)


# ---------------------------------------------------------------------------------------------
def manansala(src):
    """figshare 32587425, CC BY 4.0. The sheet's second row carries each item's wording after its code
    ("10、Customer Satisfaction(CS)—CS1：I am delighted ..."); data/manansala_2026_last_mile_delivery.py reads
    the code from the same cell, so the tie is by code. Only the satisfaction (CS) and digital-accessibility
    (DA) blocks are built: CPB/CCB reproduce Yi & Gong's (2013) customer value co-creation behavior scale and
    PCQ/CQ/OQ the logistics-service-quality dimensions, named third-party lineages (held). The deposit gives no
    anchor wording, so option_text is blank."""
    raw = pd.read_excel(Path(src) / "manansala" / "Value Co-Creation.dataset.xlsx", header=None, nrows=2)
    text = {}
    for cell in raw.iloc[1].astype(str):
        m = re.search(r"\b((?:CS|DA)\d+)\s*[：:]\s*(.+)$", cell.strip())
        if m:
            text[m.group(1)] = m.group(2).strip().strip('"')
    inst = "Last-mile delivery value co-creation survey (Manansala 2026)"
    for table in ("manansala_2026_satisfaction", "manansala_2026_digital_accessibility"):
        codes = blocks("manansala_2026_last_mile_delivery")[table]
        write(table, rows_for(table, inst, {c: text[c] for c in codes}, {}), translated=False)


# ---------------------------------------------------------------------------------------------
MOLA_TR = {
    "CompetenciaDigital_SQ001": "I manage and check my bank account.",
    "CompetenciaDigital_SQ002": "I buy products and services online (trips, hotels, clothes, books, theatres, "
                                "cinema, etc.).",
    "CompetenciaDigital_SQ003": "I carry out administrative procedures online (studies, health, etc.).",
    "CompetenciaDigital_SQ004": "I communicate online to ask about products and services.",
    "CompetenciaDigital_SQ005": "I bookmark the websites and services I find useful.",
    "CompetenciaDigital_SQ006": "I publish my own original content online.",
    "CompetenciaDigital_SQ007": "I create and share photos and/or videos online.",
    "CompetenciaDigital_SQ008": "I create and maintain my own web pages, blogs and/or YouTube channels on topics "
                                "that interest me.",
    "CompetenciaDigital_SQ009": "I take part in forums and social networks to communicate and stay informed.",
    "CompetenciaDigital_SQ010": "I learn to solve tasks using online tutorials.",
    "CompetenciaDigital_SQ011": "I use other people's comments online to resolve doubts.",
    "CompetenciaDigital_SQ012": "I turn to technical help services to solve problems.",
    "CompetenciaDigital_SQ013": "I configure privacy options to protect my personal data.",
    "CompetenciaDigital_SQ014": "I download and install programs from websites that are safe.",
    "CompetenciaDigital_SQ015": "I share content online respecting intellectual property (that is, stating that it "
                                "belongs to other people).",
    "CompetenciaDigital_SQ016": "I make regular backups on external devices (such as USB drives or external "
                                "disks).",
    "CompetenciaDigital_SQ017": "I use Google (or another search engine) to find the information I need.",
    "CompetenciaDigital_SQ018": "I use email, video calls and instant messaging (such as Messenger) to communicate "
                                "online.",
    "ParticipacionOnline_SSN1": "Read what others post.",
    "ParticipacionOnline_SSN2": "Post your comments.",
    "ParticipacionOnline_SSN3": "Watch videos created by others.",
    "ParticipacionOnline_SSN4": "Follow and share links to websites on social media.",
    "ParticipacionOnline_SSN5": "Share non-political information online (commercial, social).",
    "ParticipacionOnline_p1": "Sign or share a petition online.",
    "ParticipacionOnline_p2": "Share political information online (news, photos, videos, etc.).",
    "ParticipacionOnline_p3": "'Like' or follow political topics or groups on social media.",
    "ParticipacionOnline_p4": "Join a political group or a group related to a social cause on social media.",
    "ParticipacionOnline_p5": "Create a political group or one related to a social cause on social media.",
    "compromisociv_val25": "I feel part of the community where I live.",
    "compromisociv_val26": "I propose ideas to improve the community where I live.",
    "compromisociv_val27": "I work with other people to improve the community where I live.",
    "compromisociv_val28": "I take part in activities to improve the community where I live.",
    "compromisociv_val30": "I feel the need to help improve my community/locality.",
    "confGobiernoNacional": "National Government",
    "confGobiernoProvincial": "Provincial Government",
    "confGobiernoMunicipal": "Municipal Government",
    "PSMiArgWeb": "Overall, how would you rate your degree of satisfaction with the experience you had with the Mi "
                  "Argentina website?",
    "PsMArgApp": "Overall, how would you rate your degree of satisfaction with the experience you had with the Mi "
                 "Argentina mobile app?",
    "PSCidiWeb": "Overall, how would you rate your degree of satisfaction with the experience you had with the CiDi "
                 "website?",
    "PSCiDiApp": "Overall, how would you rate your degree of satisfaction with the experience you had with the CiDi "
                 "mobile app?",
    "PSPortal": "Overall, how would you rate your degree of satisfaction with the experience you had with the City "
                "government portal?",
}
MOLA_ANCH = {
    "mola_2025_digital_competence": {1: ("Nunca", "Never"), 5: ("Siempre", "Always")},
    "mola_2025_online_part_social": {1: ("Nunca", "Never"), 5: ("Siempre", "Always")},
    "mola_2025_online_part_political": {1: ("Nunca", "Never"), 5: ("Siempre", "Always")},
    "mola_2025_civic_engagement": {1: ("Muy en desacuerdo", "Strongly disagree"),
                                   5: ("Muy de acuerdo", "Strongly agree")},
    "mola_2025_trust_government": {1: ("Nada de confianza", "No trust at all"), 5: ("Mucha confianza", "A lot of trust")},
    "mola_2025_satisfaction": {1: ("Completamente insatisfecho", "Completely dissatisfied"),
                               5: ("Completamente satisfecho", "Completely satisfied")},
}


def mola(src):
    """Zenodo 15843914, CC BY 4.0. Diccionario_variables_GE_Cordoba.xlsx gives every variable name beside its
    Spanish wording (grid rows in brackets, which are stripped) and its coding; the IRW code is the variable name,
    as data/mola_2025_egov_cordoba.py keeps it. Anchors 1 and 5 as the Diccionario prints them (its civic rows
    mis-number the low anchor 2-5; read as 1). The grids' question stems are not in the deposit, so
    section_prompt is blank. Built: the study's digital-competence, online-participation, civic-engagement,
    institutional-trust and platform-satisfaction items. Not built: the e-government ease-of-use, usefulness,
    continuance-intention and trust-in-internet / trust-in-e-government blocks, which follow the published
    e-government adoption batteries (TAM; Carter & Belanger 2005; Bhattacherjee 2001) -- held, err on
    exclusion. English is IRW's translation."""
    d = pd.read_excel(Path(src) / "mola" / "Diccionario_variables_GE_Cordoba.xlsx")
    text = {str(a).strip(): re.sub(r"^\[|\]$", "", norm(b)).strip() for a, b in zip(d.iloc[:, 0], d.iloc[:, 1])}
    inst = ("Encuesta sobre uso e intencion de continuidad de uso del Gobierno Electronico en Cordoba "
            "(Mola, Dominguez, Ortiz, Gonzalez Marchelli & Reyna 2025)")
    for table, anchors in MOLA_ANCH.items():
        codes = blocks("mola_2025_egov_cordoba")[table]
        items = {c: (text[c], MOLA_TR[c]) for c in codes}
        write(table, rows_for(table, inst, items, anchors, language="Spanish"), translated=True)


# ---------------------------------------------------------------------------------------------
PRI_TR = {
    "CL1": "I often open social media (Instagram, TikTok, X) while the lecturer is explaining the material.",
    "CL2": "I use study time to reply to personal messages unrelated to my classes.",
    "CL3": "I watch entertainment videos on my device during lecture sessions.",
    "CL4": "I open online shopping sites when I should be focusing on the course material.",
    "CL5": "I play games on my smartphone or laptop during class.",
    "CL6": "I read entertainment articles or non-academic news during class hours.",
    "CL7": "I check notifications from apps that are not relevant to my current task.",
    "CL8": "I consciously turn my attention to the internet when I feel bored with the lecturer's explanation.",
    "CL9": "I spend online class time managing my social media profile.",
    "CL10": "I look at the screen for personal entertainment more often than to take notes on the course material.",
    "DD1": "Although I am active in class chat groups, I do not feel truly connected with my classmates.",
    "DD2": "Interaction through digital platforms makes me feel alienated from the campus community.",
    "DD3": "I feel that my presence goes unnoticed by others in the virtual classroom.",
    "DD4": "Constant digital connection actually makes me feel lonely.",
    "DD5": "I find it hard to build real friendships through online learning platforms alone.",
    "DD6": "I feel that academic conversations in digital media are shallow and meaningless.",
    "DD7": "I feel left behind by campus social circles even though I am always online.",
    "DD8": "The physical distance in digital learning makes me feel emotionally cut off from lecturers and friends.",
    "DD9": "I do not feel a strong bond with my alma mater because of the lack of face-to-face interaction.",
    "AA1": "I feel I have no control over how I learn in the current digital environment.",
    "AA2": "I feel that my complaints or opinions cannot change the learning system on campus.",
    "AA3": "I feel forced to follow teaching methods that do not suit my learning style.",
    "AA4": "Academic decisions by the campus are often made without considering students' circumstances.",
    "AA5": "I feel that the coursework assigned is not relevant to my future career.",
    "AA6": "I have lost interest in my major because the learning process feels empty.",
    "AA7": "Attending lectures feels like an empty routine with no clear purpose.",
    "AA8": "I find it hard to see the connection between what I study and real life.",
    "AA9": "In my view, breaking academic rules (such as copy-pasting answers from the internet) is normal in the "
           "digital era.",
    "AA10": "I feel that the values of honesty are no longer very important to observe in online assignments.",
    "AA11": "I see many other students ignoring academic integrity, so I feel it is not a problem for me either.",
    "AA12": "The academic rules on campus feel too rigid and no longer fit present-day reality.",
}
PRI_DIMS = ("Powerlessness", "Meaninglessness", "Normlessness")


def prihandoko(src):
    """Zenodo 20927847, CC BY 4.0. The Codebook_Indikator sheet gives every indicator code beside its Indonesian
    statement (and, for academic alienation, its dimension); the IRW code is the indicator code, as
    data/prihandoko_2026_cyberloafing_alienation.py keeps it. The deposit gives no anchor wording, so
    option_text is blank. The academic-alienation dimensions become sections (section_id only; the deposit prints no prompt). English is IRW's translation."""
    d = pd.read_excel(Path(src) / "prihandoko" /
                      "Data_SmartPLS_Cyberloafing_DigitalDisconnectedness_AcademicAlienation.xlsx",
                      sheet_name="Codebook_Indikator")
    text = dict(zip(d["Kode Indikator"].astype(str).str.strip(), d["Pernyataan Item (Bahasa Indonesia)"]))
    dim = dict(zip(d["Kode Indikator"].astype(str).str.strip(), d["Dimensi"].astype(str).str.strip()))
    inst = "Cyberloafing, digital disconnectedness and academic alienation questionnaire (Prihandoko 2026)"
    for table, codes in blocks("prihandoko_2026_cyberloafing_alienation").items():
        items = {c: (text[c], PRI_TR[c]) for c in codes}
        section = {c: (f"{table}_{dim[c].lower()}", "", "") for c in codes if dim[c] in PRI_DIMS}
        write(table, rows_for(table, inst, items, {}, section, language="Indonesian"), translated=True)


# ---------------------------------------------------------------------------------------------
def rajandran(src):
    """Dataverse 10.7910/DVN/NZHDQX, CC0. The .sav (format=original) variable labels carry every question and
    the value labels the anchors; the IRW code is the variable name, as data/rajandran_2024_dengue_kap.py keeps
    it."""
    _, meta = pyreadstat.read_sav(str(Path(src) / "rajandran" / "data_original"), metadataonly=True)
    inst = "Knowledge, attitude and practice questionnaire on dengue, PPR Sri Pantai (Rajandran 2024)"
    for table, codes in blocks("rajandran_2024_dengue_kap").items():
        items = {c: meta.column_names_to_labels[c] for c in codes}
        an = {c: {int(k): v for k, v in meta.variable_value_labels[c].items()} for c in codes}
        write(table, rows_for(table, inst, items, {}, item_anchors=an), translated=False)


# ---------------------------------------------------------------------------------------------
def park(src):
    """Dataverse 10.7910/DVN/OH8PKW, CC0. The deposit's Codebook (index_Eng) gives each variable's English
    question and value labels; the IRW code is the variable name, as data/park_2025_kr_auto_satisfaction.py keeps
    it. The three Q18-1 sub-items share the prompt "Rate on a scale of 1 to 10" (section_prompt); the rest are
    standalone questions. The Korean wording is not in the deposit (the .sav labels are short variable labels),
    so only the deposited English ships."""
    d = pd.read_excel(Path(src) / "park" / "codebook.xlsx", header=None)
    rows = {str(r[1]).strip(): (str(r[3]), str(r[4])) for r in d.itertuples(index=False)}
    inst = "2024 Syndicated Automotive Consumer Study (SACS), South Korean Overall Customer Satisfaction"
    items, section, an = {}, {}, {}
    table = "park_2025_kr_auto_satisfaction"
    for c in blocks("park_2025_kr_auto_satisfaction")[table]:
        q, lab = rows[c]
        m = re.match(r"Rate on a scale of 1 to 10\s*\n\s*\d\]\s*(.*)$", q, re.S)
        if m:
            items[c] = m.group(1)
            section[c] = (f"{table}_q18_1", "Rate on a scale of 1 to 10", "")
        else:
            items[c] = re.sub(r"^\[Who gave 7-10 pts\. In Q18-4\]\s*", "", q.strip())
            section[c] = (f"{table}_{c.lower()}", "", "")
        an[c] = {int(k): norm(v) for k, v in re.findall(r"(\d+)\]\s*([^\d\n][^\n]*?\))", lab)}
        assert sorted(an[c]) == list(range(1, 11)), (c, an[c])
    write(table, rows_for(table, inst, items, {}, section, item_anchors=an), translated=False)


# ---------------------------------------------------------------------------------------------
MAIER_ORDER = ["Saf", "Eth", "Eco", "Und", "Com", "Tru", "Reg", "Who", "Cmt"]
MAIER_F = ["Saf-F1", "Cmt-F2", "Eth-F3", "Eco-F4", "Und-F5", "Com-F6", "Tru-F7", "Reg-F8", "Who-F9", "Cmt-F10"]
MAIER_TABLES = {"Saf": "safety_systems", "Eth": "ethics", "Eco": "external", "Und": "understanding",
                "Com": "communication", "Tru": "trust", "Reg": "regulation", "Who": "holism", "Cmt": "commitment"}


def _squash(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def maier(src):
    """Mendeley 10.17632/47jrp8w56h v4, CC BY 4.0. The English raw sheet's 55 statement columns are headed
    "Q<k> - How much do you agree with the statements? [<page>] - <statement>"; data/maier_2022_product_safety_culture.py
    labels them positionally with the appendix's Cat-<page><position> labels (LABELS below, the same derivation).
    That position-to-label step is checked here against the record's Product_Safety_Culture_APPENDIX.pdf Table A1,
    which prints every label beside its statement: each header's statement must equal Table A1's statement for the
    label it was given (letters and digits only; a shared run of at least 20 of the statement's first 40 characters
    in the 200 after the label, so the PDF's hyphenation, 'recognizably'/'recognisably' and Cmt-E9's 'as to' pass) -- so the tie is by text, not by position. Prompt -> section_prompt (one per page); no anchor wording
    is deposited, so option_text is blank. The survey ran in German (90) and English (36); the English statements
    ship (the German workbook has the German)."""
    labels = [f"{c}-{p}{i + 1}" for p in "ABCDE" for i, c in enumerate(MAIER_ORDER)] + MAIER_F
    d = pd.read_excel(Path(src) / "maier" / "raw.xlsx", sheet_name="Rawdata (valid-only)", nrows=0)
    heads = list(d.columns[3:58])
    t = subprocess.run(["pdftotext", "-layout", str(Path(src) / "maier" / "appendix.pdf"), "-"],
                       capture_output=True, text=True, check=True).stdout
    a1 = _squash(t[t.index("Table A1"):t.index("Table A2")])
    text, prompt = {}, {}
    for lab, h in zip(labels, heads):
        m = re.match(r"^(Q\d - How much do you agree with the statements\?) \[([A-F])\] - (.+)$", h.strip())
        assert m and m.group(2) == lab.split("-")[1][0], (lab, h)
        text[lab] = m.group(3)
        prompt[lab] = m.group(1).split(" - ", 1)[1]
        # Table A1 row: the label, the category, then the statement; compare the statement's first 28 letters
        k = a1.rfind(_squash(lab))   # last hit: the caption names Eco-E3, Reg-C7, Reg-F8 first
        assert k >= 0, lab
        stem, seg = _squash(m.group(3))[:40], a1[k:k + 200]
        hit = difflib.SequenceMatcher(None, stem, seg, autojunk=False).find_longest_match(0, len(stem), 0, len(seg))
        assert hit.size >= 20, (lab, m.group(3))
    inst = "Product safety culture survey (Maier 2022), Table A1 of the deposited appendix"
    for code, short in MAIER_TABLES.items():
        table = f"maier_2022_psc_{short}"
        its = [lab for lab in labels if lab.startswith(code + "-")]
        section = {c: (f"{table}_page_{c.split('-')[1][0].lower()}", prompt[c], "") for c in its}
        write(table, rows_for(table, inst, {c: text[c] for c in its}, {}, section), translated=False)


# ---------------------------------------------------------------------------------------------
def dewi(src):
    """Zenodo 18138574, CC BY 4.0. The workbook's first row is the English statement ("In my organization, ..."),
    its second row the item code, column by column; data/dewi_2026_digital_transformation.py keeps the code, so
    code and text come from one column. No anchors in the deposit: option_text blank."""
    d = pd.read_excel(Path(src) / "dewi" / "data.xlsx", header=None, nrows=2)
    text = {str(d.iat[1, c]).strip(): str(d.iat[0, c]) for c in d.columns}
    inst = ("Digital leadership, digital infrastructure, digital literacy and digital transformation questionnaire, "
            "Indonesian pulp and paper sector (Dewi, Sofian, Simangunsong & Syahchari 2026)")
    for table, pre in (("dewi_2026_digital_leadership", "DL"), ("dewi_2026_digital_infrastructure", "DI"),
                       ("dewi_2026_digital_literacy", "DLT"), ("dewi_2026_digital_transformation", "DT")):
        codes = [c for c in text if re.fullmatch(pre + r"\d+", c)]
        write(table, rows_for(table, inst, {c: text[c] for c in codes}, {}), translated=False)


# ---------------------------------------------------------------------------------------------
# Demo et al. (2021), Parts I and II of the deposited instrument, in printed order (Portuguese, IRW English).
DEMO_V = [
    ("Estabelece relações de aceitação com seus empregados.",
     "Establishes relationships of acceptance with its employees."),
    ("Dá assistência aos seus empregados, independentemente de qualquer regra ou acordo estabelecido.",
     "Assists its employees, regardless of any established rule or agreement."),
    ("Evita o alcance dos benefícios próprios, em curto prazo.",
     "Refrains from pursuing its own short-term benefits."),
    ("Age de forma ética.", "Acts ethically."),
    ("Ajuda seus empregados sem esperar retribuições por parte deles.",
     "Helps its employees without expecting anything in return from them."),
    ("Distingue o que é certo e o que é errado em suas condutas.",
     "Distinguishes between what is right and what is wrong in its conduct."),
    ("Evita vantagens em suas condutas.", "Avoids taking advantage in its conduct."),
    ("Compreende os sentimentos de seus empregados.", "Understands the feelings of its employees."),
    ("Fornece informações precisas de sua realidade.", "Provides accurate information about its situation."),
    ("Fornece informações verdadeiras de sua realidade.", "Provides truthful information about its situation."),
    ("Expressa a compreensão das perspectivas de seus empregados.",
     "Expresses understanding of the perspectives of its employees."),
    ("Respeita os direitos dos empregados.", "Respects the rights of employees."),
    ("Atribui, a cada empregado, o que lhe é de direito.", "Gives each employee what he or she is entitled to."),
    ("Confia que o empregado se comportará de forma comprometida a ela no futuro.",
     "Trusts that the employee will behave in a way committed to it in the future."),
    ("Evita uma oportunidade conhecida de satisfação, em curto prazo, de auto interesse.",
     "Forgoes a known opportunity for short-term satisfaction of its self-interest."),
    ("Estabelece relações de cooperação com seus empregados.",
     "Establishes relationships of cooperation with its employees."),
    ("Expressa a compreensão dos sentimentos de seus empregados.",
     "Expresses understanding of the feelings of its employees."),
    ("Fornece informações fiéis de sua realidade.", "Provides faithful information about its situation."),
    ("Confia que o empregado se comportará de forma ética no futuro.",
     "Trusts that the employee will behave ethically in the future."),
    ("Estabelece relações de apoio aos seus empregados.", "Establishes relationships of support with its employees."),
    ("Confia que o empregado se comportará de forma leal a ela no futuro.",
     "Trusts that the employee will behave loyally toward it in the future."),
    ("Beneficia seus empregados sem esperar retribuições por parte deles.",
     "Benefits its employees without expecting anything in return from them."),
    ("Designa, a cada empregado, as atribuições que lhes cabem.",
     "Assigns each employee the duties that belong to him or her."),
    ("Confia que o empregado se comportará de forma íntegra no futuro.",
     "Trusts that the employee will behave with integrity in the future."),
    ("Confia que o empregado cumprirá os acordos e/ou as regras estabelecidas.",
     "Trusts that the employee will abide by the established agreements and/or rules."),
    ("Confia que o empregado cumprirá as regras de comportamento moral estabelecidas.",
     "Trusts that the employee will abide by the established rules of moral behavior."),
    ("Confia que o empregado se comportará de forma honrosa no futuro.",
     "Trusts that the employee will behave honorably in the future."),
    ("Compreende as perspectivas de seus empregados.", "Understands the perspectives of its employees."),
    ("Age de forma correta.", "Acts correctly."),
    ("Sacrifica-se pelos seus empregados sem esperar retribuições por parte deles.",
     "Makes sacrifices for its employees without expecting anything in return from them."),
]
_ORG = "A organização onde eu trabalho"
_ORG_EN = "The organization where I work"
_NA = "Na organização onde eu trabalho,"
_NA_EN = "In the organization where I work,"
DEMO_H = [
    ("Os processos de recrutamento (externo e interno) de candidatos a ocuparem vagas na organização onde eu "
     "trabalho são amplamente divulgados.",
     "The recruitment processes (external and internal) for candidates to fill vacancies in the organization where "
     "I work are widely publicized."),
    ("Os processos seletivos da organização onde eu trabalho são disputados, atraindo pessoas competentes.",
     "The selection processes of the organization where I work are competitive, attracting competent people."),
    ("Os testes de seleção da organização onde eu trabalho são conduzidos por pessoas capacitadas e imparciais.",
     "The selection tests of the organization where I work are conducted by qualified and impartial people."),
    (f"{_ORG} utiliza-se de vários instrumentos de seleção (ex: entrevistas, provas, etc.).",
     f"{_ORG_EN} uses several selection instruments (e.g., interviews, tests, etc.)."),
    (f"{_ORG} divulga aos candidatos informações a respeito das etapas e critérios do processo seletivo.",
     f"{_ORG_EN} gives candidates information about the stages and criteria of the selection process."),
    (f"{_ORG} comunica aos candidatos seu desempenho ao final do processo seletivo.",
     f"{_ORG_EN} tells candidates how they performed at the end of the selection process."),
    (f"{_ORG} se preocupa com meu bem-estar.", f"{_ORG_EN} cares about my well-being."),
    (f"{_ORG} me trata com respeito e atenção.", f"{_ORG_EN} treats me with respect and attention."),
    (f"{_ORG} procura conhecer minhas necessidades e expectativas profissionais.",
     f"{_ORG_EN} seeks to know my professional needs and expectations."),
    (f"{_ORG} estimula a minha participação nas tomadas de decisão e resolução de problemas.",
     f"{_ORG_EN} encourages my participation in decision-making and problem-solving."),
    (f"{_ORG} reconhece o trabalho que faço e os resultados que apresento (ex: elogios, matérias em jornais "
     "internos, etc.).",
     f"{_ORG_EN} recognizes the work I do and the results I deliver (e.g., praise, stories in internal "
     "newsletters, etc.)."),
    (f"{_NA} os colaboradores e suas chefias desfrutam da troca constante de informações para o bom desempenho "
     "das funções.",
     f"{_NA_EN} employees and their managers enjoy a constant exchange of information for the good performance "
     "of their duties."),
    (f"{_NA} há um clima de compreensão e confiança dos chefes em relação aos seus colaboradores.",
     f"{_NA_EN} there is a climate of understanding and trust from managers toward their employees."),
    (f"{_NA} há um clima de confiança e cooperação entre os colegas de trabalho.",
     f"{_NA_EN} there is a climate of trust and cooperation among coworkers."),
    (f"{_NA} há coerência entre discurso e prática gerenciais.",
     f"{_NA_EN} there is consistency between what management says and what it does."),
    (f"{_ORG} me ajuda a desenvolver as competências necessárias à boa realização das minhas funções (ex: "
     "treinamentos, participação em congressos, etc.).",
     f"{_ORG_EN} helps me develop the competencies needed to perform my duties well (e.g., training, attending "
     "conferences, etc.)."),
    ("Eu consigo aplicar no meu trabalho os conhecimentos e comportamentos aprendidos nos treinamentos/eventos de "
     "que participo.",
     "I am able to apply in my work the knowledge and behaviors learned in the training sessions/events I take "
     "part in."),
    (f"{_ORG} estimula a aprendizagem e a produção de conhecimento.",
     f"{_ORG_EN} encourages learning and the production of knowledge."),
    (f"{_ORG} preocupa-se com a minha saúde e qualidade de vida.",
     f"{_ORG_EN} cares about my health and quality of life."),
    (f"{_ORG} me oferece benefícios básicos (ex: plano de saúde, auxílio transporte, auxílio alimentação, etc.).",
     f"{_ORG_EN} offers me basic benefits (e.g., health plan, transportation allowance, meal allowance, etc.)."),
    (f"{_NA} existem ações e programas de prevenção de acidentes e enfrentamento de incidentes.",
     f"{_NA_EN} there are actions and programs for preventing accidents and dealing with incidents."),
    (f"{_ORG} preocupa-se com a segurança de seus colaboradores, controlando o acesso de pessoas estranhas na "
     "empresa.",
     f"{_ORG_EN} cares about the safety of its employees, controlling the access of outsiders to the company."),
    ("As instalações e as condições físicas (iluminação, ventilação, ruído e temperatura) do local onde eu trabalho "
     "são ergonômicas (adequadas e confortáveis).",
     "The facilities and physical conditions (lighting, ventilation, noise and temperature) of the place where I "
     "work are ergonomic (suitable and comfortable)."),
    (f"{_ORG} realiza avaliações de desempenho e competências periodicamente.",
     f"{_ORG_EN} carries out performance and competency appraisals periodically."),
    (f"{_NA} a avaliação de desempenho e competências subsidia as decisões sobre promoções e aumento de salário.",
     f"{_NA_EN} the performance and competency appraisal informs decisions on promotions and salary increases."),
    (f"{_NA} a avaliação de desempenho e competências subsidia a elaboração de um plano de desenvolvimento dos "
     "colaboradores.",
     f"{_NA_EN} the performance and competency appraisal informs the preparation of a development plan for "
     "employees."),
    (f"{_NA} os critérios e os resultados da avaliação de desempenho e competências são discutidos com os "
     "colaboradores.",
     f"{_NA_EN} the criteria and results of the performance and competency appraisal are discussed with "
     "employees."),
    (f"{_NA} os critérios e os resultados da avaliação de desempenho e competências são divulgados para os "
     "colaboradores.",
     f"{_NA_EN} the criteria and results of the performance and competency appraisal are made known to "
     "employees."),
    (f"{_ORG} me oferece remuneração compatível com as minhas competências e formação/escolaridade.",
     f"{_ORG_EN} offers me pay that matches my competencies and training/education."),
    (f"{_NA} recebo incentivos (ex: promoções/funções comissionadas, bônus/prêmios/gratificações, etc.).",
     f"{_NA_EN} I receive incentives (e.g., promotions/commissioned positions, bonuses/awards/allowances, etc.)."),
    ("Na definição de seu sistema de recompensas, a organização onde eu trabalho considera as expectativas e "
     "sugestões de seus colaboradores.",
     "In defining its reward system, the organization where I work takes into account the expectations and "
     "suggestions of its employees."),
    (f"{_NA} minha remuneração é influenciada pelos meus resultados.",
     f"{_NA_EN} my pay is influenced by my results."),
]
DEMO_ANCH = {1: ("Discordo totalmente", "Strongly disagree"), 2: ("Discordo", "Disagree"),
             3: ("Não concordo nem discordo / Não se aplica", "Neither agree nor disagree / Not applicable"),
             4: ("Concordo", "Agree"), 5: ("Concordo totalmente", "Strongly agree")}
DEMO_INSTR = (
    "Você deve avaliar cada uma das {n} afirmativas seguintes na coluna à direita, de acordo com a escala abaixo, "
    "indicando o quanto você concorda ou discorda de cada uma delas, escolhendo o número (de 1 a 5) que melhor "
    "reflete a sua {what}. Por favor, não deixe nenhum item em branco!",
    "Please rate each of the following {n} statements in the column on the right, using the scale below, "
    "indicating how much you agree or disagree with each one by choosing the number (from 1 to 5) that best "
    "reflects your {what}. Please do not leave any item blank!")
DEMO_WHAT = {
    "v": ("percepção de virtudes morais na organização em que você trabalha",
          "perception of moral virtues in the organization where you work"),
    "hrm": ("percepção em relação às políticas de recursos humanos da organização em que você trabalha",
            "perception of the human resources policies of the organization where you work")}


def _in_order(pdf_text, statements):
    """Each statement must occur in the PDF text, word by word, after the previous one. pdftotext -layout breaks
    long statements around their printed item number, so a bare number may sit between any two words."""
    pos = 0
    for s in statements:
        pat = r"(?:\s+\d{1,2})?\s+".join(re.escape(w) for w in s.split())
        m = re.compile(pat).search(pdf_text, pos)
        assert m, s
        pos = m.end()


def demo(src):
    """Harvard Dataverse 10.7910/DVN/VUFJWS, CC0 1.0. "Research Instrument - without identification.pdf" (datafile
    5371934) prints Part I (30 organizational moral virtues statements) and Part II (32 HRM policies and practices
    statements, EPPRH) numbered 1-30 and 1-32; data/demo_2021_org_virtues_wellbeing.py codes x1-x30 as v1-v30 and
    x31-x62 as hrm1-hrm32 in that order (each HRM block's mean equals the deposit's composite), so the tie is by
    printed position. Every Portuguese statement is asserted in the PDF's own text, in printed order. Anchors are
    the parts' printed 1-5 agreement scale (3 = "Não concordo nem discordo / Não se aplica"). Ships on Ben's
    2026-11-29 ruling (register row DEMO-2021-OWN): the two scales' authors (Demo; Gomide Junior) are authors of this
    CC0 record. Part III (EBET, Paschoal & Tamayo 2008) stays held (DEMO-2021-EBET). English is IRW's translation."""
    t = subprocess.run(["pdftotext", "-layout", str(Path(src) / "demo" / "instrument.pdf"), "-"],
                       capture_output=True, text=True, check=True).stdout
    p1, p2, p3 = t.index("PARTE I: VIRTUDES"), t.index("PARTE II: POL"), t.index("PARTE III: BEM")
    _in_order(t[p1:p2], [s for s, _ in DEMO_V])
    _in_order(t[p2:p3], [s for s, _ in DEMO_H])
    _in_order(t[p1:p2], [DEMO_INSTR[0].format(n=30, what=DEMO_WHAT["v"][0])])
    _in_order(t[p2:p3], [DEMO_INSTR[0].format(n=32, what=DEMO_WHAT["hrm"][0])])
    authors = "Demo, Neiva, Coura, Gomide Junior & Costa 2021"
    inst_v = ("Escala de Percepção de Virtudes Morais Organizacionais (Gomide Junior and colleagues), as administered "
              f"in {authors}")
    inst_h = f"Escala de Políticas e Práticas de Recursos Humanos (EPPRH; Demo et al. 2012), as administered in {authors}"
    for table, key, lo, hi in (("demo_2021_org_virtues", "v", 1, 30),
                               ("demo_2021_hrm_recruitment", "hrm", 1, 6),
                               ("demo_2021_hrm_involvement", "hrm", 7, 15),
                               ("demo_2021_hrm_training", "hrm", 16, 18),
                               ("demo_2021_hrm_work_conditions", "hrm", 19, 23),
                               ("demo_2021_hrm_performance", "hrm", 24, 28),
                               ("demo_2021_hrm_rewards", "hrm", 29, 32)):
        src_list = DEMO_V if key == "v" else DEMO_H
        items = {f"{key}{i}": src_list[i - 1] for i in range(lo, hi + 1)}
        n = 30 if key == "v" else 32
        section = ({c: (f"{table}_1", "A organização onde eu trabalho...", "The organization where I work...")
                    for c in items} if key == "v" else None)
        rows = rows_for(table, inst_v if key == "v" else inst_h, items, DEMO_ANCH, section, language="Portuguese",
                        instructions=DEMO_INSTR[0].format(n=n, what=DEMO_WHAT[key][0]),
                        instructions_tr=DEMO_INSTR[1].format(n=n, what=DEMO_WHAT[key][1]))
        write(table, rows, translated=True)


if __name__ == "__main__":
    root = sys.argv[1]
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    for f in (lainidi, phillips, madhya, zhang, manansala, mola, prihandoko, rajandran, park, maier, dewi, demo):
        if only and f.__name__ not in only:
            continue
        f(root)
