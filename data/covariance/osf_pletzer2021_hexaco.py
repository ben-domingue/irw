"""Covariance family (irw_cov, source = "cov"): study-level correlations among age, the
HEXACO traits and counterproductive / citizenship behavior, from a meta-analysis's data.

Source: Pletzer, J. L. (2021). Why older employees engage in less counterproductive work
behavior and in more organizational citizenship behavior: Examining the role of the
HEXACO personality traits. Personality and Individual Differences, 173, 110550,
https://doi.org/10.1016/j.paid.2020.110550. Data: OSF, https://osf.io/f8stk (CC BY 4.0),
Data/Data.xlsx, one sheet per sample.

Each sheet has, side by side, the uncorrected correlations (columns A-M), N, the
reliabilities, and the correlations corrected for unreliability. Only the uncorrected
correlations, N and the reliabilities are used. The script checks the uncorrected block
against "Data uncorrected CWB.xlsx" and "Data uncorrected OCB.xlsx" in the same project.
A variable a sample did not measure is left out of that group.

Per the article (sections 2.1 and 2.3) the correlations are those the primary studies
reported or their authors supplied, and N is the average over cells where cell sizes
differ. N is checked against the article's Table 1. For the Bourdage et al. (2018)
employees the sheet has 203, but Table 1 and the author's R script have 205; 205 is used.

Not built: Louw et al. 2016 (no N) and Pletzer 2015 (OD with OCB is printed +0.521
where every related value is about -0.5, so the matrix is impossible; a sign slip).

Modification (2026-12-24): reshaped to the long lower-triangle layout in
data/covariance/README.md. Values unchanged, at the precision stored.

Usage: python3 data/covariance/osf_pletzer2021_hexaco.py <out dir>
"""
import csv
import io
import sys
import urllib.request
from pathlib import Path

import openpyxl

FILES = {"all": "https://osf.io/download/6nys7/", "CWB": "https://osf.io/download/uaqcm/", "OCB": "https://osf.io/download/a3bfu/"}
NAMES = ["Age", "H", "E", "X", "A", "C", "O", "WD", "ID", "OD", "OCB", "OCBI", "OCBO"]
SKIP = {"Louw et al. 2016", "Pletzer 2015"}
ARTICLE_N = {  # article Table 1
    "Anglim 2018 Applicants": 260, "Anglim 2018 Non-Applicants": 347, "Barends 2018": 239,
    "Bourdage 2018 Employees": 205, "Bourdage 2018 Students": 152, "Bourdage 2012": 262,
    "Chirumbolo 2015": 203, "Cohen 2013": 1317, "De Vries & Van Gelder 2015": 455,
    "De Vries 2014": 238, "Marcus 2007 Canada": 169, "Marcus 2007 German": 292,
    "Oostrom 2019": 103, "Pletzer 2019": 173, "Szabo et al. 2018": 256,
    "Wiltshire 2014": 268, "Zettler & Hilbig 2010": 143}
SHEET_N = {"Bourdage 2018 Employees": 203}  # differs from the article
TABLE = "pletzer_2021_hexacoworkbehavior13"


def book(url):
    req = urllib.request.Request(url, headers={"User-Agent": "irw-cov-build"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return openpyxl.load_workbook(io.BytesIO(r.read()), data_only=True)


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    wb = {k: book(u) for k, u in FILES.items()}
    done = 0
    with open(out / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["stat", "var1", "var2", "value", "n", "group"])
        for g in wb["all"].sheetnames:
            if g in SKIP:
                continue
            rows = [list(r) for r in wb["all"][g].iter_rows(values_only=True)]
            head = rows[0]
            if head[:13] != NAMES:
                raise SystemExit(f"{g}: unexpected header")
            m = [r[:13] for r in rows[1:14]]
            n = rows[1][head.index("N")]
            if n != SHEET_N.get(g, ARTICLE_N[g]):
                raise SystemExit(f"{g}: N {n!r} in the sheet, {ARTICLE_N[g]} in the article")
            n = ARTICLE_N[g]
            use = [i for i in range(13) if any(num(m[i][j]) for j in range(13) if j != i)]
            for part, last in (("CWB", "WD"), ("OCB", "OCB")):
                if g not in wb[part].sheetnames:
                    continue
                idx = [0, 1, 2, 3, 4, 5, 6, NAMES.index(last)]
                s = [list(r)[:8] for r in wb[part][g].iter_rows(min_row=2, max_row=9, values_only=True)]
                for a, i in enumerate(idx):
                    for b, j in enumerate(idx):
                        x, y = m[i][j], s[a][b]
                        if num(x) != num(y) or (num(x) and abs(x - y) > 1e-9):
                            raise SystemExit(f"{g} {NAMES[i]}, {NAMES[j]}: {x} against {y}")
            for a, i in enumerate(use):
                for j in use[:a + 1]:
                    v, u = m[i][j], m[j][i]
                    if num(v) != num(u) or (num(v) and abs(v - u) > 1e-12) or (i == j and v != 1):
                        raise SystemExit(f"{g}: {NAMES[i]}, {NAMES[j]}: {v!r}, {u!r}")
                    w.writerow(["cor", NAMES[i], NAMES[j], v if num(v) else "", n, g])
            for i in use:
                if f"a {NAMES[i]}" in head and num(rows[1][head.index(f"a {NAMES[i]}")]):
                    w.writerow(["rel", NAMES[i], "", rows[1][head.index(f"a {NAMES[i]}")], n, g])
            done += 1
    print(f"wrote {TABLE}.csv: {done} samples")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 osf_pletzer2021_hexaco.py <out dir>")
    main(sys.argv[1])
