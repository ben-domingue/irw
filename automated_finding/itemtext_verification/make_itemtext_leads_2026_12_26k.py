"""Item text for the second group of profiled leads (2026-12-26k).

Run from automated_finding/ after the data scripts, with the source files in runs/raw/<key>/.
Usage: python3 -I itemtext_verification/make_itemtext_leads_2026_12_26k.py
"""
import glob
import html
import re
import site
import sys
import zipfile

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402
import pyreadstat  # noqa: E402

COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text", "option_text", "resp"]


def src(key, ext):
    f = glob.glob(f"runs/raw/{key}/*{ext}")
    assert len(f) == 1, f
    return f[0]


def build(table, instrument, stems, options, language, instructions=None, sections=None):
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(stems) and set(r["resp"]) <= set(options), table
    rows = []
    for it, text in stems.items():
        k, prompt = (sections or {}).get(it, (1, None))
        rows += [dict(table=table, section_id=f"{table}_{k}", item=it, instrument=instrument, language=language, instructions=instructions,
                      section_prompt=prompt, item_text=text, option_text=lab, resp=v) for v, lab in options.items() if v in set(r["resp"])]
    pd.DataFrame(rows, columns=COLS).to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(stems), "items")


# m25: the questionnaire (S1 Table) prints Q1, Q2, the scenario codes H1..B3 and the measures m1..m5
x = zipfile.ZipFile(src("m25", "s001.docx")).read("word/document.xml").decode()
L = [z for z in (re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", p))).strip() for p in x.split("</w:p>")) if z]
at = lambda s: next(i for i, z in enumerate(L) if z.startswith(s))
stems, sec = {}, {}
for n, (q, end) in enumerate((("Q1", "Q2"), ("Q2", "Q3")), 1):
    for z in L[at(q) + 1:at(end)]:
        m = re.match(r"(\d)\. (.+)", z)
        if m:
            stems[f"{q}-{m[1]}"] = m[2]
            sec[f"{q}-{m[1]}"] = (n, re.sub(r"^Q\d ", "", L[at(q)]))
assert len(stems) == 9
build("hosaka_2017_wildlife_nature_childhood", "Childhood experience with nature, questionnaire of Hosaka et al. (2017)", stems,
      dict(enumerate(L[at("Q1") + 1:at("Q1") + 6], 1)), "English", L[at("Please answer your childhood")], sec)
for a, name, marks in (("H", "hornets", ("H1", "H2", "H3", "Wild boar")), ("B", "boar", ("B1", "B2", "B3", None))):
    stems, sec = {}, {}
    for w in (1, 2, 3):
        i = at(f"{a}{w} ")
        prompt = f"{L[i][3:]} {L[i + 1]}"
        block = [re.match(r"m(\d)\. (.+)", z) for z in L[i:]]
        for m in [m for m in block if m][:5]:
            stems[f"{a}{w}-m{m[1]}"] = m[2]
            sec[f"{a}{w}-m{m[1]}"] = (w, prompt)
    opts = dict(enumerate(L[at(f"{a}1 ") + 2:at(f"{a}1 ") + 7], 1))
    build(f"hosaka_2017_wildlife_{name}", "Acceptability of wildlife management, questionnaire of Hosaka et al. (2017)", stems, opts, "English", L[at("Q5")][4:].strip(), sec)

# m30: SPSS variable and value labels
_, m = pyreadstat.read_sav(src("m30", ".sav"))
f = [f"FEATURE{i}" for i in range(1, 18)]
build("to_2018_smartbuilding_features", "Importance of smart and sustainable building features, questionnaire of To et al. (2018)",
      {c: m.column_names_to_labels[c].strip() for c in f}, {int(k): v for k, v in m.variable_value_labels["FEATURE1"].items()}, "English")

# m88: SPSS variable labels (English; the survey was in Dutch)
_, m = pyreadstat.read_sav(src("m88", "s001.sav"))
f = [c for c in m.column_names if re.fullmatch(r"(Memories|Expression|Meaning|Recognition|Support)_[12]", c)]
v = {int(k): t for k, t in m.variable_value_labels["Memories_1"].items()}
build("mitima_2023_commemoration_meaning", "Response to commemoration, questionnaire of Mitima-Verloop et al. (2023)",
      {c: m.column_names_to_labels[c].strip() for c in f}, {k: v.get(k) for k in range(1, 6)}, "Dutch")
