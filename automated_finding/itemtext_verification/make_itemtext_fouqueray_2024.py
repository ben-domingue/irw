# Builds the item text of fouqueray_2024_* from the column headings of the source file (run data/fouqueray_2024_forest_owners.py first; run from automated_finding/).
# usage: make_itemtext_fouqueray_2024.py <response folder> <item text folder>
import csv, re, sys, textwrap
import pandas as pd
C = "table section_id item instrument language instructions section_prompt item_text correct_response option_text resp".split()
src = open("../data/fouqueray_2024_forest_owners.py", encoding="utf-8").read()
ns = {}
exec(textwrap.dedent(src[src.rindex("\n", 0, src.index("SCALES = {")) + 1:src.index("for name, stem, n, scale")].rstrip()), ns)  # SCALES and BLOCKS of the data script
d = pd.read_excel("runs/raw_cache/fouqueray_2024_forest_owners/questionnaire_full_responses.xlsx", nrows=1)
head = {str(c).split(". ", 1)[0]: str(c).split(". ", 1)[1].replace("_", " ") for c in d.columns if ". " in str(c)}
for name, stem, n, scale in ns["BLOCKS"]:
    if name == "climate_beliefs":
        continue
    t = "fouqueray_2024_" + name
    r = pd.read_csv(f"{sys.argv[1]}/{t}.csv")
    rows = []
    for i in sorted(r["item"].unique()):
        m = re.match(r"(.*?)\s*\[(.*)\]$", head[i])
        for v, w in enumerate(ns["SCALES"][scale], 0 if scale == "YN" else 1):
            rows.append(dict(table=t, section_id=t + "_1", item=i, instrument="Survey of Canadian private forest owners on adaptation to climate change, study questionnaire (Fouqueray et al. 2024)", language="French; English", section_prompt=m[1].strip(), item_text=m[2].strip(), option_text=w, resp=v))
    pd.DataFrame(rows, columns=C).to_csv(f"{sys.argv[2]}/{t}__items.csv", index=False, quoting=csv.QUOTE_NONNUMERIC, na_rep="NA")
    print(t, r["item"].nunique(), len(rows))
