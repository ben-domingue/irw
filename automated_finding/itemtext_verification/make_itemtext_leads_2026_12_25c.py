"""Item text for the profiled leads of 2026-12-25.

Run from automated_finding/ after the data scripts, with the source files in runs/raw/<key>/.
Usage: python3 itemtext_verification/make_itemtext_leads_2026_12_25c.py
"""
import glob
import html
import re
import subprocess
import zipfile

import pandas as pd
import pyreadstat

OUT = "itemtext_output"
# Built, but not shipped: adapted from published scales, no grant (instrument_rights_register.csv, 2026-12-26)
HELD = re.compile(r"akther_2022_vaccine_(?!conspiracy)|varian_2026|wang_2026_datasharing|ma_2026_aigc|cao_2024|jiang_2026|wang_2026_soundscape_(?!authenticity)")
HELD_OUT = "runs/itemtext_held"
COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text", "correct_response",
        "option_text", "resp", "instructions_translated", "section_prompt_translated", "item_text_translated", "option_text_translated"]


def src(key, ext):
    f = [q for q in glob.glob(f"runs/raw/{key}/*") if q.endswith(ext)]
    assert len(f) == 1, f
    return f[0]


def build(table, instrument, stems, options, language=None, instructions=None, sections=None, **tr):
    """stems {item: text}, options {resp: label or None}; sections {item: (number, prompt)}."""
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(stems) and set(r["resp"]) <= set(options), table
    options = {k: v for k, v in options.items() if k in set(r["resp"])}  # the gate wants the answers people gave
    rows = []
    for it, text in stems.items():
        k, prompt = (sections or {}).get(it, (1, None))
        for v, lab in options.items():
            rows.append(dict(table=table, section_id=f"{table}_{k}", item=it, instrument=instrument, language=language, instructions=instructions,
                             section_prompt=prompt, item_text=text and re.sub(r"\s+", " ", text).strip(), option_text=lab, resp=v,
                             instructions_translated=tr.get("instr_en"), item_text_translated=tr.get("stems_en", {}).get(it),
                             option_text_translated=tr.get("options_en", {}).get(v)))
    d = pd.DataFrame(rows, columns=COLS)
    drop = [] if tr else [c for c in COLS if c.endswith("_translated")]
    d.drop(columns=drop + ([] if language else ["language"])).to_csv(f"{HELD_OUT if HELD.match(table) else OUT}/{table}__items.csv", index=False)
    print(table, len(stems), "items")


def docx_rows(path):
    """Table rows of a Word file as lists of cell texts."""
    x = zipfile.ZipFile(path).read("word/document.xml").decode()
    clean = lambda c: re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", c))).strip()
    return [[clean(c) for c in re.split("</w:tc>", r)] for r in re.findall(r"<w:tr[ >].*?</w:tr>", x, re.S)]



def items_of(table):
    return list(pd.read_csv(f"irw_output/{table}.csv")["item"].unique())


AGREE5 = {1: "Strongly Disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly Agree"}
BLANK5 = dict.fromkeys(range(1, 6))

# Rural green spaces: SPSS variable and value labels
f = src("m53", ".sav")
_, m = pyreadstat.read_sav(f, metadataonly=True)
for t in ("visits", "identity", "active", "affective"):
    n = "hamza_2024_greenspace_" + t
    it = items_of(n)
    build(n, "Survey on rural green spaces, Hamza 2024", {i: m.column_names_to_labels[i] for i in it}, {int(k): v for k, v in m.variable_value_labels[it[0]].items()})

# Marriage values: the sheets "data" (codes) and "answers" (English headings) hold the same columns in the same order
f = src("m58", "xlsx")
code, text = (list(pd.read_excel(f, sheet_name=s, nrows=0).columns) for s in ("data", "answers"))
q = dict(zip(code, text))
agree = {1: "absolutely disagree", 2: "disagree", 3: "not sure", 4: "agree", 5: "absolutely agree"}
often = {1: "never", 2: "once or twice a year", 3: "once or twice half a year", 4: "once or twice a month", 5: "once or twice a week", 6: "every day"}
for t, o in (("utility", agree), ("cost", agree), ("online_exposure", often), ("offline_exposure", often)):
    n = "wang_2025_marriage_" + t
    build(n, "Survey on marriage values of Generation Z, Wang et al. 2025", {i: q[i] for i in items_of(n)}, o, language="Chinese")

