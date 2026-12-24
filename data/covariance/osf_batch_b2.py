"""Covariance family (irw_cov, source = "cov"): observed correlation matrices from OSF
projects that deposit no person-level data.

1. giovanardi_2026_idea23 -- Giovanardi, G., Musetti, A., Melcarne, F., Milanese, K.,
   Castellini, G., & Stanghellini, G. (2026). Feeling oneself through the gaze of the
   others: a two-stage psychometric study of the IDEA questionnaire in 1,416 Italian
   adolescents and young adults. OSF, https://osf.io/s3j5h (CC BY 4.0), file
   01_data/IDEA_item_matrices_for_replication.xlsx. Pearson matrices, means and SDs of
   the 23 items for the 977 female and 439 male participants (sheets female_* and
   male_*). The full sample and the two age bands are the same people cut another way
   and are not built; the polychoric matrices are in the same file.
2. vanlissa_2019_parentingders44 -- Van Lissa, C. J., Keizer, R., Van Lier, P. A. C.,
   Meeus, W., & Branje, S. (2019). The role of fathers' versus mothers' parenting in
   emotion-regulation development from mid-late adolescence. Developmental Psychology,
   55(2), 377-389, https://doi.org/10.1037/dev0000612. OSF, https://osf.io/su9n6
   (CC BY 4.0), "Supplementary Table S1. Correlation matrix by sex.xlsx". Groups are the
   273 boys and 207 girls (n from the preprint, https://doi.org/10.31234/osf.io/fkh5q);
   the Total columns pool the same people and are not built.

Modification (2026-12-24): reshaped to the long lower-triangle layout in
data/covariance/README.md. Values unchanged, at the precision stored.

Usage: python3 data/covariance/osf_batch_b2.py <out dir>
"""
import csv
import io
import sys
import urllib.request
from pathlib import Path

import openpyxl

IDEA = "https://osf.io/download/2me7y/"
LISSA = "https://osf.io/download/zyk4t/"


def book(url):
    req = urllib.request.Request(url, headers={"User-Agent": "irw-cov-build"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return openpyxl.load_workbook(io.BytesIO(r.read()), data_only=True)


def writer(f):
    w = csv.writer(f)
    w.writerow(["stat", "var1", "var2", "value", "n", "group"])
    return w


def idea(out):
    wb = book(IDEA)
    with open(out / "giovanardi_2026_idea23.csv", "w", newline="", encoding="utf-8") as f:
        w = writer(f)
        for g, n in (("female", 977), ("male", 439)):
            rows = [r for r in wb[f"{g}_pearson"].iter_rows(values_only=True)]
            names = list(rows[0][1:])
            if len(names) != 23 or [r[0] for r in rows[1:]] != names:
                raise SystemExit(f"{g}: unexpected layout")
            m = {(r[0], c): float(r[i + 1]) for r in rows[1:] for i, c in enumerate(names)}
            desc = {r[0]: r for r in wb[f"{g}_desc"].iter_rows(min_row=2, values_only=True)}
            if any(int(desc[v][1]) != n for v in names):
                raise SystemExit(f"{g}: n differs")
            for a, i in enumerate(names):
                for j in names[:a + 1]:
                    if m[(i, j)] != m[(j, i)] or (i == j and m[(i, j)] != 1):
                        raise SystemExit(f"{g}: {i}, {j} not symmetric")
                    w.writerow(["cor", i, j, "1" if i == j else repr(m[(i, j)]), n, g])
            for k, stat in ((2, "mean"), (3, "sd")):
                for v in names:
                    w.writerow([stat, v, "", desc[v][k], n, g])
    print("wrote giovanardi_2026_idea23.csv")


def lissa(out):
    rows = [list(r) for r in book(LISSA).active.iter_rows(values_only=True)]
    body = [r for r in rows[7:] if r[0] and r[0] != "Variable"]
    names = [" ".join(str(r[0]).split()) for r in body]
    if len(names) != 44 or len(set(names)) != 44:
        raise SystemExit("expected 44 variables")
    with open(out / "vanlissa_2019_parentingders44.csv", "w", newline="", encoding="utf-8") as f:
        w = writer(f)
        for k, (g, n) in enumerate((("Boys", 273), ("Girls", 207))):
            if any(rows[6][1 + 3 * j + k] != g for j in range(44)):
                raise SystemExit(f"{g}: column labels differ")
            for a, r in enumerate(body):
                if any(x is not None for x in r[4 + 3 * a:133]):
                    raise SystemExit(f"{names[a]}: value above the diagonal")
                for b in range(a + 1):
                    v = r[1 + 3 * b + k]
                    if not isinstance(v, (int, float)) or (a == b and v != 1):
                        raise SystemExit(f"{g}: {names[a]}, {names[b]}: {v!r}")
                    w.writerow(["cor", names[a], names[b], v, n, g])
    print("wrote vanlissa_2019_parentingders44.csv")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 osf_batch_b2.py <out dir>")
    o = Path(sys.argv[1])
    o.mkdir(parents=True, exist_ok=True)
    idea(o)
    lissa(o)
