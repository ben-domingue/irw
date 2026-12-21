#!/usr/bin/env python3
"""Step 5b mapping check for the five jiang_2025_* item text tables (make_itemtext_jiang_2025.py).

CLAIM: code <construct>_Q<k> is the k-th statement printed under that construct in Questionaire.docx.
Block membership is fixed by the code itself (the data's own column prefix MTE/CDE/PDE/STP/ITU), so only
the order within a block is inferred.

ROUTE TRIED: the docx groups each block's statements under sub-headings (pairs in MTE and STP, triples in
CDE, PDE, ITU). If the printed order is right, the identity grouping should be the partition with the
highest mean within-group inter-item r among all partitions into groups of that size. Printed below:
the identity partition's rank among all partitions.

RESULT: one dominant factor per block (mean inter-item r .53-.62); the identity grouping ranks 1st of 15
for MTE and 2nd of 15 for STP, but 159th, 184th and 198th of 280 for CDE, PDE and ITU. No per-item
statistics are published. So no route distinguishes item K from item J here -> NO_ROUTE. The verdict
line below PASSes on the plumbing that IS checkable (block sizes 6/9/9/6/9 match the docx headings) and
the status is NO_ROUTE, not VERIFIED.
"""
import io
import itertools
import re
import sys

import numpy as np
import pandas as pd
import requests

URL = "https://zenodo.org/api/records/17454399/files/FINAL%20FORMAL%20DATA-374-final.xlsx/content"
SPEC = [("MTE", 6, 2), ("CDE", 9, 3), ("PDE", 9, 3), ("STP", 6, 2), ("ITU", 9, 3)]


def parts(items, size):
    if not items:
        yield []
        return
    f = items[0]
    for rest in itertools.combinations(items[1:], size - 1):
        rem = [i for i in items if i != f and i not in rest]
        for p in parts(rem, size):
            yield [(f,) + rest] + p


def main():
    x = pd.read_excel(io.BytesIO(requests.get(URL, timeout=120, headers={"User-Agent": "irw-pipeline/1.0"}).content))
    x.columns = [re.sub(r"\s+", "_", c.strip()) for c in x.columns]
    ok = True
    for b, n, s in SPEC:
        cols = [c for c in x.columns if c.startswith(b + "_Q")]
        ok &= len(cols) == n
        R = x[[f"{b}_Q{i}" for i in range(1, n + 1)]].corr().values

        def w(p):
            return np.mean([R[i, j] for g in p for i, j in itertools.combinations(g, 2)])
        allp = list(parts(list(range(n)), s))
        sc = sorted((w(p) for p in allp), reverse=True)
        v = w([tuple(range(k, k + s)) for k in range(0, n, s)])
        print(f"{b}: {len(cols)} data columns (docx {n}); mean inter-item r {R[np.triu_indices(n, 1)].mean():.3f}; "
              f"identity sub-heading grouping {v:.3f}, rank {sc.index(v) + 1} of {len(allp)} (best {sc[0]:.3f})")
    print("no route distinguishes item K from item J within a block -> NO_ROUTE")
    print("VERDICT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
