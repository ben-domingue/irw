"""Item text for the second 2026-12-26 repository sweep (16 tables).

Run from automated_finding/ after the data scripts, with the source files in runs/raw/<key>/.
Usage: python3 itemtext_verification/make_itemtext_sweep_2026_12_26b.py
"""
import glob
import re

import pandas as pd

OUT = "itemtext_output"
COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text", "correct_response",
        "option_text", "resp", "instructions_translated", "section_prompt_translated", "item_text_translated", "option_text_translated"]
AGREE = ["Strongly disagree", "Somewhat disagree", "Neither agree nor disagree", "Somewhat agree", "Strongly agree"]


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


# Finnish forests: rows 0 and 1 of the workbook hold the question and the statement of each column
h = pd.read_excel(src("17157949", "xlsx"), header=None, nrows=2)
strong = dict(enumerate(["Not at all", "To some extent", "Strongly", "Very strongly"], 1))
name = "Survey on human-forest relationships and happiness in Finland"
build("manojsanthi_2025_forest_happy", name, {f"H{i}": h[c][1] for i, c in enumerate(range(106, 123), 1)}, strong, instructions=h[106][0])
build("manojsanthi_2025_forest_unfavourable", name, {f"U{i}": h[c][1] for i, c in enumerate(range(124, 139), 1)}, strong, instructions=h[124][0])
vis = {f"{p}_{h[c][1].strip().lower()}": (c, k) for k, (p, a) in enumerate((("F", 3), ("C", 64)), 1) for c in range(a, a + 4)}
build("manojsanthi_2025_forest_visits", name, {i: h[c][1] for i, (c, _) in vis.items()},
      dict(enumerate(["Very rarely, if ever", "A few times during the season", "Once a week", "A few times a week", "Almost daily"], 1)),
      sections={i: (k, h[3 if k == 1 else 64][0]) for i, (_, k) in vis.items()})

# moral judgment: codebook.csv, Polish and English
c = pd.read_csv(src("25061983", "codebook.csv"), sep=";", encoding="utf-8-sig").set_index("variable")
c = c.loc[[f"MJ{i:02d}" for i in range(1, 10)]]
build("woropaykubalewska_2026_moral_judgment", "Moral judgment of the vignette character, 9 items", c["item_text_pl"].to_dict(),
      {1: "zdecydowanie się nie zgadzam", 2: None, 3: None, 4: None, 5: "zdecydowanie się zgadzam"}, language="Polish",
      stems_en=c["item_text_en"].to_dict(), options_en={1: "strongly disagree", 5: "strongly agree"})

# Canggu: column headings 11-32 of the first sheet
q = list(pd.read_excel(src("29604929", "xlsx"), sheet_name=0).columns[10:32])
none5 = {i: None for i in range(1, 6)}
build("amanda_2025_overtourism", "Overtourism questionnaire, Canggu", {f"O{i}": t for i, t in enumerate(q[:10], 1)}, none5)
build("amanda_2025_tourist_experience", "Tourist experience questionnaire, Canggu", {f"E{i}": t for i, t in enumerate(q[10:], 1)}, none5)

# mandibular fracture guidelines: column headings, each with its number
q = list(pd.read_excel(src("31566211", "xlsx")).columns[19:39])
cut = lambda s: re.sub(r"^\s*\d+\.\s*", "", s)
dua = {1: "Disagree", 2: "Undecided", 3: "Agree"}
name = "Questionnaire on the clinical practice guideline for isolated mandibular body fractures"
build("edora_2026_attitude", name + ", attitude", {f"A{int(t.strip().split('.')[0])}": cut(t) for t in q[:10]}, dua)
build("edora_2026_practice", name + ", practice", {f"P{int(t.strip().split('.')[0])}": cut(t) for t in q[10:]}, dua)

# UK survey: headings of the response workbook. The csv codes are tied to the headings by the answers themselves:
# each csv column has to equal exactly one workbook column over the 748 kept respondents.
x = pd.read_excel(src("12721095", "xlsx"))
f = pd.read_csv(src("12721095", "csv"), sep=";")
codes = [f"pop{i}" for i in range(1, 38)] + [f"bexit{i}" for i in range(1, 17)] + [f"bor{i}" for i in range(1, 7)] + \
        [f"consp{i}" for i in range(1, 6)] + [f"consp.pw{i}" for i in range(1, 4)]
block = dict(zip(codes, list(range(2, 39)) + list(range(53, 69)) + list(range(77, 83)) + list(range(69, 74)) + list(range(74, 77))))
norm = lambda s: s.astype("string").str.strip().fillna("")
keep = f.columns[f.columns.isin(codes)]
key_f = pd.concat([norm(f[c]) for c in codes], axis=1).agg("|".join, axis=1)
key_x = pd.concat([norm(x.iloc[:, block[c]]) for c in codes], axis=1).agg("|".join, axis=1)
found = key_f.isin(set(key_x))
print("UK rows whose 67 answers match a workbook row under the code-to-heading map:", int(found.sum()), "of", len(f))
assert found.mean() > .99
rowof = key_x.drop_duplicates().reset_index().set_index(0)["index"]
sub = x.loc[rowof[key_f[found]].values].reset_index(drop=True)
fs = f[found].reset_index(drop=True)
for a in codes:
    same = [b for b in codes if (norm(fs[a]) == norm(sub.iloc[:, block[b]])).all()]
    assert same == [a], (a, same)
