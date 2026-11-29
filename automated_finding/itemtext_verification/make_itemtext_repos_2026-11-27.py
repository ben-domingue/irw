#!/usr/bin/env python3
"""Item text for the repos sweep 2026-11-27 (automated_finding Step 3.5, built after the response
tables were final and uploaded).

    python3 make_itemtext_repos_2026-11-27.py <src_root>

<src_root> holds one sub-directory per deposit with that deposit's files exactly as downloaded:
  HTPN6Q/Dataset.xlsx                                  (Dataverse 10.7910/DVN/HTPN6Q, format=original)
  23395524/<the Zenodo record's one .xlsx>             (Zenodo 10.5281/zenodo.23395524)
  jxggw8v8zc/Dataset_Mobile banking apps_Vietnam.xlsx  (Mendeley 10.17632/jxggw8v8zc; Codebook sheet)
  jxggw8v8zc/Questionnaire_Mobile banking apps_Vietnam.docx
  p3r7njtr5b/Tabular data.xlsx                         (Mendeley 10.17632/p3r7njtr5b)

Each builder ties text to the IRW item code by the SAME derivation the data/ script uses (the
header's own question number, the column name, or the column's position inside its block, which
data/moreira_2021_mobile_banking_brazil.py asserts on the first and last stems), and write()
asserts the item set and the resp set equal the staged response table in irw_output/ exactly.

Rights: all four are study-authored or study-adapted wording (stems searched verbatim, no
published source matched; see each provenance note), shipped on the deposit's own licence.
English in *_translated for kalenyuk_2026_* and moreira_2021_* is IRW's own translation.
"""
import csv
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent.parent          # automated_finding/
RESP_DIR = HERE / "irw_output"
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
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = OUT_DIR / f"{table}__items.csv"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS if translated else EN_COLS, quoting=csv.QUOTE_ALL,
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"{p.name}: {len(rows)} rows, {len(got)} items")


def rows_for(table, instrument, items, anchors, section=None, language=None, instructions="",
             instructions_tr=""):
    """items: {code: text | (text, text_en)}; anchors: {resp: label | (label, label_en)};
    section: {code: (section_id, prompt, prompt_en)}. One row per item x observed resp level."""
    levels = sorted(resp_of(table)["resp"].dropna().unique().tolist())
    out = []
    for code, txt in items.items():
        t, t_en = txt if isinstance(txt, tuple) else (txt, "")
        sid, sp, sp_en = (section or {}).get(code, (f"{table}_1", "", ""))
        for k in levels:
            lab = anchors.get(k, "")
            o, o_en = lab if isinstance(lab, tuple) else (lab, "")
            out.append({"table": table, "section_id": sid, "item": code, "instrument": instrument,
                        "language": language or "", "instructions": instructions, "section_prompt": norm(sp),
                        "item_text": norm(t), "correct_response": "", "option_text": norm(o), "resp": k,
                        "instructions_translated": instructions_tr, "section_prompt_translated": norm(sp_en),
                        "item_text_translated": norm(t_en), "option_text_translated": norm(o_en)})
    return out


def blocks(script):
    src = (HERE.parent / "data" / f"{script}.py").read_text(encoding="utf-8")
    m = re.search(r"^BLOCKS = (\{.*?\})\n# \(lo, hi\)", src, re.S | re.M)
    return eval(m.group(1))  # a literal dict in our own repo script


# ---------------------------------------------------------------------------------------------
def liu(src):
    """Dataverse HTPN6Q, CC0. The data file's own column headers are the full English stems,
    numbered 9-44; the code is "Q" + that number, as data/liu_2024_nev_digital_transformation.py
    derives it. The paper gives a five-point Likert scale, higher = more agreement, but no anchor
    wording, so option_text is blank. The deposit's only wording is English; the paper does not
    say which language the questionnaire was administered in."""
    d = pd.read_excel(Path(src) / "HTPN6Q" / "Dataset.xlsx", nrows=0)
    text = {}
    for c in d.columns:
        m = re.match(r"(?:PART II MAIN QUESTIONNAIRE - )?(\d+)\.\s*(.*)", str(c).strip())
        if m and int(m.group(1)) >= 9:
            text[f"Q{int(m.group(1))}"] = m.group(2)
    assert len(text) == 36
    inst = ("Digital transformation, network embeddedness, absorptive capacity and innovation performance "
            "questionnaire (Liu, Wang, Shi & Bao 2024)")
    for table, codes in blocks("liu_2024_nev_digital_transformation").items():
        write(table, rows_for(table, inst, {c: text[c] for c in codes}, {}), translated=False)


