#!/usr/bin/env python3
"""Item text for the 2026-12-16b lane: the deposits whose wording is in the deposit itself.

Usage: make_itemtext_2026-12-16e.py <raw_root> <resp_dir> <held_dir>
  raw_root  folder holding the downloaded deposits (100 bauwens, 093 hartmann, 168 zhang, 252 sarker, 102 weil,
            063 li, 050 dewara, 106 alqerem), as fetched by the data/ scripts
  resp_dir  the response CSVs exactly as uploaded (item codes and resp values are checked against them)
  held_dir  where tables on hold are written (Dropbox data/itemtext/, not the upload folder)

Every table's item text is looked up by its own code in the deposit's labels (SPSS variable labels, the Qualtrics
export's question-text row, the column headers, the YouGov codebook plus the report's topline questionnaire), except
dewara, whose four six-item blocks are mapped by printed order (the data's BS1-6 / BP1-6 / GI1-6 / CA1-6 against the
order of the Operationalization Table). Unlabelled scale midpoints carry no option_text.
"""
import csv
import glob
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pyreadstat

AF = Path(__file__).resolve().parent.parent
RAW, RESP, HELD = (Path(a) for a in sys.argv[1:4])
OUT = AF / "itemtext_output"
COLS = ["table", "section_id", "subscale", "item", "instrument", "instructions", "section_prompt", "item_text",
        "correct_response", "option_text", "resp"]
LOG = []


def ws(s):
    s = "" if s is None else str(s)
    if "â€" in s:
        s = s.encode("cp1252", errors="ignore").decode("utf-8", errors="ignore")
    return re.sub(r"\s+", " ", s).strip()