print("each of the 67 codes equals its own workbook column and no other")
stem = {c: re.search(r"\[(.*)\]\s*$", x.columns[i], re.S)[1] for c, i in block.items()}
lead = lambda c: x.columns[block[c]].split("[")[0].strip()
five = dict(enumerate(AGREE, 1))
pick = lambda p, n: {f"{p}{i}": stem[f"{p}{i}"] for i in range(1, n + 1)}
build("olivasosuna_2024_populist_attitudes", "Multi-dimensional Populist Attitudes Scale (MPAS), 37-item pool", pick("pop", 37), five, instructions=lead("pop1"))
eu = pick("bexit", 16)
eu.update({f"bexit{i}": None for i in range(12, 17)})
build("olivasosuna_2024_eurosceptic", "Agreement with British Eurosceptic arguments (items 1-11) and European Social Survey items (12-16)", eu, five, instructions=lead("bexit1"))
build("olivasosuna_2024_bordering", "Bordering attitudes, 6 items", pick("bor", 6), five, instructions=lead("bor1"))
build("olivasosuna_2024_conspiracy", "Conspiracy Mentality Questionnaire (CMQ)", pick("consp", 5),
      dict(enumerate(["Very unlikely", "Unlikely", "Somewhat unlikely", "Undecided", "Somewhat likely", "Likely", "Very likely"], 1)), instructions=lead("consp1"))
build("olivasosuna_2024_conspiracy_events", "Generic Conspiracist Beliefs Scale (GCBS), 3 items", pick("consp.pw", 3),
      dict(enumerate(["Definitely not true", "Probably not true", "Not sure/cannot decide", "Probably true", "Definitely true"], 1)), instructions=lead("consp.pw1"))

# DASS-21: official English form
m = pd.read_excel(src("31566529", "xlsx"))
full = {i: m.loc[0, f"Q5 - DASS-21_{i}"] for i in range(1, 22)}
en = {i: t.split(" - ", 1)[1] for i, t in full.items()}
opts = {0: "Did not apply to me at all", 1: "Applied to me to some degree, or some of the time",
        2: "Applied to me to a considerable degree or a good part of time", 3: "Applied to me very much or most of the time"}
build("miller_2026_dass21", "Depression Anxiety Stress Scales (DASS-21)", {f"DASS-21_{i}": t for i, t in en.items()}, opts, instructions=full[1].split(" - ")[0])
order = ("STRESS1 ANSIED1 DEPRES1 ANSIED2 DEPRES2 STRESS2 ANSIED3 STRESS3 ANSIED4 DEPRES3 STRESS4 STRESS5 DEPRES4 STRESS6 ANSIED5 DEPRES5 "
         "DEPRES6 STRESS7 ANSIED6 ANSIED7 DEPRES7").split()
v = pd.read_excel(src("19870190", "xlsx"), sheet_name="Dictionary", header=None)
listed = [s for s in v[0].dropna() if re.match(r"(STRESS|ANSIED|DEPRES)\d$", str(s))]
assert listed == order
build("aledi_2026_dass21", "Depression Anxiety Stress Scales (DASS-21)", {k: en[i] for i, k in enumerate(order, 1)}, opts, language="Portuguese")

# PHQ-9: public form; the Stata labels (cut at 80 characters) name the same nine symptoms in the same a-i order
phq = ["Little interest or pleasure in doing things", "Feeling down, depressed, or hopeless", "Trouble falling or staying asleep, or sleeping too much",
       "Feeling tired or having little energy", "Poor appetite or overeating",
       "Feeling bad about yourself - or that you are a failure or have let yourself or your family down",
       "Trouble concentrating on things, such as reading the newspaper or watching television",
       "Moving or speaking so slowly that other people could have noticed? Or the opposite - being so fidgety or restless that you have been moving around a lot more than usual",
       "Thoughts that you would be better off dead or of hurting yourself in some way"]
lab = pd.io.stata.StataReader(src("19205479", "dta")).variable_labels()
for a, t in zip("abcdefghi", phq):
    s = lab[f"m1_phq9{a}"].split("bothered by ")[1].rstrip("?")
    assert re.sub(r"\W", "", t.lower()).startswith(re.sub(r"\W", "", s.lower())), (a, s)
build("wondim_2026_phq9", "Patient Health Questionnaire-9 (PHQ-9)", {f"phq9{a}": t for a, t in zip("abcdefghi", phq)},
      {0: "None of the days", 1: "Several days", 2: "More than half the days", 3: "Nearly every day"},
      instructions="How many days have you been bothered by")
