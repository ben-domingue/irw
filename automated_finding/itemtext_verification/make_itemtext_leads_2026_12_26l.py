"""Item text for the third group of profiled leads (2026-12-26l).

Run from automated_finding/ after the data scripts, with the source files in runs/raw/<key>/.
Usage: python3 -I itemtext_verification/make_itemtext_leads_2026_12_26l.py
"""
import glob
import ast
import re
import site
import sys
import tempfile
import zipfile

sys.path.append(site.getusersitepackages())
import openpyxl  # noqa: E402
import pandas as pd  # noqa: E402
import pyreadstat  # noqa: E402

COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text", "option_text", "resp"]
TR = ["instructions_translated", "section_prompt_translated", "item_text_translated", "option_text_translated"]


def src(key, ext):
    f = glob.glob(f"runs/raw/{key}/*{ext}")
    assert len(f) == 1, f
    return f[0]


def build(table, instrument, stems, options, language, instructions=None, sections=None, tr=None):
    """stems {item: text}; options {resp: label}; sections {item: (number, prompt)}; tr = the same four in English."""
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(stems) and set(r["resp"]) <= set(options), table
    rows = []
    for it, text in stems.items():
        k, prompt = (sections or {}).get(it, (1, None))
        for v, lab in options.items():
            if v not in set(r["resp"]):
                continue
            row = dict(table=table, section_id=f"{table}_{k}", item=it, instrument=instrument, language=language, instructions=instructions,
                       section_prompt=prompt, item_text=text, option_text=lab, resp=v)
            if tr:
                row.update(item_text_translated=tr["stems"][it], option_text_translated=tr["options"].get(v), instructions_translated=tr.get("instructions"))
            rows.append(row)
    d = pd.DataFrame(rows, columns=COLS + (TR if tr else []))
    d.dropna(axis=1, how="all").reindex(columns=[c for c in d if c in COLS or d[c].notna().any()]).to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(stems), "items")


# m18: the column headings hold section and question, the cells "number = label"
x = pd.read_excel(src("m18", ".xlsx"))
for name, prefix, hi in (("visual", "Visual and Eye", 3), ("physical", "Physical and Somatic", 3), ("tolerability", "Long-Term", 5)):
    c = [z for z in x.columns if z.startswith(prefix)]
    opts = {int(v[0]): v[4:] for z in c for v in x[z].dropna().unique()}
    build(f"walecki_2026_hmd_{name}", "Head-Mounted Display (HMD) Practical Tolerability Questionnaire (Walecki, 2026)",
          {f"{name}_{i}": re.search(r"\[(.+)\]$", z)[1] for i, z in enumerate(c, 1)}, dict(sorted(opts.items())), "English", re.sub(r"\s*\[.+", "", c[0]))

# m22: S1 File of the article; the data file's recoded copies (AirPollution, DrinkingH20, ...) name each item in the same order
A = "The Health Department and other public health agencies conduct {} activities to protect the public's well-being. Many people are not aware of these activities, while some are fully aware. For each activity, select the circle to show your level of awareness (0 = No Awareness, 4 = Full Awareness)."
st = ["Air Pollution Monitoring", "Drinking Water Testing", "Sewage Water Monitoring", "Restaurant Inspections", "Hotel and Motel Inspections", "Public Pool Inspections"]
codes = [f"Q3.{k}_{i}" for k in (1, 2) for i in (1, 2, 3)]
build("lajoie_2022_sewer_awareness", "Awareness of public health activities, questionnaire of LaJoie et al. (2022)", dict(zip(codes, st)),
      {0: "No awareness", 1: None, 2: None, 3: None, 4: "Full awareness"}, "English", None, {c: (int(c[3]), A.format("environmental" if c[3] == "1" else "facilities")) for c in codes})
B = "If it were {}, would you support or oppose the City monitoring sewage water for the following items? For each activity, select the circle to show your level of support or opposition."
st = ["Illegal drugs", "Prescription drugs", "Alcohol", "Terroristic threats (e.g., Anthrax)", "Environmental toxins (e.g., industrial chemicals)", "Deadly diseases (e.g., Ebola, Tuberculosis)",
      "Gun residue (e.g., bullet casings, gun powder)", "Mental illness (e.g., stress hormones)", "Lifestyle behaviors (e.g., smoking, birth control)", "Healthy eating"]