def emit(table, instrument, items, options, ship=True, prompt="", instructions="", subscale=None, continuous=False):
    """items: {code: text}; options: {resp: text} for all items, or {code: {resp: text}}."""
    resp = pd.read_csv(RESP / f"{table}.csv", usecols=["item", "resp"])
    codes = list(dict.fromkeys(resp["item"].astype(str)))
    assert set(codes) == set(items), (table, sorted(set(codes) ^ set(items)))
    rows = []
    for code in sorted(codes, key=lambda c: list(items).index(c)):
        p = prompt(code) if callable(prompt) else prompt
        base = dict(table=table, section_id=f"{table}_1", subscale=(subscale or {}).get(code, ""), item=code,
                    instrument=instrument, instructions=instructions, section_prompt=ws(p),
                    item_text=ws(items[code]), correct_response="")
        if continuous:  # slider: every observed value, unlabelled (the pilch_2021_preventive_vas precedent)
            for v in sorted(int(x) for x in resp["resp"].dropna().unique()):
                rows.append({**base, "option_text": "", "resp": v})
            continue
        opts = options.get(code, options) if code in options else options
        seen = sorted(resp.loc[resp["item"].astype(str) == code, "resp"].dropna().unique())
        assert set(int(v) for v in seen) <= set(opts), (table, code, seen, sorted(opts))
        for v in sorted(opts):
            rows.append({**base, "option_text": ws(opts[v]), "resp": int(v)})
    dest = OUT if ship else HELD
    dest.mkdir(parents=True, exist_ok=True)
    cols = COLS if any(r["subscale"] for r in rows) else [c for c in COLS if c != "subscale"]
    rows = [{c: r[c] for c in cols} for r in rows]
    with open(dest / f"{table}__items.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)
    LOG.append((table, "SHIP" if ship else "HOLD", len(codes), len(rows)))


def unnum(lab):
    """'1 Not concerned at all' -> 'Not concerned at all'; a bare '2' -> '' (unlabelled point)."""
    lab = ws(lab)
    return "" if re.fullmatch(r"\d+", lab) else re.sub(r"^\d+\s+", "", lab)


AGREE7 = {1: "Strongly disagree", 2: "Disagree", 3: "Somewhat disagree", 4: "Neutral", 5: "Somewhat agree",
          6: "Agree", 7: "Strongly agree"}

# ---------------------------------------------------------------- bauwens_2022 (Zenodo 7153449, CC BY 4.0)
_, m1 = pyreadstat.read_sav(str(RAW / "100" / "ScaleConstruction_B_Raw.sav"), metadataonly=True)
_, m3 = pyreadstat.read_sav(str(RAW / "100" / "Study3_DLI_raw.sav"), metadataonly=True)
_, m2 = pyreadstat.read_sav(str(RAW / "100" / "Study2_DLI_raw.sav"), metadataonly=True)
L1, L2, L3 = m1.column_names_to_labels, m2.column_names_to_labels, m3.column_names_to_labels
assert m3.variable_value_labels["ELED1"] == {float(k): v for k, v in AGREE7.items()}
B = "bauwens_2022_"
DLI_INSTR = ("Digital Leadership Inventory (DLI), Bauwens (2022), item pool as administered in the three validation "
             "studies (Zenodo 10.5281/zenodo.7153449)")
DLI = {"NET": "dli_networked", "OP": "dli_open", "PL": "dli_participative", "ADA": "dli_adaptive_agility",
       "PRA": "dli_proactive_agility", "TR": "dli_leader_trust", "DS": "dli_digital_skills", "ARE": "dli_adaptation"}
for pre, name in DLI.items():
    t = B + name
    codes = pd.read_csv(RESP / f"{t}.csv", usecols=["item"])["item"].unique()
    items, sub = {}, {}
    for c in sorted(codes, key=lambda c: int(re.sub(r"\D", "", c))):
        lab = L1.get(c) or L2.get(c)  # study 1's code system; NET/OP/PL/TR come from study 1 or 2 alike
        head, stem = re.split(r"\s*-\s*", ws(lab), maxsplit=1)
        items[c], sub[c] = stem, head
    emit(t, DLI_INSTR, items, AGREE7, prompt="My supervisor...", subscale=sub)

S3 = {"ELED": ("e_leadership", False, "E-leadership competencies, Roman, Van Wart, Wang, Liu, Kim & McCarthy (2019), "
               "Public Administration Review, as administered by Bauwens (2022) study 3"),
      "LEF": ("leader_effectiveness", False, "Leader effectiveness items (block administered with MLQ-style "
              "laissez-faire items), as administered by Bauwens (2022) study 3"),
      "LAF": ("laissez_faire", False, "Laissez-faire leadership, MLQ-style items (Bass & Avolio), as administered by "
              "Bauwens (2022) study 3"),
      "EN": ("engagement", False, "Utrecht Work Engagement Scale, ultra-short form (UWES-3), Schaufeli et al. (2019)"),
      "EX": ("exhaustion", False, "Maslach Burnout Inventory - General Survey, exhaustion items (3)"),
      "PU": ("tech_usefulness", False, "TAM perceived usefulness, Davis (1989), adapted to work technology"),
      "PE": ("tech_ease_of_use", False, "TAM perceived ease of use, Davis (1989), adapted to work technology"),
      "OL": ("techno_overload", False, "Technostress creators, Tarafdar, Tu, Ragu-Nathan & Ragu-Nathan (2007): "
             "techno-overload"),
      "IV": ("techno_invasion", False, "Technostress creators, Tarafdar et al. (2007): techno-invasion"),
      "CP": ("techno_complexity", False, "Technostress creators, Tarafdar et al. (2007): techno-complexity"),
      "IN": ("techno_insecurity", False, "Technostress creators, Tarafdar et al. (2007): techno-insecurity"),
      "UN": ("techno_uncertainty", False, "Technostress creators, Tarafdar et al. (2007): techno-uncertainty"),
      "LF": ("inhib_literacy", False, "Technostress inhibitors, Ragu-Nathan, Tarafdar, Ragu-Nathan & Tu (2008): "
             "literacy facilitation"),
      "SP": ("inhib_tech_support", False, "Technostress inhibitors, Ragu-Nathan et al. (2008): technical support "
             "provision"),
      "IF": ("inhib_involvement", False, "Technostress inhibitors, Ragu-Nathan et al. (2008): involvement "
             "facilitation"),
      "RECYL": ("recycling", True, "Recycling attitude statements, as administered by Bauwens (2022) study 3 "
                "(Zenodo 10.5281/zenodo.7153449)")}
BLOCK_NAMES = ("Effectiveness + Laissez-faire", "Technostressors", "Technostressinhibitors")
for pre, (name, ship, instr) in S3.items():
    t = B + "s3_" + name
    codes = pd.read_csv(RESP / f"{t}.csv", usecols=["item"])["item"].unique()
    items, prompt = {}, ""
    for c in sorted(codes, key=lambda c: int(re.sub(r"\D", "", c))):
        lab = ws(L3[c])
        head, stem = lab.rsplit(" - ", 1)
        items[c] = stem
        prompt = "" if head in BLOCK_NAMES else head
    emit(t, instr, items, AGREE7, ship=ship, prompt=prompt)

# ---------------------------------------------------------------- hartmann_2026_bev (Zenodo 22035301, CC BY 4.0)
_, mh = pyreadstat.read_sav(str(RAW / "093" / "26 BEV health claims.sav"), metadataonly=True)
H = {"climate_concern": "climate change concern", "air_pollution_concern": "air pollution concern",
     "intention": "intention to buy an electric vehicle", "barriers": "perceived barriers to electric vehicles",
     "health_orientation": "health orientation"}
for name, what in H.items():
    t = "hartmann_2026_bev_" + name
    codes = pd.read_csv(RESP / f"{t}.csv", usecols=["item"])["item"].unique()
    items = {c: mh.column_names_to_labels[c] for c in codes}
    opts = {c: {int(k): unnum(v) for k, v in mh.variable_value_labels[c].items()} for c in codes}
    emit(t, f"Battery electric vehicle health-claims survey, Hartmann (2026), {what} items (Zenodo "
         "10.5281/zenodo.22035301)", items, opts)

# ---------------------------------------------------------------- zhang_2019_ai (Dataverse SGFRYA, CC0)
rmd = (RAW / "168" / "ai_public_opinion_us_2018_report_dataverse.Rmd").read_text(encoding="utf-8").splitlines()


def section(anchor, n):
    i = next(k for k, l in enumerate(rmd) if anchor in l)
    return [ws(l) for l in rmd[i:i + n]]


def bullets(lines, pat):
    out = []
    for l in lines:
        mm = re.match(pat, l)
        if mm:
            out.append(mm)
    return out


ZI = "Artificial Intelligence: American Attitudes and Trends survey (YouGov, June 2018), Zhang & Dafoe (2019), " \
     "Appendix B topline questionnaire"
risk_lines = section("{#global_risks}", 320)
risks = []
for l in risk_lines:
    mm = re.match(r"^- \*\*(.+?)\*\*: (.+)$", l) or re.match(r"^(Harmful consequences of artificial intelligence "
                                                               r"\(AI\)): (.+)$", l)
    if mm:
        risks.append(f"{mm.group(1)}: {mm.group(2)}")
    if l.startswith("QUESTION:"):
        break
assert len(risks) == 15, len(risks)
risk_intro = ("We want to get your opinion about global risks. A \"global risk\" is an uncertain event or condition "
              "that, if it happens, could cause a significant negative impact for at least 10 percent of the world's "
              "population. That is at least 1 in 10 people around the world could experience a significant negative "
              "impact. You will be asked to consider 5 potential global risks.")
_norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
assert _norm(risk_intro) in _norm(" ".join(risk_lines)), "risk intro not verbatim in the Rmd"
LIKELY7 = {1: "Very unlikely: less than 5% chance", 2: "Unlikely: 5-20% chance", 3: "Somewhat unlikely: 20-40% chance",
           4: "Equally likely as unlikely: 40-60% chance", 5: "Somewhat likely: 60-80% chance",
           6: "Likely: 80-95% chance", 7: "Very likely: more than 95% chance"}
CONF4 = {1: "A great deal of confidence", 2: "A fair amount of confidence", 3: "Not too much confidence",
         4: "No confidence"}
IMP4 = {1: "Very important", 2: "Somewhat important", 3: "Not too important", 4: "Not at all important"}
cb = subprocess.run(["pdftotext", "-layout", str(RAW / "168" / "YALE0065_CODEBOOK.pdf"), "-"], capture_output=True,
                    text=True, check=True).stdout


def cb_desc(name):
    mm = re.search(r"Name:\s+" + re.escape(name) + r"\s*\n\f?Description:\s*(.+?)\s+Count\s+Code", cb, re.S)
    return ws(mm.group(1))


# the codebook's per-variable description must name the same risk / actor / challenge as the list position
for k in range(1, 16):
    assert " ".join(cb_desc(f"Q1_risks_{k}").lower().split()[-2:]) in risks[k - 1].split(":")[0].lower(), k
emit("zhang_2019_ai_risk_likelihood", ZI, {f"Q1_{k}": risks[k - 1] for k in range(1, 16)}, LIKELY7,
     instructions=risk_intro,
     prompt="What is the likelihood of [INSERT GLOBAL RISK] happening globally within the next 10 years? Please use "
            "the slider to indicate your answer. 0% chance means it will certainly not happen and 100% chance means "
            "it will certainly happen.")
emit("zhang_2019_ai_risk_impact", ZI, {f"Q2_{k}": risks[k - 1] for k in range(1, 16)},
     {1: "Minimal", 2: "Minor", 3: "Moderate", 4: "Severe", 5: "Catastrophic"}, instructions=risk_intro,
     prompt="If [INSERT GLOBAL RISK] were to happen, what would be the size of the negative impact for several "
            "countries or industries within the next 10 years?")


def actor_list(anchor, n):
    lines = section(anchor, 40)
    out = []
    for l in lines[3:]:
        if l.startswith("ANSWER CHOICES"):
            break
        if l.startswith("- Explainer") or not l or l.startswith("[") or l.startswith("**"):
            continue
        out.append(re.sub(r"^- ", "", l))
    assert len(out) == n, (anchor, out)
    return out


dev = actor_list("{#trustdevai}", 15)
man = actor_list("{#trustmanageai}", 13)
for k in range(1, 16):
    assert cb_desc(f"Q6_org_{k}").split()[0].lower() in dev[k - 1].lower().replace("an ", "") or k in (7,), (k, dev)
emit("zhang_2019_ai_conf_develop", ZI, {f"Q6_{k}": dev[k - 1] for k in range(1, 16)}, CONF4,
     prompt="How much confidence, if any, do you have in each of the following to develop AI in the best interests "
            "of the public?")
emit("zhang_2019_ai_conf_manage", ZI, {f"Q7_{k}": man[k - 1] for k in range(1, 14)}, CONF4,
     prompt="How much confidence, if any, do you have in each of the following to manage the development and use "
            "of AI in the best interests of the public?")
gov = [f"{mm.group(2)}: {mm.group(3)}" for mm in bullets(section("{#govchallenges}", 60),
                                                           r"^- \*\*\[(.+?)\] (.+?)\*\*: (.+)$")]
assert len(gov) == 13
for k in range(1, 14):
    # the description after the colon must match the codebook's; the codebook titles challenge 5 "Make autonomous
    # vehicles safe" where the report's questionnaire has "Make sure autonomous vehicles are safe" (report text kept)
    d = cb_desc(f"Q8_challenge_{k}")
    if ": " in d:
        assert gov[k - 1].split(": ", 1)[1].startswith(d.split(": ", 1)[1][:20]), k
    else:  # codebook description cut before the colon
        assert gov[k - 1].startswith(d[:40]), k
gov_intro = "We would like you to consider some potential policy issues related to AI. Please consider the following:"
emit("zhang_2019_ai_challenge_us", ZI, {f"Q8_{k}": gov[k - 1] for k in range(1, 14)}, LIKELY7, instructions=gov_intro,
     prompt="In the next 10 years, how likely do you think it is that this AI governance challenge will impact large "
            "numbers of people in the U.S.?")
emit("zhang_2019_ai_challenge_world", ZI, {f"Q9_{k}": gov[k - 1] for k in range(1, 14)}, LIKELY7,
     instructions=gov_intro,
     prompt="In the next 10 years, how likely do you think it is that this AI governance challenge will impact large "
            "numbers of people around the world?")
emit("zhang_2019_ai_challenge_importance", ZI, {f"Q10_{k}": gov[k - 1] for k in range(1, 14)}, IMP4,
     instructions=gov_intro,
     prompt="In the next 10 years, how important is it for tech companies and governments to carefully manage the "
            "following challenge?")
coop = [re.sub(r"^- ", "", l) for l in section("{#uschinacoop}", 20) if l.startswith("- ") and "chance" not in l
        and "know" not in l]
assert len(coop) == 5, coop
for k in range(1, 6):
    assert coop[k - 1].startswith(cb_desc(f"Q14_issue_{k}")[:30]), k
emit("zhang_2019_ai_us_china_coop", ZI, {f"Q14_{k}": coop[k - 1] for k in range(1, 6)}, LIKELY7,
     prompt="For the following issues, how likely is it that the U.S. and China can cooperate?")

# ---------------------------------------------------------------- sarker_2025 (Zenodo 17764567, CC BY 4.0)
sf = glob.glob(str(RAW / "252" / "*.csv"))
assert len(sf) == 1
sh = pd.read_csv(sf[0], header=None, nrows=2, dtype=str)
SQ = dict(zip(sh.iloc[0], sh.iloc[1]))
LIKE = {1: "Not like me at all", 2: "Not much like me", 3: "Somewhat like me", 4: "Mostly like me",
        5: "Very much like me"}
IMP = {1: "Extremely unimportant", 2: "Unimportant", 3: "Neither important nor unimportant", 4: "Important",
       5: "Extremely important"}
LIK = {1: "Very unlikely", 2: "Unlikely", 3: "Neither likely nor unlikely", 4: "Likely", 5: "Very likely"}
SI = "Grit and wellness-hotel survey (part 2), Ohio University, Sarker (2025) (Zenodo 10.5281/zenodo.17764567)"
SAR = {"grit": ("Q17", LIKE, False, "Short Grit Scale (Grit-S, 8 items), Duckworth & Quinn (2009)"),
       "resilience": ("Q20", LIKE, False, "Connor-Davidson Resilience Scale, 10-item form (CD-RISC-10), Campbell-Sills & "
                      "Stein (2007)"),
       "protection_motivation": ("Q27", LIKE, True, SI), "imp_room_wellness": ("Q21", IMP, True, SI),
       "imp_wellness_facilities": ("Q22", IMP, True, SI), "imp_health_safety": ("Q23", IMP, True, SI),
       "wellness_stay_intention": ("Q18", LIK, True, SI), "willingness_to_pay": ("Q24", LIK, True, SI),
       "word_of_mouth": ("Q25", LIK, True, SI)}
for name, (q, opts, ship, instr) in SAR.items():
    t = "sarker_2025_" + name
    codes = pd.read_csv(RESP / f"{t}.csv", usecols=["item"])["item"].unique()
    items, prompt = {}, ""
    for c in sorted(codes, key=lambda c: int(c.split("_")[1])):
        head, stem = ws(SQ[c]).split(" - ", 1)
        items[c], prompt = stem, head
    emit(t, instr, items, opts, ship=ship, prompt=prompt)

# ---------------------------------------------------------------- weil_2023 (Zenodo 7806601, CC BY 4.0)
wh = pd.read_excel(RAW / "102" / "Scientific Literacy Covid Risk Data.xlsx", header=None, nrows=2)
sec = wh.iloc[0].ffill()
WI = "Scientific literacy and COVID-19 risk survey, Weil, McHugh & Castellani (2023) (Zenodo 10.5281/zenodo.7806601)"
for name, section_name, pre, n, ship, instr in [
        ("science_knowledge", "Scientific Knowledge Questions", "k", 15, False,
         "Oxford scale of scientific literacy knowledge items (Durant, Evans & Thomas 1989; Miller 1998), true/false "
         "statements rated for truth"),
        ("vaccine_hesitancy", "Vaccine Hesitancy Questions", "v", 15, True, WI),
        ("covid_risk", "COVID Risk Questions", "r", 5, True, WI)]:
    cols = [wh.iloc[1, j] for j in range(wh.shape[1]) if sec[j] == section_name][:n]
    items, prompt = {}, ""
    for k, txt in enumerate(cols, 1):
        head, stem = ws(txt).split(" - ", 1)
        items[f"{pre}{k:02d}"], prompt = stem, head
    t = "weil_2023_" + name
    if name == "covid_risk":
        emit(t, instr, items, {}, prompt=prompt, continuous=True)
    else:  # Qualtrics codes 6-10 recoded 1-5; the deposit carries no anchor labels
        emit(t, instr, items, {v: "" for v in range(1, 6)}, ship=ship, prompt=prompt)

# ---------------------------------------------------------------- li_2025_hanfu (PLOS ONE S3, CC BY 4.0)
lh = [ws(c) for c in pd.read_excel(RAW / "063" / "pone.0337228.s003.xlsx", nrows=0).columns][3:]
assert len(lh) == 22
LI = {"culture": 3, "quality": 3, "service": 3, "cocreate": 3, "page": 4, "social": 3, "intent": 3}
LT = {"culture": "culture", "quality": "product_quality", "service": "customer_service", "cocreate": "cocreation",
      "page": "page_design", "social": "social_media", "intent": "purchase_intention"}
k = 0
for pre, n in LI.items():
    items = {}
    for j in range(1, n + 1):
        items[f"{pre}{j}"] = lh[k]
        k += 1
    ship = pre != "intent"
    instr = ("Consumer purchase intention evaluation scale for modern Hanfu, Li, Ding, Wu & Ye (2025), PLOS ONE "
             "e0337228, Table 9" + ("" if ship else "; purchase-intention items taken from cited published scales "
                                     "(refs 83-85)"))
    emit("li_2025_hanfu_" + LT[pre], instr, items, {1: "Strongly disagree", **{v: "" for v in range(2, 7)},
                                                    7: "Strongly agree"}, ship=ship)

# ---------------------------------------------------------------- dewara_2026 (Zenodo 20513791, CC BY 4.0)
DW = ["Employees in this business have the skills required to run daily operations effectively.",
      "Employees can handle different tasks when needed in the business.",
      "Products/services are designed based on the needs of target customers.",
      "The business adopts new ideas to follow market developments.",
      "The business offers products/services that are different from competitors.",
      "The business consistently delivers high-quality service to customers.",
      "Our business generates profits consistently.",
      "We can control operational costs effectively.",
      "Our business has enough cash to support daily operations.",
      "We can reduce unnecessary expenses in our business.",
      "Our business has many returning customers.",
      "Customers are satisfied with our products.",
      "The owner considers environmental impact when planning business activities.",
      "The manager prioritizes environmentally friendly actions in business decisions.",
      "The business selects suppliers that provide environmentally friendly materials.",
      "Customer preferences influence the business to reduce environmental impact.",
      "The business uses equipment that reduces energy consumption.",
      "The business uses materials that are recyclable or biodegradable.",
      "The innovations we apply are easy to implement within our limited resources.",
      "Our products/services have unique characteristics compared to competitors.",
      "Our product/service prices are competitive compared to similar businesses.",
      "We can modify prices when facing strong competition.",
      "Our business delivers products/services on time.",
      "We quickly adapt to market trends."]
DSUB = ["Internal Capability Strategy"] * 2 + ["Market-Oriented Strategy"] * 2 + ["Competitive Value Strategy"] * 2 + \
       ["Financial Performance"] * 2 + ["Operational Performance"] * 2 + ["Customer Performance"] * 2 + \
       ["Green Leadership Orientation"] * 2 + ["Green Collaboration"] * 2 + ["Green Technology Adoption"] * 2 + \
       ["Differentiation Advantage"] * 2 + ["Cost Advantage"] * 2 + ["Operational Advantage"] * 2
pdf = subprocess.run(["pdftotext", str(RAW / "050" / "Operationalization Table of Variables.pdf"), "-"],
                     capture_output=True, text=True, check=True).stdout
flat = re.sub(r"[\s\-]+", "", pdf)
pos = [flat.find(re.sub(r"[\s\-]+", "", s)) for s in DW]
assert all(p >= 0 for p in pos), [s for s, p in zip(DW, pos) if p < 0]
dh = list(pd.read_excel(RAW / "050" / "Respondents Data.xlsx", nrows=0).columns)
assert dh == [f"{p}{i}" for p in ("BS", "BP", "GI", "CA") for i in range(1, 7)], dh
for b, (pre, name) in enumerate([("BS", "business_strategy"), ("BP", "business_performance"),
                                 ("GI", "green_innovation"), ("CA", "competitive_advantage")]):
    items = {f"{pre}{i}": DW[b * 6 + i - 1] for i in range(1, 7)}
    sub = {f"{pre}{i}": DSUB[b * 6 + i - 1] for i in range(1, 7)}
    emit("dewara_2026_" + name, "Green innovation and SME competitive advantage questionnaire, Dewara (2026), "
         "Operationalization Table of Variables (Zenodo 10.5281/zenodo.20513791)", items, {v: "" for v in range(1, 6)},
         subscale=sub)

# ---------------------------------------------------------------- alqerem_2025 (Zenodo 16206724, CC BY 4.0)
_, ma = pyreadstat.read_sav(str(RAW / "106" / "train - Copy.sav"), metadataonly=True)
for name, pre, n, ship, instr in [
        ("vl_functional", "F", 5, False, "Vaccine literacy scale, functional items, after the HLVa-IT (Biasio et al.), "
         "as administered by Al-Qerem (2025)"),
        ("vl_interactive", "I", 9, False, "Vaccine literacy scale, interactive-critical items, after the HLVa-IT "
         "(Biasio et al.), as administered by Al-Qerem (2025)"),
        ("vaccine_attitudes", "v", 6, True, "Attitudes to vaccination among adults with asthma, Al-Qerem (2025) "
         "(Zenodo 10.5281/zenodo.16206724)")]:
    codes = [f"{pre}{i}" for i in range(1, n + 1)]
    items = {c: ma.column_names_to_labels[c].rstrip("*").strip() for c in codes}
    opts = {c: {int(k): v for k, v in ma.variable_value_labels[c].items() if v} for c in codes}
    emit("alqerem_2025_" + name, instr, items, opts, ship=ship)

for r in LOG:
    print(*r, sep="\t")
