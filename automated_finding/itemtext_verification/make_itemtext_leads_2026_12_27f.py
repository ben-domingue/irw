"""Item text for the tables of the leads pass 2026-12-27f (OSF).

Run from automated_finding/ after the data/ scripts: python3 -I itemtext_verification/make_itemtext_leads_2026_12_27f.py
Wording read from the labels of the raw files in runs/raw_cache, or from the wording files of the same deposits (WORDS, downloaded once).
Documents are read with pandoc; every stem is found by the item code printed beside it.
"""
import hashlib
import os
import re
import site
import subprocess
import sys
import urllib.request

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402
import pyreadstat  # noqa: E402

RAW = "runs/raw_cache/"
WORDS = {
    "sample_A.docx": ("https://osf.io/download/c2ym3/", "56d30c07e60611c2c838a5e034ba70addbbf406a396e8a648226180efc615dac"),
    "sample_B.docx": ("https://osf.io/download/2rnpa/", "a1da418293c501382316e191c8d021e72e6099770bec9d3b807c3167dcdcb605"),
    "sample_C.docx": ("https://osf.io/download/s67fg/", "72b1fc3b054efd3e6a247d2572262ee3bfa079a2920a613a615c77620bcc5f0f"),
    "sample_D.docx": ("https://osf.io/download/8xb5q/", "28499cf88c7738375da01f317ae6f5eb36f9ca5bdab87136ad5236c21867db26"),
    "nehyba_codebook.csv": ("https://osf.io/download/6ade69010ae753181b13fe44/", "92ce14d7a2f54fce62d53dff231c3bb92484103961c9bd251443eae3ab67ed62"),
    "ssq_export.csv": ("https://osf.io/download/gsq67/", "c03c714c797f9a57bb4941e714080b574947ff30107d5f840fd037852350088e"),
}


def words(name):
    url, sha = WORDS[name]
    path = RAW + "itemtext_27f/" + name
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def one(x):
    return " ".join(str(x).split())


COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text", "correct_response", "option_text", "resp"]


def build(table, instrument, stems, options, language="English", instructions=None, prompt=None, section=None, key=None):
    """stems {item: wording}; options {resp: label or None} or a function of the item."""
    r = pd.read_csv(f"irw_output/{table}.csv")
    have = set(r["item"])
    assert have <= set(stems), (table, have - set(stems))
    rows = []
    for i in [i for i in stems if i in have]:
        opt = options(i) if callable(options) else options
        seen = set(r.loc[r["item"] == i, "resp"])
        assert seen <= set(opt), (table, i, seen - set(opt))
        for v in sorted(opt):
            rows.append({"table": table, "section_id": f"{table}_{section(i) if section else 1}", "item": i, "instrument": instrument, "language": language, "instructions": instructions,
                         "section_prompt": prompt(i) if callable(prompt) else prompt, "item_text": stems[i], "correct_response": (key or {}).get(i), "option_text": opt[v], "resp": v})
    out = pd.DataFrame(rows, columns=COLS)
    out.to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(have), "items")


def ends(lo, hi, a, b):
    """Answer options lo..hi with a label on the two end points only."""
    return {v: a if v == lo else b if v == hi else None for v in range(lo, hi + 1)}


# --- 254qe: surveys of Neumann, "- wording (code)"
doc = {}
for s in "ABCD":
    text = subprocess.run(["pandoc", "-t", "plain", "--wrap=none", words(f"sample_{s}.docx")], capture_output=True, text=True, check=True).stdout
    doc[s] = {m[2]: one(m[1]) for m in re.finditer(r"^-\s+(.*\S)\s*\((\w+)\)\s*$", text, re.M)}
FREQ = "Below is a collection of statements and emotional states about your everyday experience. Using the scale provided please indicate how often you experience each of the following statements or emotional states. Please answer according to what really reflects your experiences rather than what you think your experiences should be. Please treat each {} separately from every other {}."
build("neumann_2021_fomo_pool", "Fear of missing out (FOMO) scale, item pool (Neumann)", doc["A"], {1: "Never", 2: "Rarely", 3: "Sometimes", 4: "Often", 5: "Very often"}, instructions=FREQ.format("item", "item"))
build("neumann_2021_fomo_33", "Fear of missing out (FOMO) scale, 33 items (Neumann)", doc["B"], ends(1, 5, "Never", "Very often"), instructions=FREQ.format("statement", "statement"))
# The data files renamed the four blocks of the final scale; the numbers and the block sizes (5, 5, 5, 4) are the same.
BLOCK = {"inclusion": "socialdisconnect_in", "exclusion": "socialdisconnect_ex", "overthinking": "regretanticipation", "experiences": "experientialenvy"}
final = {re.sub(r"fomo_([a-z]+)_", lambda m: f"fomo_{BLOCK[m[1]]}_", k): v for k, v in doc["C"].items() if k.startswith("fomo_")}
build("neumann_2021_fomo_19", "Fear of missing out (FOMO) scale, 19 items (Neumann)", final, ends(1, 5, "Never", "Very often"), instructions=FREQ.format("statement", "statement"))
BB = "Please indicate your level of agreement or disagreement with each of the following statements:"
build("neumann_2021_bisbas", "BIS/BAS scales", doc["B"], ends(1, 4, "Strongly disagree", "Strongly agree"), instructions=BB)
build("neumann_2021_bisbas_fffs", "BIS/BAS scales", doc["C"], ends(1, 4, "Strongly disagree", "Strongly agree"), instructions=BB)
IMAGE = {"positive": ("How POSITIVE does this image make you feel?", "Not at all positive", "Very positive"), "negative": ("How NEGATIVE does this image make you feel?", "Not at all negative", "Very negative"),
         "arousal": ("How AROUSING OR EXCITING is this image in your opinion?", "Not at all arousing", "Very arousing"), "fomo": ("How likely is it that seeing this image makes you experience FEAR OF MISSING OUT (FOMO)?", "Not likely at all", "Very likely")}