codes = [f"Q3.{k}_{i}" for k, n in ((3, 3), (4, 4), (5, 3)) for i in range(1, n + 1)]
build("lajoie_2022_sewer_support", "Support for sewage monitoring, questionnaire of LaJoie et al. (2022)", dict(zip(codes, st)),
      {1: "Strongly oppose", 2: "Oppose", 3: "Indifferent", 4: "Support", 5: "Strongly support"}, "English", None, {c: (int(c[3]) - 2, B.format("available" if c[3] == "3" else "possible")) for c in codes})

# m124: SPSS variable and value labels, Polish; English by the IRW
_, m = pyreadstat.read_sav(src("m124", ".sav"), metadataonly=True)
lab = lambda c: re.sub(r"\]?( A)?$", "", re.sub(r"^\d+\.\[\d\.\s*", "", m.column_names_to_labels[c])).strip()
o = {int(k): v for k, v in m.variable_value_labels["@16.1"].items()}
oe = {1: "definitely not", 2: "rather not", 3: "neither yes nor no", 4: "rather yes", 5: "definitely yes"}
st = [lab(f"@16.{i}") for i in range(1, 10)]
en = ["Politicians at the level of parliament", "Politicians in local government (in my area)", "Police", "Courts", "Army", "Health service", "Catholic Church", "European Union", "NATO"]
build("olszanecka_2026_seniors_trust", "Trust in politicians and institutions, questionnaire of Olszanecka-Marmola et al. (2026)", {f"q16_{i}": t for i, t in enumerate(st, 1)}, o, "Polish",
      tr=dict(stems={f"q16_{i}": t for i, t in enumerate(en, 1)}, options=oe))
st = [lab(f"@17.{i}") for i in range(1, 8)]
en = ["Politicians of Law and Justice (PiS)", "Politicians of the Left (SLD, Wiosna, Razem)", "Politicians of the Civic Coalition (KO)", "Politicians of Szymon Hołownia's Poland 2050", "Politicians of the Confederation",
      "Politicians of the Polish People's Party (PSL)", "Politicians of the Nonpartisan Local Government Activists"]
build("olszanecka_2026_seniors_thermometer", "Feeling thermometer toward politicians of seven parties, questionnaire of Olszanecka-Marmola et al. (2026)", {f"q17_{i}": t for i, t in enumerate(st, 1)},
      {v: None for v in range(-50, 51)}, "Polish", tr=dict(stems={f"q17_{i}": t for i, t in enumerate(en, 1)}, options={}))
st = [lab(f"Motyw{i}") for i in range(1, 5)]
en = ["I want to change something", "I want to keep the present state of affairs in Poland", "it is my civic duty", "it is an important event in Poland and I want to be part of it"]
build("olszanecka_2026_seniors_vote_motives", "Reasons for voting, questionnaire of Olszanecka-Marmola et al. (2026)", {f"Motyw{i}": t for i, t in enumerate(st, 1)}, o, "Polish",
      tr=dict(stems={f"Motyw{i}": t for i, t in enumerate(en, 1)}, options=oe))

# m181: the deposit's scale documentation, Finnish and English by variable name and survey
wb = openpyxl.load_workbook(src("m181", "open.xlsx"))
W = ["Spring 2020", "Autumn 2020", "Spring 2021", "Autumn 2021", "Spring 2022", "Autumn 2022"]
doc = {w: {str(r[0]).strip(): (str(r[2]), str(r[3])) for r in wb[w].iter_rows(values_only=True) if r[0] and r[2] and r[3]} for w in W}
clean = lambda z: re.sub(r"\s+", " ", re.sub(r"^\s*\d+\.\s*", "", z)).strip()
code = open("../data/heinimaki_2026_teachers.py").read()
stress = ast.literal_eval(re.search(r"stress = (\{.*?\n    \})", code, re.S)[1])
WHO = "questionnaire of the Teachers' Occupational Wellbeing Study"


