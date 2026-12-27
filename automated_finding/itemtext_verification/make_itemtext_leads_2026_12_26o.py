"""Item text for 20 tables of the leads pass 2026-12-26o.

Run from automated_finding/ after the data/ scripts: python3 -I itemtext_verification/make_itemtext_leads_2026_12_26o.py
Wording read from the raw files in runs/raw_cache where they hold it; the rest is typed from the source named at each block.
"""
import glob
import site
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402

COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "instructions_translated", "section_prompt", "item_text", "item_text_translated", "correct_response", "option_text", "option_text_translated", "resp"]


def build(table, instrument, stems, options, language, instructions=None, english=None, options_en=None, instructions_en=None):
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
                         "instructions_translated": instructions_en, "item_text": text, "item_text_translated": (english or {}).get(i), "option_text": opt[v], "option_text_translated": (options_en or {}).get(v), "resp": v})
    out = pd.DataFrame(rows, columns=COLS)
    drop = [c for c in COLS if c.endswith("_translated") and out[c].isna().all()] + ([] if language else ["language"])
    out.drop(columns=drop).to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(stems), "items")


def cache(script):
    return glob.glob(f"runs/raw_cache/{script}/*")[0]


def ends(lo, hi, a, b):
    return {v: a if v == lo else b if v == hi else None for v in range(lo, hi + 1)}


# Altman et al. (2024): names of the words from the README
words = dict(Sad="Sad", Low="Low", Dep="Depressed", Down="Down", Wor="Worry", Tense="Tense", Uneasy="Uneasy", Anx="Anxiety", Nerv="Nervous", Peace="Peaceful", Calm="Calm", Cont="Content", Joy="Joy", Satis="Satisfied", Over="Overjoyed", Happy="Happy")
build("altman_2024_exclusion_mood", "Mood ratings, 16 words (Altman et al. 2024)", words,
      ends(1, 9, "This adjective is very inaccurate as a self-description", "This adjective is very accurate as a self-description"), "English")

# Orounla et al. (2025): sheet "metadata" of the file
m = pd.read_excel(cache("orounla_2025_covid_risk"), sheet_name="metadata", header=None)[0].dropna()
text = {}
for line in m:
    code, _, rest = str(line).partition(":")
    rest = " ".join(rest.split())
    if code.startswith(("Risk_", "Affective_", "Trust_")):
        stem, _, tail = rest.rpartition("(Categorical variable with ")
        anchors = tail.split(" modalities")[1].lstrip(": ").rstrip("?) ")
        text[code] = (" ".join(stem.split()) + ("?" if tail.rstrip().endswith("?") else ""), [a[0].upper() + a[1:] for a in anchors.split(" to ")], int(tail[0]))
for name, start, label in (("feeling", "Risk_Feeling_", "Risk as feeling, 9 items"), ("analysis", "Risk_Analysis_", "Risk as analysis, 3 items"), ("attitude", "Affective_At_", "Affective attitude, 4 items"), ("trust", "Trust_", "Trust, 3 items")):
    sub = {k: v for k, v in text.items() if k.startswith(start)}
    build("orounla_2025_covid_risk_" + name, label + " (Orounla et al. 2025, after Savadori & Lauriola 2021)", {k: v[0] for k, v in sub.items()}, lambda i: ends(1, text[i][2], *text[i][1]), None)

# Schunter et al. (2022): SPSS labels
import pyreadstat  # noqa: E402
_, meta = pyreadstat.read_sav(cache("schunter_2022_vetstudents"))
items = [f"phq0{i}u" for i in range(1, 10)]
build("schunter_2022_vetstudents_phq9", "Patient Health Questionnaire (PHQ-9)", {c: meta.column_names_to_labels[c].split(": ", 1)[1] for c in items},
      {int(k): v for k, v in meta.variable_value_labels["phq01u"].items()}, "German")

# Midorikawa et al. (2021): the seven retained items in Tables 1 and 2 of Ahorsu et al. (2020), CC BY 4.0; answers from the article
fcv = ["I am most afraid of coronavirus-19.", "It makes me uncomfortable to think about coronavirus-19.", "My hands become clammy when I think about coronavirus-19.", "I am afraid of losing my life because of coronavirus-19.",
       "When watching news and stories about coronavirus-19 on social media, I become nervous or anxious.", "I cannot sleep because I\u2019m worrying about getting coronavirus-19.", "My heart races or palpitates when I think about getting coronavirus-19."]
