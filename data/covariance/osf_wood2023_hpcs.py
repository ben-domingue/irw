"""Covariance family (irw_cov, source = "cov"): item correlations of the 74 Hogan
Personality Content Single-Items (HPCS) in two samples, one of them measured twice.

Source: Wood, D., Harms, P. D., Sherman, R. A., Boudreaux, M., Lowman, G. H., & Hogan, R.
(2023). Development of the Hogan Personality Content Single-Items Inventory. Assessment,
31(6), 1233-1261, https://doi.org/10.1177/10731911231207796. Matrices: OSF,
https://osf.io/h8fjb (CC BY 4.0), "Supplemental Results - HPCS.xlsx", sheets S3 (Sample 1,
wave 1), S4 (Sample 1, wave 2) and S5 (Sample 2); means and SDs from sheet S2.

Three tables: the two waves are the same students, and nine items were reworded for
Sample 2. The lagged correlations (S6) and the retest-adjusted ones (S7) are not used.
N is printed under each matrix; for Sample 2 it is a range (283 to 287) and the upper
end is used. Items are named hpcs01 to hpcs74 (sr1_NN, sr4_NN and NN in the sheets).

Modification (2026-12-24): reshaped to the long lower-triangle layout in
data/covariance/README.md. Correlations unchanged, at the precision stored; means and SDs
as printed, whole numbers on a 0-100 scale.

Usage: python3 data/covariance/osf_wood2023_hpcs.py <out dir>
"""
import csv
import io
import re
import sys
import urllib.request
from pathlib import Path

import openpyxl

URL = "https://osf.io/download/4zumd/"
K = 74
TABLES = [  # table, sheet, column of means and SDs, printed N, n used
    ("wood_2023_hpcs74w1", "S3-all rXY;S1,W1", "M(SD).S1W1", "All Ns = 344", 344),
    ("wood_2023_hpcs74w2", "S4-all rXY;S1,W2", "M(SD).S1W2", "All Ns = 300", 300),
    ("wood_2023_hpcs74s2", "S5-all rXY;S2", "M(SD).S2", "All Ns between 283 and 287", 287),
]


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "irw-cov-build"})
    with urllib.request.urlopen(req, timeout=300) as r:
        wb = openpyxl.load_workbook(io.BytesIO(r.read()), data_only=True)
    names = [f"hpcs{i:02d}" for i in range(1, K + 1)]
    props = [list(r) for r in wb["S2-HPCS properties"].iter_rows(values_only=True)]
    for table, sheet, col, note, n in TABLES:
        rows = [list(r) for r in wb[sheet].iter_rows(values_only=True)]
        if not any(note in str(r[0]) for r in rows[K + 1:]):
            raise SystemExit(f"{table}: N note not found")
        for i in range(K):
            label = [int(re.search(r"(\d+)$", str(x)).group(1)) for x in (rows[0][i + 2], rows[i + 1][1])]
            if label != [i + 1, i + 1] or props[i + 1][0] != i + 1:
                raise SystemExit(f"{table}: item order at {i + 1}")
        m = [r[2:K + 2] for r in rows[1:K + 1]]
        c = props[0].index(col)
        with open(out / f"{table}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["stat", "var1", "var2", "value", "n"])
            for i in range(K):
                for j in range(i + 1):
                    v = m[i][j]
                    if abs(v - m[j][i]) > 1e-12 or (i == j and abs(v - 1) > 1e-12):
                        raise SystemExit(f"{table}: {names[i]}, {names[j]}: {v!r}")
                    w.writerow(["cor", names[i], names[j], 1 if i == j else v, n])
            for stat, k in (("mean", 1), ("sd", 2)):
                for i in range(K):
                    x = re.fullmatch(r"(\d+)\((\d+)\)", props[i + 1][c])
                    w.writerow([stat, names[i], "", x.group(k), n])
        print(f"wrote {table}.csv: {K} items, n = {n}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 osf_wood2023_hpcs.py <out dir>")
    main(sys.argv[1])