# ---------------------------------------------------------------------------------------------
KAL_TR = {
    "Q5": "5. To what extent does the university provide access to digital infrastructure? Rate each statement "
          "from 1 to 5 points, where 1 = does not provide at all and 5 = fully provides",
    "Q5_1": "Wi-Fi at the university is good and stable",
    "Q5_2": "Computer rooms with open access and stable Internet are available",
    "Q5_3": "Coworking spaces with open access and stable Internet are available",
    "Q5_4": "The university provides remote access to international research platforms",
    "Q10": "10. Rate how digitised the following processes are (where 1 = not digitised at all and 5 = fully "
           "digitised)",
    "Q10_1": "Document flow", "Q10_2": "Registration", "Q10_3": "Communication",
    "Q16": "16. On a scale of 1 to 5, how significant are these barriers to digitalisation for your university? "
           "(where 1 = not significant at all and 5 = very significant)",
    "Q16_1": "Funding", "Q16_2": "Technical base", "Q16_3": "Staff qualifications", "Q16_4": "Staff readiness",
    "Q20": "20. On a scale of 1 to 5, rate the level of interaction with business (1 = completely disagree, "
           "5 = completely agree)",
    "Q20_1": "The university systematically involves business in designing study programmes",
    "Q20_2": "Business takes part in teaching (lectures, cases, trainings)",
    "Q20_3": "There are joint R&D or applied projects",
    "Q20_4": "Students do internships in partner companies",
    "Q20_5": "Research results are commercialised",
    "Q21": "21. On a scale of 1 to 5, rate the level of interaction with government bodies (1 = completely "
           "disagree, 5 = completely agree)",
    "Q21_1": "The university takes part in developing development policies/strategies",
    "Q21_2": "There are joint projects with government bodies",
    "Q21_3": "Research results are used in public administration",
    "Q21_4": "The university is involved in reconstruction programmes",
    "Q21_5": "There is regular expert interaction with state bodies",
    "Q22": "22. On a scale of 1 to 5, rate the level of interaction in the university-business-government system "
           "(1 = completely disagree, 5 = completely agree)",
    "Q22_1": "There are joint university-business-government projects",
    "Q22_2": "The university acts as an intermediary between business and government",
    "Q22_3": "There are platforms (hubs, clusters) where all three parties interact",
    "Q22_4": "Innovative solutions are created jointly by the three sectors",
    "Q22_5": "The results of cooperation affect the economic development of the region",
}
# anchor 1 and anchor 5 per question, Ukrainian (read from the header) + English
KAL_ANCH = {
    "Q5": (r"1 - (зовсім не забезпечує), а 5 - (повністю забезпечує)", "does not provide at all", "fully provides"),
    "Q10": (r"1 - (зовсім не цифровізовані), а 5 - (повністю цифровізовані)", "not digitised at all",
            "fully digitised"),
    "Q16": (r"1 - (зовсім не суттєвий), а 5\s+- (дуже суттєвий)", "not significant at all", "very significant"),
    "Q20": (r"1 - (зовсім не погоджуюсь), 5 - (повністю погоджуюсь)", "completely disagree", "completely agree"),
    "Q21": (r"1 - (зовсім не погоджуюсь), 5 - (повністю погоджуюсь)", "completely disagree", "completely agree"),
    "Q22": (r"1 - (зовсім не погоджуюсь), 5 - (повністю погоджуюсь)", "completely disagree", "completely agree"),
}