AGREE5 = {1: "Strongly disagree", 2: "Disagree", 3: "Neither agree nor disagree", 4: "Agree", 5: "Strongly agree"}
build("midorikawa_2021_fcv19s", "Fear of COVID-19 Scale (FCV-19S)", {f"FCV{i}": t for i, t in enumerate(fcv, 1)}, AGREE5, "Japanese")

# Rich et al. (2021): sheets "Variables" and "Formats" of the file
v = pd.read_excel(cache("rich_2021_hdrcare"), sheet_name="Variables").set_index("Variable")["Label"].to_dict()
EFFORT = {1: "Is not possible, even with much effort", 2: "Requires much effort", 3: "Requires moderate effort", 4: "Requires little effort", 5: "Occurs naturally without effort"}
SATIS = {1: "Very dissatisfied", 2: "Somewhat dissatisfied", 3: "Neither satisfied nor dissatisfied", 4: "Somewhat satisfied", 5: "Very satisfied"}
for name, start, opt, label in (("care", "care_", EFFORT, "HDR CARE Scale, inpatient version"), ("satisfaction", "pce_sat_", SATIS, "Satisfaction with the unit"), ("space", "space_", AGREE5, "Adequacy of space"), ("wayfinding", "way_", AGREE5, "Finding the way")):
    build("rich_2021_hdrcare_" + name, label + " (Rich et al. 2021)", {k: " ".join(t.split()) for k, t in v.items() if k.startswith(start)}, opt, "English")

# Bushuven et al. (2020): headings of the file, taken in the same order as in the data script
cols = [" ".join(str(c).split()) for c in pd.read_excel(cache("bushuven_2020_handhygiene"), nrows=1).columns]


def block(first, n, code):
    i = cols.index(first)
    return {f"{code}{k}": cols[i + k - 1] for k in range(1, n + 1)}


COMP = {0: "do not agree", 1: "poor agree", 2: "partially agree", 3: "fair agree", 4: "complete agree"}
FREQ = {1: "in 99% of cases", 2: "in 75-99% of cases", 3: "in 25-75% of cases", 4: "in less than 25% of cases", 5: "never"}
b = "bushuven_2020_handhygiene_"
build(b + "self", "Own competence in hand hygiene, 6 items (Bushuven et al. 2020)", block("I conduct hand hygiene if indicated in a situation", 6, "self"), COMP, "German")
build(b + "others", "Competence of others in hand hygiene, 11 items (Bushuven et al. 2020)", block("Fellow students conduct hand hygiene if indicated in a situation", 11, "others"), COMP, "German")
build(b + "when", "Hand disinfection in 12 situations (Bushuven et al. 2020)", block("Before greeting a patient with a handshake (WHO-1)", 12, "when"), FREQ, "German", "In the following situations I conduct hygienic hand disinfection")
build(b + "speakup", "Correcting other people, 8 groups (Bushuven et al. 2020)", block("Visitors", 8, "speakup"), FREQ, "German", "If I perceive an error in hygienic hand disinfection I correct other persons")

# Loeffler et al. (2025): German wording in the second row of the file; English of the stressors from Table 2 of the article; PHQ-4 answers and English from the PHQ family's own forms
d = pd.read_excel(cache("loeffler_2025_borderhealth"), nrows=1)
word = lambda p: {c: str(d[c].iloc[0]).split(": ", 1)[1] for c in d.columns if c.startswith(p)}  # noqa: E731
days = {1: "\u00dcberhaupt nicht", 2: "An einzelnen Tagen", 3: "An mehr als der H\u00e4lfte der Tage", 4: "Beinahe jeden Tag"}
days_en = {1: "Not at all", 2: "Several days", 3: "More than half the days", 4: "Nearly every day"}
en = ["Feeling nervous, anxious or on edge", "Not being able to stop or control worrying", "Little interest or pleasure in doing things", "Feeling down, depressed, or hopeless"]
build("loeffler_2025_borderhealth_phq4", "Patient Health Questionnaire-4 (PHQ-4)", word("RE02_"), days, "German", english=dict(zip(word("RE02_"), en)), options_en=days_en)
en = ["Interactions with patients and relatives", "Patient illness, suffering, death and/or suicide of patients", "Expectations of patients", "Available time", "Workload", "Physical exertion", "Responsibility for medical decisions",
      "Social expectations placed on healthcare professionals", "Teamwork", "Hierarchies", "Personnel availability", "Administrative expense", "Technological changes (e.g., new diagnostic tools)", "Appreciation", "Financial reward"]