# Covid-19 vaccine: headings "BC1: statement"
h = [str(c).strip() for c in pd.read_csv(src("m146", "csv"), encoding="cp1252", nrows=0).columns]
q = {c.split(":")[0]: c.split(":", 1)[1] for c in h if re.match(r"[A-Z]{2}\d:", c)}
for t in ("conspiracy", "awareness", "usefulness", "ease", "attitude", "norms"):
    n = "akther_2022_vaccine_" + t
    build(n, "Survey on Covid-19 vaccine acceptance, Akther & Nur 2022", {i: q[i] for i in items_of(n)}, BLANK5)

# Water saving in hotels: variable_dictionary.csv, English labels
c = pd.read_csv("runs/raw/m174/variable_dictionary.csv")
q = dict(zip(c["variable"], c["english_label"]))
for t, k in (("hotel_behavior", 1), ("intended_behavior", 1), ("emotions", 0), ("effectiveness", 0)):
    n = "ibanez_2026_water_" + t
    build(n, "Survey on water-saving messages in hotels, Ibañez Zapata et al. 2026", {i: (q[i].split(": ", 1)[1] if k else q[i]) for i in items_of(n)}, dict.fromkeys(range(1, 8)), language="Spanish",
          instructions=q["hotel_behavior_01"].split(": ")[0] if t == "hotel_behavior" else q["hypothetical_behavior_01"].split(": ")[0] if k else None)

# Classroom climate: SPSS variable labels " [1. statement]"
f = [p for p in glob.glob("runs/raw/m115/*") if "liceum" in p][0]
_, m = pyreadstat.read_sav(f, metadataonly=True)
q = {}
for v in m.column_names_to_labels.values():
    g = re.fullmatch(r"\s*\[(\d+)\. (.+)\]", v or "")
    if g and int(g.group(1)) <= 21 and "I" + g.group(1) not in q:
        q["I" + g.group(1)] = g.group(2)
en = """I feel that I am part of my class.
My class is kind to me.
More things unite than divide the students in my class.
I like my class.
I am liked by the students in my class.
I feel respected in my class.
I have many things in common with the people who go to my class.
My voice is respected by the students in my class.
My voice is respected by the teachers who teach in my class.
My ideas are carried out during lessons.
The teachers who teach in my class are interested in my opinion about the lessons.
In my class every student's view is valued.
I have no influence on how lessons run in my class.
In my class I always have to adapt to the view of the majority.
I know why I am learning the particular content in the lessons held in my class.
The teachers in my class make sure that the way lessons are carried out is adapted to my needs and abilities.
When teaching, the teachers in my class take my interests and talents into account.
I consider many topics covered in lessons in my class unnecessary to me now.
I think that most topics covered in lessons in my class may be useful to me in the future.
The teachers in my class show students ways to use in life what they learn.
I think that the lessons in my class develop me.""".split("\n")
assert len(en) == 21 and q["I1"].startswith("Czuję, że jestem częścią") and q["I21"].startswith("Myślę, że lekcje")
build("knopik_2023_climate", "Class climate questionnaire, Knopik 2023", {f"I{i}": q[f"I{i}"] for i in range(1, 22)}, dict.fromkeys(range(0, 5)), language="Polish",
      stems_en={f"I{i}": t for i, t in enumerate(en, 1)})

# AI tools: Questionnaire List.docx, "SQ1. wording"; English by IRW
x = zipfile.ZipFile("runs/raw/m178q/Questionnaire List.docx").read("word/document.xml").decode()
q = {}
for p in re.split("</w:p>", x):
    t = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", p))).strip()
    g = re.fullmatch(r"([A-Z]{2}\d)\. (.+)", t)
    if g:
        q[g.group(1)] = g.group(2)
