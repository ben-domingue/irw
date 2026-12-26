#!/usr/bin/env python3
# The data script numbers the 12 statement columns by position (HEMLEM1 to HEMLEM12).
# Test: for each item, find the source column whose header is the shipped item_text, then compare all 628 answers.
# Every other column must disagree somewhere, so the comparison separates each item from every other.
# Usage: python3 -I verify_malik_2025_hemlem.py <pone.0337641.s004.xlsx> <response csv> <items csv>
import site, sys
sys.path.append(site.getusersitepackages())
import re
import pandas as pd

raw, resp, items = sys.argv[1:4]
d = pd.read_excel(raw)
d = d[d["Sr No"].notna()].reset_index(drop=True)
scale = {"strongly disagree": 1, "disagree": 2, "neutral": 3, "agree": 4, "strongly agree": 5}
norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
cols = list(d.columns[5:17])
R = pd.read_csv(resp).pivot(index="id", columns="item", values="resp")
T = pd.read_csv(items, keep_default_na=False).drop_duplicates("item").set_index("item")["item_text"]
ok = True
for item, text in T.items():
    diff = {}
    for c in cols:
        x = d[c].astype(str).str.strip().str.lower().map(scale)
        x.index = range(1, len(d) + 1)
        y = R[item].reindex(x.index)
        diff[c] = int(((x != y) & ~(x.isna() & y.isna())).sum())
    match = [c for c in cols if norm(c) == norm(text)]
    others = min(v for c, v in diff.items() if c not in match)
    good = len(match) == 1 and diff[match[0]] == 0 and others > 0
    ok &= good
    print(item, "own column differs in", [diff[c] for c in match], "| closest other column differs in", others)
print("VERDICT: PASS" if ok and len(T) == 12 else "VERDICT: FAIL")
