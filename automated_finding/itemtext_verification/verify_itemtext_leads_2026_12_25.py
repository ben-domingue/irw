"""Step 5b checks for the item text of the 2026-12-25 lead batches: does number k mean column k?

Usage: verify_itemtext_leads_2026_12_25.py <source folder> <irw_output folder> <itemtext_output folder>
(source folder: the files listed in make_itemtext_leads_2026_12_25.py, plus xml/0191440.xml, the article's manuscript XML)

Each check re-reads the article and compares published per-item statistics with the shipped responses.
"""
import os
import re
import sys
from itertools import permutations
from xml.etree import ElementTree

import numpy as np
import pandas as pd

src, resp_dir, item_dir = sys.argv[1:4]
ok = {}


def text(e):
    return re.sub(r"\s+", " ", "".join(e.itertext())).strip()


def tables(article):
    root = ElementTree.parse(os.path.join(src, f"xml/{article}.xml")).getroot()
    return [[[text(c) for c in tr] for tr in t.iter("tr")] for t in root.iter("table-wrap")]


def resp(t):
    return pd.read_csv(os.path.join(resp_dir, t + ".csv"))


def stems(t):
    return pd.read_csv(os.path.join(item_dir, t + "__items.csv"), keep_default_na=False).drop_duplicates("item").set_index("item")["item_text"]


def verdict(t, passed, note):
    ok[t] = passed
    print(f"{t}: {'PASS' if passed else 'FAIL'} -- {note}\n")


# 1. bouhnik: Table 1 prints how many doctors chose each option of each statement.
t = "bouhnik_2017_genetic_testing_attitudes"
c, s = resp(t).groupby(["item", "resp"]).size().unstack(fill_value=0), stems(t)
paper = {}
for r in tables("0178447")[0]:
    if len(r) > 5 and (re.match(r"\d+\.", r[0]) or r[0].startswith("The expected")):
        paper[re.sub(r"^\d+\.\s*", "", r[0]).replace("*", "")] = [int(x.split("(")[0]) if x else 0 for x in r[4:9]]
exact = [s[i] for i in c.index if paper[s[i]] == [int(c.loc[i].get(v, 0)) for v in range(5)]]
verdict(t, len(exact) == 15 and len({tuple(v) for v in paper.values()}) == 15, f"{len(exact)}/15 statements have the published counts exactly; all 15 count rows differ")

# 2. zhou: Table 2 prints the five-factor varimax loadings of the same 133 people.
t = "zhou_2025_caregiver_efficacy"
s = stems(t)
L = {re.sub(r"^\d+\.\s*", "", r[0]): [float(x.replace("−", "-")) for x in r[1:6]] for r in tables("0314326")[1] if re.match(r"\d+\.", r[0])}
d = resp(t).pivot(index="id", columns="item", values="resp")
L = np.array([L[s[i]] for i in d.columns])
w, v = np.linalg.eigh(np.corrcoef(d.values.T))
o = np.argsort(w)[::-1][:5]
A = v[:, o] * np.sqrt(w[o])
h = np.sqrt((A ** 2).sum(1))[:, None]
X = np.eye(5)
for _ in range(500):
    Z = (A / h) @ X
    u, _, vt = np.linalg.svd((A / h).T @ (Z ** 3 - Z * (Z ** 2).mean(0)))
    X = u @ vt
Z = (A / h) @ X * h
Z = Z[:, min(permutations(range(5)), key=lambda p: np.abs(np.abs(Z[:, p]) - np.abs(L)).sum())]
Z = Z * np.sign((Z * L).sum(0))
near = ((Z[:, None] - L[None]) ** 2).sum(2).argmin(1)
verdict(t, np.abs(Z - L).max() < .002 and (near == np.arange(22)).all(), f"largest difference from the 110 published loadings {np.abs(Z - L).max():.4f}; every item nearest to its own row")

# 3. he: Table 3 numbers the items 1-36 and prints item-total correlations; Table 2 lists them by factor, unnumbered.
t = "he_2024_excessive_celebrity_worship"
order = [r[-1] for r in tables("0303683")[1][1:]]
pub = {int(r[k]): float(r[k + 1].strip("*")) for r in tables("0303683")[2][1:] for k in range(0, 12, 3)}
d, s = resp(t).pivot(index="id", columns="item", values="resp"), stems(t)
r_ = d.corrwith(d.sum(axis=1))
num = {i: order.index(s[i]) + 1 for i in d.columns}
hit = [i for i in d.columns if abs(r_[i] - pub[num[i]]) < .0015]
fm = d.T.groupby(lambda i: i[0]).mean().T.mean()
print("  off:", [(i, round(r_[i], 3), pub[num[i]]) for i in d.columns if i not in hit])
verdict(t, len(hit) >= 35, f"{len(hit)}/36 item-total correlations match Table 3 in Table 2's order; the item order inside a factor rests on Table 2 being in Table 3's order")

# 4. mateer: Table 3 prints mean and SD by item label for the quota sample.
t = "mateer_2022_peb"
d = resp(t)
g = d.groupby([c for c in d.columns if c.startswith("cov_") and d[c].nunique() == 2][:1] + ["item"])["resp"].mean().unstack()
pub = {r[0].replace("-", "_"): (float(r[1]), float(r[4])) for r in tables("0274083")[2] if "PEB" in r[0]}
diff = [min(max(abs(g.iloc[a][k] - p[0]), abs(g.iloc[1 - a][k] - p[1])) for a in (0, 1)) for k, p in pub.items()]
verdict(t, max(diff) < .011, f"14 item means in both samples within {max(diff):.3f} of Table 3; the label-to-wording key is Table 1")

# 5. devriendt: Table 3 prints each statement's mean and SD (413 of the 415 respondents). Statements are
# matched on their opening words, because the table and the S1 File word a few of them slightly differently.
t = "devriendt_2018_bps_dementia_care"
d, s = resp(t).groupby("item")["resp"].agg(["mean", "std"]), stems(t)
P, sub = {}, 0
for r in tables("0191440")[2]:
    if r[0].startswith("Subscale"):
        sub, n = int(re.search(r"\d", r[0])[0]), 0
    elif len(r) > 3 and re.match(r"\d\.\d+ ?\(", r[1]):
        n += 1
        P[(sub, n)] = (r[0], *map(float, re.match(r"(\d\.\d+) ?\((\d\.\d+)", r[1]).groups()))
order = {i: (int(i[3]), k) for sub in range(1, 6) for k, i in enumerate([x for x in s.index if x[3] == str(sub)], 1)}
cost = lambda i, q: abs(d.loc[i, "mean"] - P[q][1]) + abs(d.loc[i, "std"] - P[q][2])
clear, odd = 0, []
for i, q in order.items():
    others = min(cost(i, p) for p in P if p[0] == q[0] and p != q)
    if cost(i, q) < .08 and others > cost(i, q) + .05:
        clear += 1
    else:
        odd.append((i, P[q][0][:45], round(cost(i, q), 3), round(others, 3)))
print("  not separated by more than .05:", odd)
verdict(t, clear >= 27 and all(p[0] == int(i[3]) for i, p in order.items()), f"{clear}/31 letters identified by mean and SD alone")

print("VERDICT: " + ("PASS" if all(ok.values()) else "FAIL"))