en = """SQ1 AI tools can be accessed quickly and easily through my devices such as a computer, phone and so on.
SQ2 The search or prompt function of AI tools works very well.
SQ3 The features of AI tools are updated regularly.
SQ4 AI tools have a complete and detailed user guide.
IQ1 AI tools have varied content and information that meets my learning needs.
IQ2 AI tools provide high-quality content that meets my learning needs.
IQ3 AI tools always follow the latest trends and can give advice on how to learn.
IQ4 AI tools can help me simplify the learning process and learn new methods quickly.
IQ5 AI tools improve my learning experience.
SI1 I can communicate with other users when I use AI tools.
SI2 AI tools give users interactive feedback.
SI3 AI tools communicate with users and automatically create learning material for real-life situations.
SI4 I can join study groups related to the use of AI tools.
PA1 I can decide my own time and place of study.
PA2 I can choose my own learning content and materials.
PA3 I can set my learning goals and progress targets independently.
PA4 I can judge for myself how useful the content generated by AI is.
PC1 I feel that I have the ability to use AI-based learning methods.
PC2 I feel able to learn effectively using AI tools.
PC3 I feel proud when I study independently using AI tools.
IM1 I use and learn with AI tools because I am interested in them.
IM2 I use AI tools to learn because I enjoy the process.
IM3 I prioritize learning with AI tools because it gives a satisfaction of its own.
PU1 Learning with AI tools can improve my learning efficiency.
PU2 Learning with AI tools can help me do my coursework.
PU3 Overall, learning with AI tools is very useful to me.
PU4 My experience of using AI tools for online learning is very enjoyable.
SA1 My experience of using AI tools to learn is very enjoyable.
SA2 I am satisfied with my decision to use AI tools in independent study.
SA3 Overall, I am satisfied with using AI tools for independent study.
SA4 I prefer AI tools to other traditional learning tools.
CI1 I am willing to continue using AI tools in learning.
CI2 I am willing to use AI tools often to learn in the future.
CI3 I will recommend AI tools to other people for learning.
CI4 My intention is to keep using AI tools to learn without switching completely to alternative methods.
PR1 I am aware of the ethical aspects related to AI applications.
PR2 I believe that AI-based educational content is not always correct.
PR3 Using AI technology to answer questions is risky.""".split("\n")
en = dict(t.split(" ", 1) for t in en)
assert set(en) == set(q) and len(q) == 38
for t in ("system", "information", "interaction", "autonomy", "competence", "motivation", "usefulness", "satisfaction", "continuance", "risk"):
    n = "varian_2026_aitools_" + t
    it = items_of(n)
    build(n, "Questionnaire on the continued use of AI tools, Varian et al. 2026", {i: q[i] for i in it}, BLANK5, language="Indonesian", stems_en={i: en[i] for i in it})

# Trip planning: codebook.csv, Chinese and English wording, answer labels by item
c = pd.read_csv("runs/raw/m190/codebook.csv").set_index("variable")
for t in ("information", "completeness", "personalization", "executability", "load", "satisfaction"):
    n = "hu_2026_agentplanning_" + t
    it = items_of(n)
    build(n, "Questionnaire on trip planning with an AI agent, Hu 2026", {i: c.loc[i, "item_zh"] for i in it}, BLANK5, language="Chinese", stems_en={i: c.loc[i, "item_en"] for i in it}, options_en={})
    f = f"{OUT}/{n}__items.csv"
    d = pd.read_csv(f, dtype=str, keep_default_na=False)
    for i in it:
        lab = {k: v for k, v in (x.split("=", 1) for x in c.loc[i, "raw_value_labels"].split("; "))}
        d.loc[d["item"] == i, "option_text_translated"] = d.loc[d["item"] == i, "resp"].map(lab)  # the codebook gives the labels in English only
    assert (d["option_text_translated"].fillna("") != "").all()
    d.to_csv(f, index=False)