def teachers(name, title, cols, options, options_en, ins, ins_en):
    """cols {item: [(survey, variable)]}; the wording of the latest survey is used."""
    pick = {i: doc[v[-1][0]][v[-1][1]] for i, v in cols.items()}
    for i, v in cols.items():
        seen = {clean(doc[w][c][1]).lower() for w, c in v}
        if len(seen) > 1:
            print("   wording changed:", i, seen)
    build("heinimaki_2026_teachers_" + name, f"{title}, {WHO}", {i: clean(p[1]) for i, p in pick.items()}, options, "Finnish", ins,
          tr=dict(stems={i: clean(p[0]) for i, p in pick.items()}, options=options_en, instructions=ins_en))


ends = lambda a, b, n: {k: a if k == 1 else b if k == n else None for k in range(1, n + 1)}
teachers("stress", "Sources of stress", {i: [(W[k], f"stressi_{c}") for k, c in enumerate(v) if c] for i, v in stress.items()},
         ends("Vähäinen stressin lähde", "Merkittävä stressin lähde", 10), ends("Minor source of stress", "Major source of stress", 10),
         "Seuraavat kysymykset liittyvät työhösi liittyviin stressitekijöihin. Asteikolla 1-10, arvioi kuinka stressaavia seuraavat tekijät ovat olleet sinulle viimeisen 3 kuukauden aikana.",
         "The following question relate to stress sources in your work. At scale 1-10, evaluate how stressful the following factors have been to you.")
teachers("remote_teaching", "Transition to remote teaching", {f"siirtym__{i}": [(W[0], f"siirtym__{i}")] for i in range(1, 5)},
         ends("Todella huonosti", "Todella hyvin", 5), ends("Poorly", "Very well", 5), "Kuinka hyvin...", "How well...")
teachers("digital_skills", "Digital skills", {f"digitaidot_{i}": [(w, f"digitaidot_{i}") for w in W[:5]] for i in range(1, 4)},
         ends("Todella huonot", "Todella hyvät", 5), ends("poor", "excellent", 5), "Kuinka hyviksi arvioisit...", "How would you rate...")
sat = lambda i: [(W[1], ["kokemus_1.0", "Q27_81", "Q27_82", "Q27_83"][i - 1])] + [(w, f"ty__{i}") for w in W[2:]]
teachers("satisfaction", "Job satisfaction and efficacy", {f"ty__{i}": sat(i) for i in range(1, 5)}, ends("Ei lainkaan", "Erittäin paljon", 7), ends("not at all", "very much", 7),
         "Mitä mieltä olet seuraavista opettajan työhyvinvointiin liittyvistä väittämistä.", "What do you think about the following statements related to teacher well-being.")
teachers("changes", "Challenges and changes", {f"haasteet_{i}": [(w, f"haasteet_{i}") for w in W[2:]] for i in range(1, 8)}, ends("Täysin eri mieltä", "Täysin samaa mieltä", 6),
         ends("Completely disagree", "Completely agree", 6), "Mitä mieltä olet seuraavista opettajan työhösi liittyvistä väittämistä?", "What is your opinion on the following statements related to your work as a teacher?")

# m181, autumn 2022: the file asks about interaction skills under the digital skills names (SPSS labels); English by the IRW
with zipfile.ZipFile(src("m181", "2022_Autumn.zip")) as z, tempfile.TemporaryDirectory() as tmp:
    _, m = pyreadstat.read_sav(z.extract("2022_Autumn.sav", tmp), metadataonly=True)
fi = {f"vuorovaikutus_{i}": m.column_names_to_labels[f"digitaidot_{i}"].split(f"- {i}. ")[1] for i in (1, 2, 3)}
assert all("vuorovaikutusta" in v for v in fi.values())
en = ["your own interaction skills?", "the interaction skills of your work community?", "the interaction skills of the children/students?"]
build("heinimaki_2026_teachers_interaction", f"Interaction skills, {WHO}", fi, ends("Todella huonot", "Todella hyvät", 5), "Finnish", "Kuinka hyviksi arvioisit...",
      tr=dict(stems=dict(zip(fi, en)), options=ends("poor", "excellent", 5), instructions="How would you rate..."))
