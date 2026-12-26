"""Item text for abusalim_2026_ai_writing (#4100).

Usage: make_itemtext_abusalim_2026.py <deposit .xlsx> <response csv> <output csv>

The survey form (Zenodo 21132246, CC BY 4.0) showed every statement and answer in English and Arabic together. The
column header holds the statement after its number (Q1 to Q14), and the cells hold the full answer label. item_text
and option_text keep both languages as shown; the _translated fields hold the form's own English.
"""
import re
import sys

import pandas as pd

ARABIC = re.compile("[\u0600-\u06ff]")
book, resp, out = sys.argv[1:4]
x = pd.read_excel(book)
heads = list(x.columns[3:17])
labels = sorted({v.strip() for c in heads for v in x[c].dropna()})
assert [v[0] for v in labels] == list("12345")
opts = {int(v[0]): v.split("=", 1)[1].strip() for v in labels}
d = pd.read_csv(resp)
t = "abusalim_2026_ai_writing"
rows = []
for i, h in enumerate(heads, 1):
    code, text = h.split(".", 1)
    assert code.strip() == f"Q{i}"
    lines = [s.strip() for s in text.strip().split("\n") if s.strip()]
    en = " ".join(s for s in lines if not ARABIC.search(s))
    ar = " ".join(s for s in lines if ARABIC.search(s))
    assert en and ar, h
    for r, o in opts.items():
        rows.append({"table": t, "section_id": t + "_1", "item": f"Q{i}", "instrument": "Survey on perceived cognitive organization and linguistic change in AI-mediated writing",
                     "language": "English; Arabic", "instructions": "", "section_prompt": "", "item_text": f"{en} {ar}", "correct_response": "",
                     "option_text": o, "resp": r, "instructions_translated": "", "section_prompt_translated": "",
                     "item_text_translated": en, "option_text_translated": o.split("/")[0].strip()})
y = pd.DataFrame(rows)
assert set(y["item"]) == set(d["item"]) and set(y["resp"]) == set(d["resp"])
y.to_csv(out, index=False)
print(t, len(y))