def coded(key, name, alias=None):
    """{code: [texts]} from a Word or PDF supplement that prints the item code before each statement."""
    f = glob.glob(f"runs/raw/{key}q/*{name}*")[0]
    if f.endswith(".pdf"):
        t = subprocess.run(["pdftotext", "-layout", f, "-"], capture_output=True, text=True).stdout
        out = {}
        for ln in t.split("\n"):
            m = re.search(r"\b([A-Z]{2,3}\d)\. (.+)", ln)
            if m:
                out[m.group(1)] = [re.split(r"\s{3,}|(?<=\.) (?=[A-Z][a-z]+ (?:et al|and))", m.group(2))[0].strip()]
        return out
    x = zipfile.ZipFile(f).read("word/document.xml").decode()
    x = re.sub(r"<w:instrText.*?</w:instrText>", "", x, flags=re.S)
    ps = [re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", p))).strip() for p in re.split("</w:p>", x)]
    out = {}
    for i, p in enumerate(ps):
        m = re.fullmatch(r"([A-Z]{2,4}) ?(\d)(?:[:：.] ?(.+))?", p)
        if m:
            text = m.group(3) or next(z for z in ps[i + 1:] if z)
            code = m.group(1) + m.group(2)
            if alias and m.group(1) in alias:
                code = alias[m.group(1)] + m.group(2)
            out.setdefault(code, []).append(text)
    return out


ENDS7 = {1: "strongly disagree", 2: None, 3: None, 4: None, 5: None, 6: None, 7: "strongly agree"}

# Soundscape at Mount Emei: S1 Table, each code once in English and once in Chinese
q = coded("m32", "s001", {"REBA": "REBE"})
for t in ("perception", "authenticity", "restorative"):
    n = "wang_2026_soundscape_" + t
    it = items_of(n)
    en = {i: [z for z in q[i] if not re.search("[\u4e00-\u9fff]", z)] for i in it}
    zh = {i: [z for z in q[i] if re.search("[\u4e00-\u9fff]", z)] for i in it}
    assert all(len(en[i]) == 1 and len(zh[i]) == 1 for i in it)
    build(n, "Questionnaire on soundscape at a heritage site, Wang et al. 2026", {i: zh[i][0] for i in it}, dict.fromkeys(range(1, 8)), language="Chinese",
          stems_en={i: en[i][0] for i in it}, options_en=ENDS7)

# Tourism in Qingdao and Zhoushan: S1 Table (PDF)
q = coded("m130", "s001")
q["SB4"] = [q["SB4"][0] + " tourism."] if not q["SB4"][0].endswith("tourism.") else q["SB4"]
for t in ("positive_impact", "negative_impact", "quality_life", "attitude", "support"):
    n = "jiang_2026_residents_" + t
    build(n, "Questionnaire on tourism and residents, Jiang 2026", {i: q[i][0] for i in items_of(n)}, BLANK5, language="Chinese")

# Data sharing, AI-generated content, live commerce: appendices with codes
for key, name, stem, inst, tabs, top, alias in (
        ("m142", "s001", "wang_2026_datasharing_", "Questionnaire on data sharing between enterprises, Wang & Ning 2026", ("relationship", "data_literacy", "data_quality", "data_culture", "norms", "integration", "security", "attitude", "intention", "behavior"), 7, None),
        ("m161", "s001", "ma_2026_aigc_", "Questionnaire on AI-generated content in fashion design, Ma & Yang 2026", ("risk", "social", "facilitating", "autonomy", "competence", "relatedness", "intention"), 7, {"COM": "COMP"}),
        ("m201", "s002", "cao_2024_livecommerce_", "Questionnaire on interrupting purchases in live commerce, Cao et al. 2024", ("utility_risk", "hedonic_risk", "efficacy", "cost", "overload", "interrupt"), 5, None)):
    q = coded(key, name, alias)
    for t in tabs:
        build(stem + t, inst, {i: q[i][0] for i in items_of(stem + t)}, dict.fromkeys(range(1, top + 1)), language="Chinese")
