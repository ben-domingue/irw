"""Item text for the 2026-12-25 leads pass (35 tables).

Run from automated_finding/ after the data scripts, with the source files in runs/raw/<key>/.
Usage: python3 itemtext_verification/make_itemtext_leads_2026_12_25b.py
"""
import glob
import html
import re
import zipfile

import pandas as pd

OUT = "itemtext_output"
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
    d.drop(columns=drop + ([] if language else ["language"])).to_csv(f"{OUT}/{table}__items.csv", index=False)
    print(table, len(stems), "items")


def docx_rows(path):
    """Table rows of a Word file as lists of cell texts."""
    x = zipfile.ZipFile(path).read("word/document.xml").decode()
    clean = lambda c: re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", c))).strip()
    return [[clean(c) for c in re.split("</w:tc>", r)] for r in re.findall(r"<w:tr[ >].*?</w:tr>", x, re.S)]


AGREE5 = {1: "Strongly Disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly Agree"}

# Online fashion: heading = question + "(code)"
h = pd.read_excel(src("k5", "xlsx"), sheet_name="Clean Data", header=1).columns[9:34]
q = {re.search(r"\(([A-Z]{2}\d)\)\s*$", c).group(1): re.sub(r"\s*\([A-Z]{2}\d\)\s*$", "", c) for c in h}
for code, t in (("RI", "repurchase"), ("PQ", "perceived_quality"), ("PP", "price_perception"), ("RE", "reliability"), ("CS", "satisfaction")):
    build("angelica_2026_fashion_" + t, "Survey on online fashion shopping, Angelica et al. 2026", {k: v for k, v in q.items() if k.startswith(code)}, dict.fromkeys(range(1, 8)))

# Green cosmetics: numbered Indonesian headings; English by IRW
h = [re.sub(r"^\d+\.\s*", "", c) for c in pd.read_excel(src("k6", "xlsx")).columns[8:23]]
en = """This brand has succeeded in setting itself apart as a market leader in environmental safety.
This brand consistently communicates its commitment to using high-quality environmentally friendly ingredients.
This brand reflects my personal values about environmental protection and sustainability.
This brand has a professional reputation as an ethical brand that takes full responsibility for the environment.
I know well the environmental certifications or logos (such as Cruelty Free, Vegan or Eco-Friendly labels) that this brand holds.
I know exactly where to buy original products of this brand.
I understand how the environmental benefits of this product differ from those of other brands.
I understand how to use this product and dispose of its packaging without harming the environment (for example: bottle return or recycling programmes).
The online reviews I read about this brand are generally positive.
I often see many people discussing or reviewing this brand on social media.
The reviews I read or see give logical information and help me decide to buy this product.
I will buy cosmetic products from this brand again in the future.
I will make this brand my first choice over other brands.
I will keep using products from this brand for my cosmetic needs.
I will recommend this brand's products to other people.""".split("\n")
i = 0
for code, n, t in (("BP", 4, "brand_positioning"), ("BK", 4, "brand_knowledge"), ("EWOM", 3, "ewom"), ("RI", 4, "repurchase")):
    build("candra_2026_cosmetics_" + t, "Survey on environmentally friendly cosmetics, Candra & Rosidah 2026", {f"{code}{j + 1}": h[i + j] for j in range(n)}, dict.fromkeys(range(1, 6)),
          language="Indonesian", stems_en={f"{code}{j + 1}": en[i + j] for j in range(n)})
    i += n

# AI in internal audit: Indonesian headings; English by IRW
h = list(pd.read_excel(src("k8", "xlsx")).columns[7:32])
en = """The AI system used in internal audit is easy for auditors to understand and operate.
Using AI in internal audit speeds up the audit process compared with manual methods.
AI can identify patterns and anomalies that human auditors cannot detect.
AI systems help auditors manage large volumes of data efficiently.
The implementation of AI in internal audit has the full support of management.
AI helps reduce the risk of human error in decision making during the audit process.
Using AI in internal audit has reduced the number of errors that usually occur in a manual audit process.
AI can give more accurate recommendations, which reduces the chance of errors of judgment by auditors.
Data processing errors by human auditors can be reduced with the help of AI.
Internal audits that use AI show a higher level of accuracy than manual audits.
Auditors feel comfortable using AI as a tool in carrying out internal audits.
Auditors believe that AI can improve the quality of audit results.
Using AI in internal audit makes auditors more confident in preparing audit reports.
Auditors do not feel replaced by the presence of AI in the audit process.
AI is seen as a tool that can strengthen the analytical abilities of auditors, not as a replacement.
There are technical obstacles in the implementation of AI that affect the effectiveness of audits.
The lack of training in and understanding of AI among auditors is a challenge in using it.
Adapting to AI technology takes significant time and effort for auditors.
Integrating AI into internal audit meets resistance from auditors who are more comfortable with traditional methods.
Concerns about data security are a main obstacle to applying AI in internal audit.
Using AI has been shown to improve the overall quality of internal audit.
AI can give deeper and more relevant insights than a manual audit.
Audit processes that involve AI are more transparent and reliable.
Using AI helps in achieving compliance with higher audit standards.
AI significantly improves the efficiency of internal audit without sacrificing quality.""".split("\n")
for b, (code, t) in enumerate((("USE", "use"), ("ERR", "error_reduction"), ("ACC", "acceptance"), ("CHA", "challenges"), ("PER", "performance"))):
    build("rumangkit_2025_audit_ai_" + t, "Survey on AI in internal audit, Rumangkit 2025", {f"{code}{j + 1}": h[5 * b + j] for j in range(5)}, dict.fromkeys(range(1, 6)),
          language="Indonesian", stems_en={f"{code}{j + 1}": en[5 * b + j] for j in range(5)})

