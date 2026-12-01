#!/usr/bin/env python3
"""Item text for the repos sweep 2026-11-30 (automated_finding Step 3.5, built after the response
tables were final).

    python3 make_itemtext_repos_2026-11-30.py <src_root>

<src_root> holds one sub-directory per deposit with that deposit's files exactly as downloaded:
  289trw52t9/Data_BL_260406.xlsx                       (Mendeley 10.17632/289trw52t9; Codebook sheet)
  jz76m3mbbh/Survey and Statistical Result.xlsx        (Mendeley 10.17632/jz76m3mbbh)
  33181508/Data Penelitian 185 XYZ (Identitas Disamarkan).xlsx   (figshare 10.6084/m9.figshare.33181508)

Each builder ties text to the IRW item code by the SAME derivation the data/ script uses: the
column name the Codebook sheet lists beside each statement (tran), or the statement's position
among the item columns (nugroho: P01..P12, the workbook's own Uji Validitas numbering; saragih:
<block><k>, k = the number the header itself carries). write() asserts the item set and the resp
set equal the staged response table in irw_output/ exactly.

Rights: all three are study-authored wording (stems searched verbatim, no published source
matched; register rows TRAN-2026-BL, NUGROHO-2026-MICRO, SARAGIH-2026-XYZ), shipped on the
deposit's CC BY 4.0. English in *_translated for nugroho_2026_* and saragih_2026_* is IRW's own
translation.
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




def tran(src):
    p = Path(src) / "289trw52t9" / "Data_BL_260406.xlsx"
    cb = pd.read_excel(p, sheet_name="Codebook", header=None)
    note = norm(cb.iloc[1, 0])
    assert note.startswith("Note for Likert Scale values: 1 = SD (Strongly Disagree)"), note
    anchors = {1: "Strongly Disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly Agree"}
    for k, v in anchors.items():
        assert f"{k} = " in note and v in note, (k, v)
    lab = {norm(r[1]): norm(r[2]) for r in cb.itertuples(index=False) if str(r[1]).startswith("Q_")}
    assert len(lab) == 62
    for std, name in (("C", "context"), ("I", "input"), ("P", "process"), ("Pt", "product")):
        table = f"tran_2026_bl_{name}"
        items = {c: t for c, t in lab.items() if re.fullmatch(rf"Q_{std}\d_\d", c)}
        write(table, rows_for(table, "Blended learning teaching quality indicators (Tran 2026)", items, anchors),
              translated=False)


NUGROHO_EN = {
    "P01": "I know what microplastics are",
    "P02": "I often see content, information, or other forms of media communication that discuss microplastics",
    "P03": "I actively take part in communities or activities that support environmentally friendly behaviour",
    "P04": "I feel that microplastics have harmful effects on the environment and human health",
    "P05": "I have taken action to reduce plastic use in my daily life",
    "P06": "I care about the problem of microplastics in the environment",
    "P07": "I am used to bringing my own container when I am out of the house",
    "P08": "I often use my own water bottle when buying drinks outside",
    "P09": "I tend to choose environmentally friendly products when shopping",
    "P10": "I take part in environmental clean-up activities such as community work or river clean-ups",
    "P11": "I follow or support campaigns on reducing microplastics",
    "P12": "I sort plastic waste for recycling",
}


def nugroho(src):
    p = Path(src) / "jz76m3mbbh" / "Survey and Statistical Result.xlsx"
    d = pd.read_excel(p, sheet_name="Form Responses 1")
    stems = [norm(c) for c in d.columns[7:19]]
    codes = [f"P{i:02d}" for i in range(1, 13)]
    assert stems[0] == "Saya mengetahui apa yang dimaksud dengan mikroplastik"
    assert stems[-1] == "Saya memilah sampah plastik untuk didaur ulang"
    items = {c: (s, NUGROHO_EN[c]) for c, s in zip(codes, stems)}
    for table, keep in (("nugroho_2026_microplastic_content", codes[:6]),
                        ("nugroho_2026_sustainable_consumption", codes[6:])):
        write(table, rows_for(table, "Microplastic content and sustainable consumption questionnaire (Nugroho 2026)",
                              {c: items[c] for c in keep}, {}, language="id"), translated=True)


SARAGIH_EN = {
    "CSR1": "I consider that XYZ shows concern for social impact through the development of its electric vehicles.",
    "CSR2": "I have the impression that XYZ is a multinational company that complies with the laws and regulations in Indonesia.",
    "CSR3": "From my point of view as a consumer, XYZ competes fairly and ethically with other car brands in Indonesia.",
    "CSR4": "I feel that XYZ is fairly open and trustworthy in providing information about the safety and specifications of its cars.",
    "CI1": "I believe that XYZ is a credible company brand whose commitments can be relied on.",
    "CI2": "I feel that XYZ has the potential to maintain its presence in the Indonesian electric vehicle industry in the long term.",
    "CI3": "I often see positive reviews of the XYZ brand in the mass media and on social media.",
    "CI4": "In my opinion, XYZ is trying to build an image as a future-oriented electric vehicle company",
    "TI1": "I see XYZ regularly introducing technology updates or new features in its electric vehicles.",
    "TI2": "I consider XYZ very quick to bring in the latest electric vehicle technology relevant to consumer expectations.",
    "TI3": "I believe that XYZ's core technological innovations (such as the battery or e-platform) are superior to those of competing electric vehicle brands.",
    "TI4": "I am confident that the new technology applied in XYZ's electric cars is always of high quality and reliable.",
    "CR1": "I see XYZ as one of the companies seriously developing the future of electric vehicles.",
    "CR2": "I feel that XYZ's reputation in Indonesia is still growing in the eyes of the public.",
    "CR3": "I consider that the XYZ name is beginning to hold a fairly well-known position in the competition among electric vehicle brands.",
    "CR4": "I consider that XYZ's reputation can be one of the factors that help the company compete in the electric vehicle industry in the future.",
}


def saragih(src):
    p = Path(src) / "33181508" / "Data Penelitian 185 XYZ (Identitas Disamarkan).xlsx"
    d = pd.read_excel(p)
    stems = [norm(c) for c in d.columns[7:23]]
    pref = {"CSR": "csr", "CI": "corporate_image", "TI": "tech_innovation", "CR": "corporate_reputation"}
    for b, (k, name) in enumerate(pref.items()):
        table = f"saragih_2026_{name}"
        items = {}
        for j in range(4):
            s = stems[4 * b + j]
            m = re.match(r"(\d)\.\s*(.*)", s)
            assert m and int(m.group(1)) == j + 1, s
            items[f"{k}{j + 1}"] = (m.group(2), SARAGIH_EN[f"{k}{j + 1}"])
        write(table, rows_for(table, "Corporate reputation questionnaire for electric vehicle brand XYZ (Saragih 2026)",
                              items, {}, language="id"), translated=True)


if __name__ == "__main__":
    root = sys.argv[1]
    for f in (tran, nugroho, saragih):
        f(root)
