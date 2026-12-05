#!/usr/bin/env python3
"""Item text for the repos sweep 2026-12-02 (automated_finding Step 3.5, built after the response
tables were final).

    python3 make_itemtext_repos_2026-12-02.py <src_root>

<src_root> holds one sub-directory per deposit with that deposit's files exactly as downloaded:
  4vrmr6d86g/459 - fomal.xlsx                    (Mendeley 10.17632/4vrmr6d86g)
  273p5pc7hd/Dataset on the Influence Of ... Financial Products.xlsx   (Mendeley 10.17632/273p5pc7hd)
  24357653/ATT979_Codebook.csv                   (Zenodo 10.5281/zenodo.24357653)
  14728929/Dataset AI Influencer_Impulsive Buying.xlsx   (Zenodo 10.5281/zenodo.14728929)

Each builder ties text to the IRW item code by the SAME derivation the data/ script uses: the code
that opens each header (tang: "OAC1 <stem>"), the codebook's Variable column (safarina), or the
stem's position among the item columns (tania: the paper's Table 1 order SML1..IU5; rumangkit:
AIC1-8, PV1-4, PEA1-6, IB1-4 in column order). write() asserts the item set and the resp set equal
the staged response table in irw_output/ exactly.

Rights: all four are study-authored wording (stems searched verbatim, no published source matched;
tang's place dependence/affect/identity items are rewritten around "Nanling", not copied from
Williams & Vaske 2003, which is public domain in any case). Register rows TANG-2026-NANLING,
TANIA-2025-INVAPP, SAFARINA-2026-ISLINV, RUMANGKIT-2025-AIINF (ship), shipped on each deposit's
CC BY 4.0. English in *_translated is the depositor's for safarina_2026_* (ATT979_Codebook.csv) and
IRW's own for tania_2025_* and rumangkit_2025_*.
"""
import csv
import re
import sys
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


def rows_for(table, instrument, items, anchors, language=None):
    """items: {code: text | (text, text_en)}; anchors: {resp: label | (label, label_en)}.
    One row per item x observed resp level."""
    levels = sorted(resp_of(table)["resp"].dropna().unique().tolist())
    out = []
    for code, txt in items.items():
        t, t_en = txt if isinstance(txt, tuple) else (txt, "")
        for k in levels:
            lab = anchors.get(k, "")
            o, o_en = lab if isinstance(lab, tuple) else (lab, "")
            out.append({"table": table, "section_id": f"{table}_1", "item": code, "instrument": instrument,
                        "language": language or "", "instructions": "", "section_prompt": "",
                        "item_text": norm(t), "correct_response": "", "option_text": norm(o), "resp": k,
                        "instructions_translated": "", "section_prompt_translated": "",
                        "item_text_translated": norm(t_en), "option_text_translated": norm(o_en)})
    return out


def tang(src):
    d = pd.read_excel(Path(src) / "4vrmr6d86g" / "459 - fomal.xlsx")
    items = {}
    for c in d.columns:
        m = re.match(r"(OAC\d|CAC\d|PD\d|PAF\d|PI\d|VAL\d|EXP\d) (.+)", norm(c))
        if m:
            items[m.group(1)] = m.group(2)
    assert len(items) == 49
    pref = {"objective_authenticity": "OAC", "constructive_authenticity": "CAC", "place_dependence": "PD",
            "place_affect": "PAF", "place_identity": "PI", "conservation_valence": "VAL",
            "conservation_expectancy": "EXP"}
    for name, p in pref.items():
        table = f"tang_2026_{name}"
        keep = {c: t for c, t in items.items() if re.fullmatch(rf"{p}\d", c)}
        write(table, rows_for(table, "Heritage authenticity, place attachment and conservation questionnaire (Tang 2026)",
                              keep, {}), translated=False)


TANIA_CODES = ([f"SML{i}" for i in range(1, 5)] + [f"DGL{i}" for i in range(1, 5)] + [f"FLC{i}" for i in range(1, 5)]
               + [f"INV{i}" for i in range(1, 5)] + [f"PV{i}" for i in range(1, 4)] + [f"FA{i}" for i in range(1, 7)]
               + [f"FSE{i}" for i in range(1, 6)] + [f"IU{i}" for i in range(1, 6)])
TANIA_EN = [
    "I feel that influencers say or give factual and honest information when investing with investment applications",
    "Influencers' knowledge has influenced me to invest with investment applications",
    "Influencers share information that suggests I use mobile investment applications",
    "I use investment applications because of the influence of learning from social media content",
    "I can look for information about investing with applications from various online sources",
    "The use of digital information can track economic developments to support investment",
    "With digital market information, decision-making becomes faster",
    "Digital information helps me understand new features in investment applications",
    "I have knowledge about investment",
    "I know where to get information about investment",
    "I have the ability to use investment products",
    "I have the ability to allocate my personal budget",
    "I am interested in exploring new mobile investment technology",
    "If I hear about a new mobile investment technology, I will look for ways to experiment with it",
    "Technological progress makes getting the latest information easier",
    "Technological progress makes investing easier",
    "I believe that online capital market investment platforms will not misuse my personal information without my permission",
    "I am confident of the security of my personal and financial information when using online capital market investment platforms",
    "I trust transactions made through mobile stock trading platforms",
    "I feel that knowing about personal financial management helps me a great deal",
    "Joining an investment application is a wise investment decision",
    "I am interested in investing money",
    "It is important to think about or plan personal finances",
    "I feel that using online capital market investment platforms is a wise idea",
    "I have a positive attitude towards using mobile investment platforms",
    "I am confident I can carry out online financial services",
    "I can easily carry out financial activities in the application",
    "I am confident about investing online",
    "I have the ability to use the features of online finance",
    "I have the devices needed to carry out online financial activities",
    "I will often invest in the stock market with an investment application",
    "I intend to keep using mobile investment applications in the future",
    "I intend to invest using a digital investment application",
    "I will recommend that others invest",
    "I expect to keep using online capital market investment platforms",
]