for word, (question, a, b) in IMAGE.items():
    items = sorted(set(pd.read_csv(f"irw_output/neumann_2021_image_{word}.csv")["item"]))
    build(f"neumann_2021_image_{word}", "Ratings of potential Instagram posts (Neumann)", {i: question for i in items}, ends(1, 10, a, b), section=lambda i: items.index(i) + 1,
          prompt=lambda i: "[Image: {} ({} image)]".format(i.split("_")[0], "FOMO" if "Experimental" in i else "control"))

# --- 3yhrz: the column names are the adjectives
have = sorted(set(pd.read_csv("irw_output/spark_2020_trait_adjectives.csv")["item"]))
build("spark_2020_trait_adjectives", "Trait adjectives for extraversion and neuroticism", {i: i for i in have}, {v: None for v in range(1, 6)})
have = sorted(set(pd.read_csv("irw_output/spark_2020_forecasted_affect.csv")["item"]))
build("spark_2020_forecasted_affect", "Forecasted affect", {i: i.replace("AFB_", "") for i in have}, {v: None for v in range(1, 6)})

# --- 462bf
d, m = pyreadstat.read_sav(RAW + "shevlin_2021_phq9_gad7/" + os.listdir(RAW + "shevlin_2021_phq9_gad7")[0], metadataonly=True)
lab = {k: one(v) for k, v in m.column_names_to_labels.items() if v}
for table, name in (("phq9", "Patient Health Questionnaire-9 (PHQ-9)"), ("gad7", "Generalized Anxiety Disorder-7 (GAD-7)")):
    build("shevlin_2021_" + table, name, lab, {0: "Not at all", 1: "Several days", 2: "More than half the days", 3: "Nearly every day"}, language="English; Spanish; Italian")

# --- 4hx9y, experiment 2: four of the six questions have labels
d, m = pyreadstat.read_sav(RAW + "ejelov_2020_norm_attribution/" + [f for f in os.listdir(RAW + "ejelov_2020_norm_attribution") if "2" in f][0], metadataonly=True)
stems = {c: one(m.column_names_to_labels.get(c) or "") or None for c in m.column_names if c.startswith("DV_")}
build("ejelov_2020_choice_exp2", "Choice between regular and eco-certified products", stems, lambda i: {v: (one(m.variable_value_labels[i].get(float(v), "")) if v in (1, 7) else None) if i in m.variable_value_labels else None for v in range(1, 8)})

# --- exhs6: codebook
book = pd.read_csv(words("nehyba_codebook.csv")).set_index("variable")["description"]
strip = lambda p: {k: one(re.sub(r"\((AI users|shown after[^)]*|PHQ-4[^)]*)\)$", "", v)).split("by AI: ")[-1] for k, v in book.items() if re.fullmatch(p, k)}
build("nehyba_2026_ai_grief", "AI grief scale (Nehyba 2026)", strip(r"B\d+"), {0: "never", 1: "rarely", 2: "sometimes", 3: "often", 4: "very often"})
build("nehyba_2026_phq4", "Patient Health Questionnaire-4 (PHQ-4)", strip(r"P\d"), {0: "not at all", 1: "several days", 2: "more than half the days", 3: "nearly every day"})
build("nehyba_2026_unrecognized_loss", "Unrecognized loss (Nehyba 2026)", strip(r"C\d+"), ends(1, 5, "strongly disagree", "strongly agree"))
build("nehyba_2026_ai_ambivalence", "Ambivalence about AI at work (Nehyba 2026)", strip(r"D\d+"), ends(1, 5, "strongly disagree", "strongly agree"))
build("nehyba_2026_ai_losses", "Losses because of AI (Nehyba 2026)", strip(r"loss_A\d+"), {0: "not marked", 1: "marked"}, prompt="Taken away or weakened by AI")
build("nehyba_2026_ai_gains", "Gains because of AI (Nehyba 2026)", strip(r"gain_A\d+"), {0: "not marked", 1: "marked"}, prompt="Given or strengthened by AI")

