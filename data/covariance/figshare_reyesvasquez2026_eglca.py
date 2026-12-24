"""Covariance family (irw_cov, source = "cov"): inter-item phi correlations of the
English Grammatical and Lexical Competence Assessment (EGLCA-6), Honduras.

Source: Reyes-Vasquez, M. (2026). Pearson (Phi) Correlation Matrices for the
EGLCA-6 (35-Item Pool and 22-Item Assessment). figshare,
https://doi.org/10.6084/m9.figshare.34744317 (CC BY 4.0), file
"Suplementary material.xlsx". N = 359 sixth-grade students, items scored 0/1
(deposit description). No person-level responses are deposited.

Sheet1 holds the 35-item pool. Sheet2 holds the 22 retained items; the script
checks that it is a subset of Sheet1 cell for cell, so only Sheet1 is built.

Modification (2026-12-24): reshaped to the long lower-triangle layout in
data/covariance/README.md. Values unchanged, at the precision stored.

Usage: python3 data/covariance/figshare_reyesvasquez2026_eglca.py <out dir>
"""
import csv
import io
import sys
import urllib.request
from pathlib import Path

import openpyxl

URL = "https://ndownloader.figshare.com/files/70481664"
TABLE = "reyesvasquez_2026_eglca35"
N = 359


def matrix(ws):
    rows = [r for r in ws.iter_rows(values_only=True) if r[0] is not None]
    names = [str(x) for x in rows[0][1:] if x is not None]
    if [str(r[0]) for r in rows[1:]] != names:
        raise SystemExit(f"{ws.title}: row and column names differ")
    m = {(r[0], c): r[i + 1] for r in rows[1:] for i, c in enumerate(names)}
    for (a, b), x in m.items():
        if not isinstance(x, (int, float)) or abs(x - m[(b, a)]) > 1e-12 or (a == b and x != 1):
            raise SystemExit(f"{ws.title}: bad cell {a}, {b}: {x!r}")
    return names, m


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "irw-cov-build"})
    with urllib.request.urlopen(req, timeout=300) as r:
        wb = openpyxl.load_workbook(io.BytesIO(r.read()), data_only=True)
    names, m = matrix(wb["Sheet1"])
    kept, sub = matrix(wb["Sheet2"])
    if len(names) != 35 or len(kept) != 22 or any(abs(m[k] - x) > 1e-12 for k, x in sub.items()):
        raise SystemExit("Sheet2 is not a subset of Sheet1")
    with open(out / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["stat", "var1", "var2", "value", "n"])
        for a, i in enumerate(names):
            for j in names[:a + 1]:
                w.writerow(["cor", i, j, "1" if i == j else repr(float(m[(i, j)])), N])
    print(f"wrote {TABLE}.csv: {len(names)} items")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 figshare_reyesvasquez2026_eglca.py <out dir>")
    main(sys.argv[1])