def kalenyuk(src):
    """Zenodo 23395524, CC BY 4.0. Ukrainian Google Forms export; each grid column header is
    "<question>. <prompt with anchors> [<k>) <statement>]". Code = Q<question>_<k>, as
    data/kalenyuk_2026_smart_university.py derives it. The question goes in section_prompt (one
    section per question), the statement in item_text, the 1 and 5 anchors printed in the question
    in option_text (2-4 are unlabelled and stay blank). English is IRW's translation."""
    path = next((Path(src) / "23395524").glob("*.xlsx"))
    cols = list(pd.read_excel(path, nrows=0).columns)
    stem, prompt = {}, {}
    for c in cols:
        m = re.match(r"\s*(\d+)\.", str(c))
        s = re.search(r"\[(\d+)\)\s*(.*?)\]?\s*$", str(c), re.S)   # Q5_2's header is cut off before its "]"
        if m and s:
            q = f"Q{m.group(1)}"
            stem[f"{q}_{s.group(1)}"] = s.group(2)
            prompt[q] = str(c)[:str(c).index("[")]
    inst = "Survey on Smart University development and digital transformation (Kalenyuk & Tsymbal 2026)"
    for table, codes in blocks("kalenyuk_2026_smart_university").items():
        q = codes[0].rsplit("_", 1)[0]
        pat, a1_en, a5_en = KAL_ANCH[q]
        m = re.search(pat, prompt[q])
        assert m, (q, prompt[q])
        anchors = {1: (m.group(1), a1_en), 5: (m.group(2), a5_en)}
        items = {c: (stem[c], KAL_TR[c]) for c in codes}
        section = {c: (f"{table}_{q}", prompt[q], KAL_TR[q]) for c in codes}
        write(table, rows_for(table, inst, items, anchors, section, language="Ukrainian"), translated=True)


# ---------------------------------------------------------------------------------------------
def nguyen(src):
    """Mendeley jxggw8v8zc, CC BY 4.0. The workbook's Codebook sheet gives each item code
    (Variables) beside its English statement (Question) and the anchors (Code); the code is the data
    column name, kept by data/nguyen_2021_mobile_banking_vietnam.py, so the tie is by name. The
    deposited questionnaire (docx) is English and carries the Part C instruction; the deposit has no
    Vietnamese version and does not say which language respondents read."""
    cb = pd.read_excel(Path(src) / "jxggw8v8zc" / "Dataset_Mobile banking apps_Vietnam.xlsx", sheet_name="Codebook")
    cb = cb.dropna(subset=["Variables"])
    text = {str(v).strip(): q for q, v in zip(cb["Question"], cb["Variables"])}
    codes = cb.loc[cb["Variables"].astype(str).str.match(r"^[A-Z]+\d$"), "Code"].astype(str).str.strip().unique()
    assert len(codes) == 1 and codes[0].startswith("1 - Strongly disagree"), codes
    anchors = {1: "Strongly disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly agree"}
    x = zipfile.ZipFile(Path(src) / "jxggw8v8zc" / "Questionnaire_Mobile banking apps_Vietnam.docx").read(
        "word/document.xml").decode("utf-8")
    paras = [norm(re.sub(r"<[^>]+>", "", p)) for p in re.findall(r"<w:p[ >].*?</w:p>", x, re.S)]
    ins = next(p for p in paras if p.startswith("PART C."))
    ins = norm(re.sub(r"^PART C\.\s*", "", ins))   # verbatim; the docx's tick glyph is a symbol-font character
    inst = "Intention and recommendation to use mobile banking apps questionnaire (Nguyen 2021)"
    for table, cs in blocks("nguyen_2021_mobile_banking_vietnam").items():
        for c in cs:
            assert norm(text[c]) and norm(text[c]) in " ".join(paras), c   # same wording in the questionnaire
        write(table, rows_for(table, inst, {c: text[c] for c in cs}, anchors, instructions=ins),
              translated=False)