# Hotel brands: the item code ends in the question number of the questionnaire
q = {int(r[0].strip(". ")): r[1] for r in docx_rows("runs/raw/k118/Questionnaire.docx") if re.fullmatch(r"\d+\.?", r[0]) and len(r) > 2}
assert set(q) >= set(range(12, 62))
for t in ("awareness", "association", "superiority", "affection", "resonance", "csr", "advertising", "brand_image"):
    items = sorted(set(pd.read_csv(f"irw_output/latif_2024_hotel_brand_{t}.csv")["item"]), key=lambda c: int(c.split("_")[1]))
    build("latif_2024_hotel_brand_" + t, "Questionnaire on brand image of hotels, Latif et al. 2024", {c: q[int(c.split("_")[1])] for c in items}, AGREE5)

# Otome games: codebook in the deposit, English half; the survey was in Chinese
c = pd.read_excel(src("k156", "codebook.xlsx"))
q = dict(zip(c.iloc[:, 0], c.iloc[:, 4]))
for t, code, n in (("enablers", "E", 22), ("inhibitors", "I", 11)):
    build("ni_2026_otome_" + t, "Survey on 3D otome games, Ni 2026", {f"{code}{j}": q[f"{code}{j}"] for j in range(1, n + 1)}, dict.fromkeys(range(1, 8)), language="Chinese")

# Museum exhibit: S3 questionnaire, English; the survey was in Chinese
q = {r[0].strip("*"): r[1] for r in docx_rows("runs/raw/k84/Supplementary_S3_Questionnaire_EN.docx") if re.fullmatch(r"[A-Z]{2,3}\d\*?", r[0])}
ends = {1: "Strongly disagree", 2: None, 3: None, 4: None, 5: None, 6: None, 7: "Strongly agree"}
for t, code, n in (("interface_quality", "SQ", 4), ("content_quality", "IQ", 4), ("interactivity", "INT", 4), ("immersion", "IMM", 4), ("satisfaction", "SAT", 4), ("cultural_learning", "PCL", 4), ("intention", "BI", 3)):
    build("yao_2026_exhibit_" + t, "Questionnaire on an interactive museum exhibit, Yao & Jiang 2026", {f"{code}{j}": q[f"{code}{j}"] for j in range(1, n + 1)}, ends, language="Chinese")

# Mental state words: Japanese with the author's English
c = pd.read_excel(src("k170", "English_updated.xlsx"), sheet_name=0)
build("tsuji_2026_mental_state_language", "Mental state language checklist, 97 words, Tsuji 2026", dict(zip(c.iloc[:, 0], c.iloc[:, 2])), {0: None, 1: None}, language="Japanese",
      stems_en=dict(zip(c.iloc[:, 0], c.iloc[:, 3])))

# Participatory budgeting: codebook, English; asked in five languages in seven countries
LANG = "Greek, English, Dutch, Polish or Romanian"
eleven = {0: "Definitely disagree", **dict.fromkeys(range(1, 10)), 10: "Definitely agree"}
build("manavopoulos_2025_pb_trust_in_citizens", "DEMOTEC participatory budgeting questionnaire, Manavopoulos 2025", {
    "trust_citizens1": "The average citizen is not interested in participating meaningfully in decisionmaking at the local level.",
    "trust_citizens2": "The average citizen is too easily led into decisions that are against their interest.",
    "trust_citizens3": "The average citizen lacks the knowledge and technical capacity required to be trusted to make decisions at the local level.",
    "trust_citizens4": "The average citizen does not have the time to be meaningfully involved in decisionmaking at the local level."},
    eleven, language=LANG, instructions="Governments in Europe have sometimes tried to engage citizens and involve them in making policy decisions that affect local issues directly. Concerning this issue, please indicate how much the following statements apply to [country name]. Please indicate your level of agreement with the following statements using a scale from 0 to 10 where 0 indicates “definitely disagree” and 10 indicates “definitely agree”.")
build("manavopoulos_2025_pb_evaluation", "DEMOTEC participatory budgeting questionnaire, Manavopoulos 2025", {
    "PB_eval1": "In general, Participatory Budgeting (PB) is a good way of making decisions related to the budget of local authorities.",
    "PB_eval2": "Participatory Budgeting would not lead to good decisions for [city name].",
    "PB_eval3": "Any decision reached through the Participatory Budgeting (PB) should be implemented regardless of whether elected representatives disagree with it."},
    eleven, language=LANG, instructions="Using the same scale as above, where 0 indicates “definitely disagree” and 10 indicates “definitely agree”, note how much you agree with each of the following statements")
who = {"demTypePreference1": ("Citizens / Elected politicians", "Citizens", "Elected politicians"), "demTypePreference2": ("Citizens / Experts", "Citizens", "Experts"), "demTypePreference3": ("Elected politicians / Experts", "Elected politicians", "Experts")}
build("manavopoulos_2025_pb_who_decides", "DEMOTEC participatory budgeting questionnaire, Manavopoulos 2025", {k: v[0] for k, v in who.items()}, dict.fromkeys(range(0, 11)), language=LANG,
      instructions="In [country name], when it comes to decision-making at the local level, please indicate who you believe should have a larger role in decision-making? For each of the following pairs, please select the number that best corresponds to your personal opinion.")
f = f"{OUT}/manavopoulos_2025_pb_who_decides__items.csv"
d = pd.read_csv(f, dtype=str, keep_default_na=False)
for k, (_, low, high) in who.items():  # the ends differ by item
    d.loc[(d["item"] == k) & (d["resp"] == "0"), "option_text"] = f"{low} should have full control"
    d.loc[(d["item"] == k) & (d["resp"] == "10"), "option_text"] = f"{high} should have full control"
d.to_csv(f, index=False)