build("loeffler_2025_borderhealth_stressors", "Work-related stressors, 15 items (Loeffler et al. 2025)", word("RE09_"), {k: None for k in range(1, 7)}, "German", english=dict(zip(word("RE09_"), en)),
      options_en=ends(1, 6, "Strongly disagree", "Strongly agree"), instructions_en="I feel burdened by the following work-related stress factors")

# Hennessey et al. (2021): SPSS labels, without the note "winsorized"; the label on Donald Trump is cut short in the file
_, meta = pyreadstat.read_sav(cache("hennessey_2021_protest"))
stems = {}
for c, t in meta.column_names_to_labels.items():
    if c.startswith("Recall_items_") and c.endswith("w"):
        t = t.strip().removesuffix("winsorized").strip().removesuffix("#").strip().strip("-").strip()
        stems[c] = t.replace("references to Donald", "references to Donald Trump") + ("" if t.endswith("?") else "?")
build("hennessey_2021_protest", "Recall of a protest video, 15 counts (Hennessey et al. 2021)", stems, None, "English")

# Martinelli & Veltri (2022): S1 Table (English translation of the Italian questions)
NOVAC, VAC = "Imagine the child would have NOT received any vaccination: ", "Imagine now that all mandatory and recommended vaccinations had been administer to the child: "
risk = {"severity": ("In your opinion, how dangerous vaccine preventable diseases are?", "Absolutely harmless", "Absolutely harmful"),
        "suscept1": ("Generally, the child would easily get sick",), "suscept2": ("Generally, the child would be exposed in this period to get a vaccine preventable disease",),
        "likelyhoodNT": (NOVAC + "How likely do you think it is that the child would get a vaccine preventable disease?", "Absolutely unlikely", "Absolutely likely"),
        "feelingNT1": ("Without any vaccination, I feel the child could contract a vaccine preventable disease",), "feelingNT2": ("Without any vaccination, I feel the child would be vulnerable to vaccine preventable diseases.",),
        "likelyhoodT": (VAC + "How likely do you think it is that the child would get a vaccine preventable disease?", "Absolutely unlikely", "Absolutely likely"),
        "feelingT1": ("Having received all vaccinations, I feel the child could contract a vaccine preventable disease.",), "feelingT2": ("Having received all vaccinations, I feel the child would be vulnerable to vaccine preventable diseases",),
        "regret1": ("If I would vaccinate the child, and he/she would develop side effects, I would regret my decision to vaccinate him/her.",), "regret2": ("If I would not vaccinate the child, and he/she would develop a vaccine preventable disease, I would regret my decision not to vaccinate him/her.",),
        "psideeff": ("How likely do you think it is that vaccinations might cause collateral effects?", "Absolutely unlikely", "Absolutely likely"),
        "sevsideeff": ("How severe you think that vaccination's collateral effects could be?", "Absolutely mild", "Absolutely severe")}
build("martinelli_2022_vaccines_risk", "Perceived risk of diseases and of vaccination (Martinelli & Veltri 2022)", {k: t[0] for k, t in risk.items()}, lambda i: ends(1, 7, *(risk[i][1:] or ("Completely disagree", "Completely agree"))), "Italian",
      "Imagine you have to take care of a child, today, in Italy.")
build("martinelli_2022_vaccines_confidence", "Confidence in vaccination (Martinelli & Veltri 2022)", dict(consafe="Vaccines are safe", coneff="Vaccines are effective", concont="Vaccines are adequately controlled before being commercialized",
      condoc="I trust my doctor's indications on vaccines", conscie="I trust the scientific community about vaccinations", concoll="Information about collateral effects are openly discussed by official authorities"), ends(1, 7, "Completely disagree", "Completely agree"), "Italian",
      "Could you indicate, in a scale from 1 to 7, where 1 corresponds to \"Completely disagree\" and 7 to \"Completely agree\", how much you agree or disagree with these statements?")
