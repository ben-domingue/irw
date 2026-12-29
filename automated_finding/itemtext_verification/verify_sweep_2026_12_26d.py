#!/usr/bin/env python3
"""Order checks for the item text of make_itemtext_sweep_2026_12_26d.py, from the response tables.

PHQ-9 / GAD-7: item 9 (better off dead) has the lowest mean; PHQ item 8 (moving slowly or restless) correlates most with
GAD item 5 (restless); GAD items 2 and 3 (worry) correlate most with each other.
DASS-21: items correlate most with their own subscale under the published key, against random keys.
SAQ: the four stress recognition items (20-23) go together, each block of items against the others, and the
reverse-worded items 11 and 36 have the lowest item-rest correlations outside that block.
Each test fixes some positions or an item's subscale, not every position, so a pass is PARTIAL.
Usage: verify_sweep_2026_12_26d.py RESPDIR
"""
import re
import sys

import numpy as np
import pandas as pd


def wide(t, off=0):
    d = pd.read_csv(f"{sys.argv[1]}/{t}.csv", low_memory=False).pivot(index="id", columns="item", values="resp")
    return d.astype(float)


def top(r, i, groups):
    b = {k: np.mean([r.loc[i, j] for j in v if j != i]) for k, v in groups.items()}
    return max(b, key=b.get)


res = {}
for c in ("martineztorres_2026_", "martineztorres_2026_cuba_"):
    P, G = wide(c + "phq9"), wide(c + "gad7")
    P.columns, G.columns = [int(x[-1]) for x in P], [int(x[-1]) for x in G]
    m, x8 = P.mean(), G.corrwith(P[8])
    x5 = P.corrwith(G[5])
    r = G.corr()
    worry = r[2].drop(2).idxmax() == 3 and r[3].drop(3).idxmax() == 2
    print(c, "n", len(P), "PHQ means", m.round(2).tolist(), "| corr(PHQ8, GAD1-7)", x8.round(2).tolist(),
          "| corr(GAD5, PHQ1-9)", x5.round(2).tolist(), "| worry pair", worry)
    res[c + "phq9"] = m.idxmin() == 9 and x8.idxmax() == 5
    res[c + "gad7"] = x8.idxmax() == 5 and worry

K = {"D": (3, 5, 10, 13, 16, 17, 21), "A": (2, 4, 7, 9, 15, 19, 20), "S": (1, 6, 8, 11, 12, 14, 18)}
for t, off in (("esmero_2026_dass21", 0), ("gaspodini_2023_dass21", 108)):
    X = wide(t)
    X.columns = [int(re.sub(r"\D", "", c)) - off for c in X]
    r = X.corr()
    score = lambda key: sum(top(r, i, key) == k for k, v in key.items() for i in v)  # noqa: E731
    rng = np.random.default_rng(1)
    null = [score(dict(zip("DAS", np.split(rng.permutation(21) + 1, 3)))) for _ in range(500)]
    print(t, "n", len(X), score(K), "of 21 with own subscale; random keys at most", max(null))
    res[t] = score(K) > max(null)

X = wide("esmero_2026_saq")
X.columns = [c[4:] for c in X]
B = {"teamwork": "1 3 4 5 6", "safety": "7 8 9 10 12 13", "job": "15 16 17 18 19", "stress": "20 21 22 23",
     "management": "24 25 26 27 28 24_1 25_1 26_1 27_1 28_1", "conditions": "29 30 31 32"}
B = {k: v.split() for k, v in B.items()}
r = X.corr()
score = lambda key: sum(top(r, i, key) == k for k, v in key.items() for i in v)  # noqa: E731
flat, cuts = [i for v in B.values() for i in v], np.cumsum([len(v) for v in B.values()])[:-1]
rng = np.random.default_rng(1)
null = [score(dict(zip(B, np.split(rng.permutation(flat), cuts)))) for _ in range(300)]
rest = [c for c in X if c not in B["stress"]]
ir = {c: X[c].corr(X[[k for k in rest if k not in (c, "11", "36")]].mean(axis=1)) for c in rest}
low = sorted(ir, key=ir.get)[:2]
stress = sum(top(r, i, B) == "stress" for i in B["stress"])
print("esmero_2026_saq n", len(X), score(B), f"of {len(flat)} with own block; random blocks at most", max(null),
      "| stress", stress, "of 4 | lowest item-rest", {c: round(ir[c], 2) for c in sorted(ir, key=ir.get)[:4]})
res["esmero_2026_saq"] = score(B) > max(null) and stress == 4 and set(low) == {"11", "36"}
for t, ok in res.items():
    print(f"VERDICT {t}: {'PASS (partial)' if ok else 'FAIL'}")
print("VERDICT: PASS" if all(res.values()) else "VERDICT: FAIL")