# ---------------------------------------------------------------------------------------------
MOR_TR = {
    "u01": "I think that using mobile banking leaves me susceptible to financial fraud",
    "u02": "I think the organisation of the mobile banking app menu is easy to understand",
    "u03": "I believe my mobile banking transaction information will not be lost during an online session.",
    "u04": "Learning to use mobile banking was easy for me",
    "u05": "I think that using mobile banking puts my privacy at risk",
    "u06": "I think that using mobile banking requires a lot of mental effort",
    "u07": "I believe that using mobile banking lets me carry out financial transactions more quickly",
    "u08": "I feel that mobile banking services guarantee the privacy of my financial information",
    "u09": "In my opinion, mobile banking is difficult to use",
    "u10": "Sometimes my financial institution's mobile banking system is down",
    "u11": "I believe that mobile banking guarantees that my financial information will not be tampered with by "
           "other people",
    "u12": "In my opinion, mobile banking offers no advantage compared with other banking service channels",
    "u13": "I think that using mobile banking lets me carry out financial transactions at a lower financial cost",
    "u14": "I fear that using mobile banking leaves my financial data vulnerable to unauthorised access",
    "u15": "I can use mobile banking at any time",
    "u16": "I fear that the mobile banking app will not carry out my financial operations correctly",
    "u17": "I believe that the mobile banking app's technologies protect my financial data",
    "u18": "I can use mobile banking from anywhere",
    "r01": "I think my financial institution provides good mobile banking services",
    "r02": "In the future, I intend to use my financial institution's mobile banking more than I do today",
    "r03": "I feel emotionally attached to my financial institution",
    "r04": "I intend to replace my financial institution's mobile banking with that of another financial institution",
    "r05": "I feel a sense of identification with my financial institution",
    "r06": "I think my financial institution cares about consumers",
    "r07": "I feel that the relationship with my financial institution is worth preserving",
    "r08": "I recommend my financial institution to friends, neighbours and relatives",
    "r09": "I think my financial institution thinks about consumers' interests",
    "r10": "I think my financial institution carries out all my requests well",
    "r11": "I think my financial institution is honest",
    "r12": "I intend to keep a long-term relationship with my financial institution",
    "r13": "I believe my financial institution keeps its promises",
    "r14": "I consider my financial institution the first choice for using mobile banking services",
    "r15": "I believe my financial institution meets its commitments",
}
MOR_PROMPT_TR = {
    "u": "8. Based on your perception of the quality of mobile banking services, rate on a scale from 1 (strongly "
         "disagree) to 5 (strongly agree) your level of agreement with each of the statements.",
    "r": "9. Based on your perception of your relationship with the financial institution that provides your mobile "
         "banking services, rate on a scale from 1 (strongly disagree) to 5 (strongly agree) your level of "
         "agreement with each of the statements.",
}


def moreira(src):
    """Mendeley p3r7njtr5b, CC BY 4.0. Portuguese survey export; each statement is its own column
    headed by its wording, after an empty section-header column (questions 8 and 9) whose text is the
    prompt with the anchors. Code = u01..u18 / r01..r15, the statement's position within its block,
    exactly as data/moreira_2021_mobile_banking_brazil.py assigns it (that script asserts the first
    and last stem of each block; this builder re-asserts them). English is IRW's translation."""
    cols = [str(c) for c in pd.read_excel(Path(src) / "p3r7njtr5b" / "Tabular data.xlsx", nrows=0).columns]
    q8 = next(i for i, c in enumerate(cols) if c.startswith("8. Segundo"))
    q9 = next(i for i, c in enumerate(cols) if c.startswith("9. Segundo"))
    stems = {f"u{k:02d}": cols[q8 + k] for k in range(1, 19)}
    stems.update({f"r{k:02d}": cols[q9 + k] for k in range(1, 16)})
    assert stems["u01"].startswith("Eu acho que usar o mobile banking me deixa") and \
        stems["u18"].startswith("Eu posso usar o mobile banking de qualquer lugar")
    assert stems["r01"].startswith("Eu acho que a minha instituição financeira provê") and \
        stems["r15"].startswith("Acredito que a minha instituição financeira cumpre com seus")
    prompts = {"u": cols[q8], "r": cols[q9]}
    for p in prompts.values():
        assert "1 (discordo fortemente) a 5 (concordo fortemente)" in p
    anchors = {1: ("discordo fortemente", "strongly disagree"), 5: ("concordo fortemente", "strongly agree")}
    inst = "Mobile banking utilitarian factors and relationship marketing questionnaire (Moreira 2021)"
    for table, codes in blocks("moreira_2021_mobile_banking_brazil").items():
        b = codes[0][0]
        items = {c: (stems[c], MOR_TR[c]) for c in codes}
        section = {c: (f"{table}_1", prompts[b], MOR_PROMPT_TR[b]) for c in codes}
        write(table, rows_for(table, inst, items, anchors, section, language="Portuguese"), translated=True)


if __name__ == "__main__":
    root = sys.argv[1]
    for f in (liu, kalenyuk, nguyen, moreira):
        f(root)