def tania(src):
    p = next((Path(src) / "273p5pc7hd").glob("*.xlsx"))
    d = pd.read_excel(p, sheet_name="Form Responses 1")
    stems = [norm(c) for c in d.columns[12:47]]
    assert len(stems) == len(TANIA_CODES) == len(TANIA_EN) == 35
    assert stems[0].startswith("Saya merasa bahwa Influencer") and stems[-1].startswith("Saya berharap untuk terus")
    items = {c: (s, e) for c, s, e in zip(TANIA_CODES, stems, TANIA_EN)}
    # paper, section 3: "1 represents 'strongly disagree' and 4 represents 'strongly agree'" (English only)
    anchors = {1: ("", "Strongly disagree"), 4: ("", "Strongly agree")}
    blocks = {"social_media_literacy": "SML", "digital_literacy": "DGL", "financial_literacy": "FLC",
              "innovativeness": "INV", "privacy": "PV", "financial_attitude": "FA",
              "fintech_self_efficacy": "FSE", "intention_to_use": "IU"}
    for name, pre in blocks.items():
        table = f"tania_2025_{name}"
        keep = {c: t for c, t in items.items() if re.fullmatch(rf"{pre}\d", c)}
        write(table, rows_for(table, "Digital literacy and intention to use investment applications questionnaire (Tania & Tjhin 2025)",
                              keep, anchors, language="id"), translated=True)


def safarina(src):
    cb = pd.read_csv(Path(src) / "24357653" / "ATT979_Codebook.csv", encoding="utf-8-sig")
    anchors = {1: ("", "Strongly disagree"), 5: ("", "Strongly agree")}
    lik = cb[cb["Values"].astype(str).str.startswith("1 = strongly disagree")]
    assert len(lik) == 35, len(lik)
    pref = {"functional_value": "FV", "social_value": "SV", "emotional_value": "EMV", "epistemic_value": "EPV",
            "conditional_value": "CV", "islamic_fin_literacy": "IFL", "financial_inclusion": "FI",
            "choice_behaviour": "CB"}
    for name, p in pref.items():
        table = f"safarina_2026_{name}"
        keep = {r.Variable: (r["Original item (Indonesian)"], r["Description (English)"])
                for _, r in lik.iterrows() if re.fullmatch(rf"{p}\d", r.Variable)}
        write(table, rows_for(table, "Islamic investment consumption values questionnaire (Safarina, Mariyanti & Amran 2026)",
                              keep, anchors, language="id"), translated=True)


RUMANGKIT_EN = [
    "I feel AI influencers have an attractive appearance",
    "I feel AI influencers are attractive in promoting products/services",
    "I feel AI influencers are amazing",
    "I feel AI influencers are charismatic",
    "I feel AI influencers give information with complete honesty",
    "I can trust advertisements for products/services that use AI influencers",
    "I feel AI influencers have good product knowledge",
    "I feel AI influencers have reliable information",
    "In general, the products/services offered by AI influencers are my preference",
    "In general, the products/services offered by AI influencers are of good quality",
    "In general, the products/services offered by AI influencers are more prestigious",
    "In general, the products/services offered by AI influencers are ideal for me",
    "AI influencers impress me",
    "AI influencers give me a unique shopping experience",
    "AI influencers can help me when I am about to buy a product/service",
    "Seeing advertisements with AI influencers is really fun",
    "AI influencers have a great influence on shopping behaviour",
    "AI influencers can stir my feelings",
    "When I see an advertisement featuring an AI influencer, it appeals to me to make an unplanned purchase",
    "When I see content from an AI influencer, I am interested in buying",
    "I sometimes find it hard to hold back the urge to buy something advertised by an AI influencer",
    "I sometimes buy something I want rather than based on need",
]
RUMANGKIT_CODES = ([f"AIC{i}" for i in range(1, 9)] + [f"PV{i}" for i in range(1, 5)] + [f"PEA{i}" for i in range(1, 7)]
                   + [f"IB{i}" for i in range(1, 5)])


def rumangkit(src):
    p = next((Path(src) / "14728929").glob("*.xlsx"))
    d = pd.read_excel(p, sheet_name="Form Responses 1")
    stems = [norm(c) for c in d.columns[7:29]]
    assert len(stems) == len(RUMANGKIT_CODES) == len(RUMANGKIT_EN) == 22
    assert stems[0].startswith("Saya merasa AI Influencer memiliki penampilan")
    items = {c: (s, e) for c, s, e in zip(RUMANGKIT_CODES, stems, RUMANGKIT_EN)}
    blocks = {"ai_influencer_traits": "AIC", "perceived_value": "PV", "positive_emotional_appeal": "PEA",
              "impulsive_buying": "IB"}
    for name, pre in blocks.items():
        table = f"rumangkit_2025_{name}"
        keep = {c: t for c, t in items.items() if re.fullmatch(rf"{pre}\d", c)}
        write(table, rows_for(table, "AI influencer and impulsive buying questionnaire (Rumangkit 2025)",
                              keep, {}, language="id"), translated=True)


if __name__ == "__main__":
    root = sys.argv[1]
    for f in (tang, tania, safarina, rumangkit):
        f(root)