# --- jndga
F = RAW + "morenobella_2019_org_diversity/"
_, a = pyreadstat.read_sav(F + "study_1.sav", metadataonly=True)
_, b = pyreadstat.read_sav(F + "study_2.sav", metadataonly=True)
la, lb = ({k: one(v).lstrip("-. ") for k, v in x.column_names_to_labels.items() if v} for x in (a, b))
build("morenobella_2019_diversity_study1", "Estimated distribution of employees in the organization", {f"diversity_{i}": la[f"diversity_{i}"].replace(":", " - ") for i in range(1, 5)},
      lambda i: ends(1, 7, *la[i].split(":")))
build("morenobella_2019_diversity_study2", "Estimated distribution of employees in the organization", {f"diversity_{i}": lb[f"diversity_{i}"] for i in range(1, 5)}, lambda i: ends(1, 7, b.variable_value_labels[i][1.0], b.variable_value_labels[i][7.0]))
ATT = ["desire", "opport1", "opport2", "work", "invest", "dure"]
build("morenobella_2019_org_attitudes", "Attitudes toward the organization", {i: la[i] for i in ATT}, lambda i: ends(1, 7, one(a.variable_value_labels[i][1.0]), one(a.variable_value_labels[i][7.0])))
build("morenobella_2019_minority_feeling", "Feeling of belonging to a minority or majority", {f"Min_{i}": lb[f"Min_{i}"] for i in (1, 2, 3)}, ends(1, 7, "A minority group", "A majority group"))

# --- qaeh3: first data row of the Qualtrics export
q = pd.read_csv(words("ssq_export.csv"), nrows=1, encoding="utf-8-sig", low_memory=False).iloc[0]
split = lambda c: [one(x) for x in str(q[c]).split(" - ", 1)]
def tsom(table, name, items, options):
    build("tsomokos_2025_" + table, name, {i: split(i)[1] for i in items}, options, instructions=split(items[0])[0])
tsom("social_safety", "Social Safety Questionnaire (SSQ), initial item pool", [f"SSQ{i}" for i in range(1, 41)], {1: "Strongly Disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly Agree"})
tsom("mspss", "Multidimensional Scale of Perceived Social Support (MSPSS)", [f"S{i}" for i in range(1, 13)], {1: "Very Strongly Disagree", 2: "Disagree", 3: "Mildly Disagree", 4: "Neutral", 5: "Mildly Agree", 6: "Agree", 7: "Very Strongly Agree"})
tsom("everyday_discrim", "Everyday Discrimination Scale (EDS)", [f"EDS_frequency_{i}" for i in range(1, 11)], {1: "Never", 2: "Less than once a year", 3: "A few times a year", 4: "A few times a month", 5: "At least once a week", 6: "Almost everyday"})
tsom("identity_strength", "Importance of social identities", [f"p_idstrength_{i}" for i in range(1, 7)], {v: None for v in range(1, 6)})
tsom("political_ideology", "Political ideology", [f"p_political_ideol_{i}" for i in range(1, 4)], {1: "strongly liberal", 2: None, 3: None, 4: "moderate", 5: None, 6: None, 7: "strongly conservative"})

# --- quxa3
_, m = pyreadstat.read_sav(RAW + "domenechrodriguez_2022_askg/data.sav", metadataonly=True)
def askg(table, name, prefix, n):
    parts = {f"{prefix}_{i}": one(m.column_names_to_labels[f"{prefix}_{i}"]).split(" - ", 1) for i in range(1, n + 1)}
    assert len({p[0] for p in parts.values()}) == 1
    opt = {int(v): None if re.fullmatch(r"\d", one(t)) else re.sub(r"^\d ", "", one(t)) for v, t in m.variable_value_labels[f"{prefix}_1"].items()}
    build("domenechrodriguez_2022_" + table, name, {i: p[1] for i, p in parts.items()}, opt, instructions=parts[f"{prefix}_1"][0])
askg("askg_pool", "Awareness, Skills, and Knowledge - General (ASK-G), item pool", "Q33", 84)
askg("group_discrim", "Perceived discrimination against social groups", "Q5", 16)
askg("group_feelings", "Feelings toward social groups", "Q7", 16)

# --- sxmgu
_, m = pyreadstat.read_sav(RAW + "ansah_2021_ethics/data.sav", metadataonly=True)
lab = {k: one(v) for k, v in m.column_names_to_labels.items() if v}
for table, name in (("knowledge", "Knowledge of ethics in healthcare"), ("attitude", "Attitudes toward ethics in healthcare"), ("practice", "Ethical practice"), ("information_sources", "Sources of information on ethics"), ("barriers", "Barriers to ethical practice")):
    build("ansah_2021_ethics_" + table, name, lab, lambda i: {int(v): one(t) for v, t in m.variable_value_labels[i].items()})
