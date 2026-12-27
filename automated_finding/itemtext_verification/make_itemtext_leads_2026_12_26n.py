"""Item text for simon_2016_epilepsy, dolenc_2021_firstaid, blom_2019_sf36, dickinson_2017_sleep_gad7 and bouman_2017_trauma_sf36 (2026-12-26n).

Run from automated_finding/ after the data/ scripts (bouman_2017_trauma.py for the last).
Usage: python3 -I itemtext_verification/make_itemtext_leads_2026_12_26n.py <S1 PDF of 10.1371/journal.pone.0150014>
       <item text of ojelabi_2019_sf36 as CSV, written with keep-NA off: irw_itemtext("ojelabi_2019_sf36")>
Needs pdftohtml. The correct answers of the epilepsy questions are the ones printed in bold in the PDF.
"""
import glob
import re
import site
import subprocess
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402

COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text", "correct_response", "option_text", "resp"]


def build(table, instrument, stems, options, key, language, instructions=None):
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(stems) == set(key) and set(r["resp"]) == set(options), table
    rows = [dict(table=table, section_id=f"{table}_1", item=i, instrument=instrument, language=language, instructions=instructions,
                 item_text=t, correct_response=key[i], option_text=options[v], resp=v) for i, t in stems.items() for v in sorted(options)]
    pd.DataFrame(rows, columns=COLS).to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(stems), "items")


def plain(s):
    return re.sub(r"[^a-z]", "", s.lower())


# Simon et al. (2016): headings of the data file, tied to item1..item44 by the code row; the key is read from the questionnaire
d = pd.read_excel(glob.glob("runs/raw_cache/simon_2016_epilepsy/*.xlsx")[0], header=None)
stems = {str(d.iloc[5, c]).split("_", 1)[1]: " ".join(str(d.iloc[0, c]).split()) for c in range(d.shape[1]) if re.fullmatch(r"t1_item\d+", str(d.iloc[5, c]))}
assert len(stems) == 44
xml = subprocess.run(["pdftohtml", "-xml", "-stdout", "-i", sys.argv[1]], capture_output=True, text=True, check=True).stdout
lines = [re.sub(r"</?text[^>]*>", "", x) for x in xml.splitlines() if x.startswith("<text")]
key, seen = {}, ""
todo = list(stems.items())
for line in lines:
    word = re.sub(r"<[^>]+>|[□\s]", "", line).lower()
    if not todo:
        break
    if word in ("yes", "no"):
        if "<b>" in line and "□" not in line and plain(todo[0][1])[-45:] in seen:
            key[todo.pop(0)[0]] = word
            seen = ""
    else:
        seen += plain(re.sub(r"<[^>]+>", "", line))
print("no key found for", todo)
build("simon_2016_epilepsy", "Questionnaire on knowledge of and attitudes to epilepsy (Simon et al. 2016)", stems,
      {0: "Wrong or unwanted answer, or \"I am not sure\"", 1: "Correct or wanted answer"}, key, "German",
      "Please fill in this second questionnaire diligently and honestly. This is important to allow us to really improve the teaching unit. Most questions allow for only ONE answer. "
      "In case more than one is possible, this is explicitly mentioned. If you are really uncertain with a particular question, you may tick off “I am not sure”")

# Dolenc et al. (2021): headings and answer key (sheet LEGEND) of the data file
d = pd.read_excel(glob.glob("runs/raw_cache/dolenc_2021_firstaid/*.xlsx")[0], sheet_name="DATA_PO")
key = {"Q2": "112", "Q3": "30 chest compressions on 2 rescue breaths", "Q4": "Yes", "Q5A": "Yes", "Q5B": "Yes", "Q5C": "Yes", "Q5D": "No"}
stems = {q: " ".join([c for c in d.columns if c.startswith(q + " ")][0][len(q):].split()) for q in key}
build("dolenc_2021_firstaid", "First aid knowledge questions (Dolenc et al. 2021)", stems, {0: "Wrong answer or \"I do not know\"", 1: "Right answer"}, key, "Slovenian")

# SF-36 version 1: RAND's English wording, taken from the table ojelabi_2019_sf36, whose items sf1..sf36 are the RAND question numbers
rand = pd.read_csv(sys.argv[2], keep_default_na=False).replace("NA", "")
none = rand["item"].eq("sf21") & rand["resp"].astype(str).eq("1")
rand.loc[none, "option_text"] = "None"  # the answer "None" is lost when the CSV is written from R


def sf36(table, number, language):
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(number), table
    out = []
    for item, k in number.items():
        x = rand[rand["item"] == f"sf{k}"].copy()
        assert set(r.loc[r["item"] == item, "resp"]) <= set(x["resp"].astype(int)), (table, item)
        x["table"], x["item"], x["language"] = table, item, language
        x["section_id"] = x["section_id"].str.replace("ojelabi_2019_sf36", table)
        out.append(x)
    x = pd.concat(out)
    x["instructions"] = ""  # ojelabi_2019_sf36 has the instruction of RAND's web page
    assert x["option_text"].ne("").all() and x["item_text"].ne("").all()
    x.replace("", pd.NA)[COLS].to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(number), "items")


number = {"C1_SP1": 1, "C2_SP1": 2, "C6_SP1": 20, "C7_SP1": 21, "C8_SP1": 22, "C10_SP1": 32}
for block, first, n in (("C3", 3, 8), ("C4", 13, 4), ("C5", 17, 3), ("C9", 23, 9), ("C11", 33, 4)):
    number.update({f"{block}_{i}_SP1": first + i - 1 for i in range(1, n + 1)})
number["C3_9_SP1"] = 12  # question 11 is not in the file
sf36("blom_2019_sf36", number, "Norwegian")
sf36("bouman_2017_trauma_sf36", {f"R{i}": i for i in range(1, 37)}, "Dutch")

# GAD-7: row 4 of the sheet holds the prompt, row 5 the wording; the answers as text are in columns 16 to 24, as scores in 47 to 55
d = pd.read_excel(glob.glob("runs/raw_cache/dickinson_2017_sleep/*.xlsx")[0], sheet_name=0, header=None)
code = {47: "GAD1", 48: "GAD2", 49: "GAD3", 51: "GAD4", 52: "GAD5", 53: "GAD6", 55: "GAD7"}
label = {}
for c in code:
    x = d.loc[d[4].isin(["Female", "Male"]), [c - 31, c]]
    x = x[pd.to_numeric(x[c], errors="coerce").notna()]
    assert " ".join(str(d.iloc[4, c]).split()) == " ".join(str(d.iloc[4, c - 31]).split())
    for text, score in x.itertuples(index=False):
        assert label.setdefault(int(score), text) == text
stems = {i: " ".join(str(d.iloc[4, c]).split()) for c, i in code.items()}
build("dickinson_2017_sleep_gad7", "Generalized Anxiety Disorder scale (GAD-7)", stems, label, dict.fromkeys(stems), "English", " ".join(str(d.iloc[3, 16]).split()))
