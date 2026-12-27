"""Item text for obidzinski_2025_number_memory and obidzinski_2025_arithmetic.

Everything is read from the deposit (doi.org/10.5281/zenodo.22040872): the wording shown is in
the logs (columns "stimuli", "probe", "rownanie"), the instructions are in the experiment
program, and the English sentences are the authors' own (Memory task stimuli - English version).
Items are named by the data script, whose functions are used here, so code and text cannot drift.
Usage, from the repo root, after the data script: python3 automated_finding/itemtext_verification/make_itemtext_obidzinski_2025.py
"""
import io
import re
import sys
import tarfile
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "data"))
import obidzinski_2025_number_battery as B  # noqa: E402

OUT = ROOT / "automated_finding" / "itemtext_output"
RESP = ROOT / "automated_finding" / "irw_output"
get = lambda f, n: B.fetch(B.URL.format(f.replace(" ", "%20")), n)  # noqa: E731

z = zipfile.ZipFile(get("Experiment procedure in OpenSesame.zip", "program.zip"))
osexp = next(n for n in z.namelist() if n.endswith("version1_mathFTT_m11_o1_mod.osexp") and "MACOSX" not in n)
program = tarfile.open(fileobj=io.BytesIO(z.read(osexp))).extractfile("script.opensesame").read().decode().replace("\r\n", "\n")


def form(name):
    """Text of an instruction screen."""
    body = program.split(f"define form_text_display {name}\n")[1].split("\ndefine ")[0]
    return re.sub(r"\s+", " ", re.search(r"__form_text__\n(.*?)__end__", body, re.S)[1]).strip()


def save(t, table):
    r = pd.read_csv(RESP / f"{table}.csv")
    assert set(t["item"]) == set(r["item"]) and set(t["resp"]) == set(r["resp"]) == {0, 1}
    t.insert(0, "table", table)
    t["language"] = "Polish"
    t.sort_values(["section_id", "item", "resp"]).to_csv(OUT / f"{table}__items.csv", index=False)
    print(table, t["item"].nunique(), "items", len(t), "rows")


a = B.load_logs()

# Number memory
m = B.trials(a, "count_test_keyboard_response")
m["question"] = m["probe"].map(B.QUESTIONS)
m["key"] = ["t" if k in B.YES else "n" for k in zip(m["stimuli_type"], m["question"])]
for kind, g in m.groupby("stimuli_type"):
    nr = B.numbered(g["stimuli"], pd.Series(sorted(g["stimuli"].unique())))
    m.loc[g.index, "sentence"] = kind.replace("related_new", "related") + "_" + nr.astype(str).str.zfill(2)
m["item"] = m["sentence"] + "_" + m["question"]
pl = pd.read_excel(get("Memory task stimuli - Polish version.xlsx", "pl.xlsx"), header=None).iloc[4:49]
en = pd.read_excel(get("Memory task stimuli - English version.xlsx", "en.xlsx"), header=None).iloc[4:49]
en = en.rename(index={45: 46, 46: 45}).sort_index()          # these two rows are swapped between the files
english = {}
for col in (1, 2, 3):
    for p, e in zip(pl[col], en[col]):
        english[p.strip()] = e.strip()
# Typing slip in the Polish file ("yellow" twice); the program showed the right sentence.
english["W szufladzie jest 26 par czerwonych skarpetek i 14 par żółtych."] = \
    english.pop("W szufladzie jest 26 par żółtych skarpetek i 14 par żółtych.")
u = m.drop_duplicates("item").copy()
u["en"] = u["stimuli"].str.strip().map(english)
assert u["en"].notna().all()
num = lambda s: sorted(re.findall(r"\d+", s))  # noqa: E731
assert all(num(p) == num(e) for p, e in zip(u["stimuli"], u["en"]))
sec = {"same": 1, "similar": 2, "either": 3}
rows = []
for r in u.itertuples():
    yes, no = ("Tak", "Nie") if r.key == "t" else ("Nie", "Tak")
    for resp, opt in ((1, yes), (0, no)):
        rows.append(dict(section_id=f"obidzinski_2025_number_memory_{sec[r.question]}", item=r.item,
                         instrument="Numerical memory task (conjoint recognition), Obidziński, Bażela & Hohol (2025)",
                         instructions=form("instruction_test_session"), section_prompt=r.probe,
                         item_text=r.stimuli.strip(), item_text_translated=r.en, correct_response=yes,
                         option_text=opt, resp=resp))
save(pd.DataFrame(rows), "obidzinski_2025_number_memory")

# Arithmetic
q = B.trials(a, "count_quest")
q["op"] = q["rownanie"].str.extract(r"([-+×÷])")[0].map(B.OPS)
q["item"] = q["op"].str[:3] + "_" + q["rownanie"].str.replace(r"[^0-9]+", " ", regex=True).str.strip().str.replace(" ", "_")
u = q.drop_duplicates("item")
rows = [dict(section_id=f"obidzinski_2025_arithmetic_{list(B.OPS.values()).index(r.op) + 1}", subscale=r.op.capitalize(), item=r.item,
             instrument="Math4Speed", instructions=form("instruction_add"), item_text=r.rownanie.strip(),
             item_text_translated=r.rownanie.strip(), correct_response=str(int(float(r.prawidlowa))), option_text=None, resp=v)
        for r in u.itertuples() for v in (0, 1)]
save(pd.DataFrame(rows), "obidzinski_2025_arithmetic")
