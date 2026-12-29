"""Covariance family (irw_cov, source = "cov"): item correlations of the Psychopathy
Checklist-Revised (PCL-R) in the NIMH sample of U.S. offenders.

Source: Verschuere, B., van Ghesel Grothe, S., Waldorp, L., Watts, A. L., Lilienfeld, S. O.,
Edens, J. F., Skeem, J. L., & Noordhof, A. (2018). What features of psychopathy might be
central? A network analysis of the Psychopathy Checklist-Revised (PCL-R) in three large
samples. Journal of Abnormal Psychology, 127(1), 51-65, https://doi.org/10.1037/abn0000315.
Matrix: "correlation matrix NIMH.csv", OSF, https://osf.io/4habq.

Licence: the OSF project states none. Bruno Verschuere gave written permission by email on
2026-12-24; shared as CC BY 4.0, the terms proposed in the request.

The matrix is polychoric: the deposited script (R_qgraph&bootnet.R) computes it with
qgraph::cor_auto(), whose defaults are polychoric correlations for ordinal items and
pairwise deletion. Only the sample N (1,559) is given, so n is an upper bound.
The Wisconsin and Dutch matrices are not deposited.

Modification (2026-12-25): reshaped to the long lower-triangle layout in
data/covariance/README.md. Values unchanged, copied as text.

Usage: python3 data/covariance/osf_verschuere2018_pclr.py <out dir>
"""
import csv
import hashlib
import io
import sys
import urllib.request
from pathlib import Path

TABLE = "verschuere_2018_pclr20"
URL = "https://osf.io/download/4kcjr/"
SHA256 = "114c77a389b9f133ce114bf3e7a6593b8fab473de14d85017728b8bdfea859cc"
N = 1559


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "irw-cov-build"})
    with urllib.request.urlopen(req, timeout=300) as r:
        raw = r.read()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise SystemExit("the deposited file has changed: check it before rebuilding")
    head, *rows = csv.reader(io.StringIO(raw.decode("ascii")))
    names = head[1:]
    if names != [f"PCL{i}" for i in range(1, 21)] or [r[0] for r in rows] != names:
        raise SystemExit("unexpected row or column names")
    m = [r[1:] for r in rows]
    for i in range(20):
        for j in range(i):
            if abs(float(m[i][j]) - float(m[j][i])) > 1e-12:
                raise SystemExit(f"not symmetric at {names[i]}, {names[j]}")
    with open(out / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["stat", "var1", "var2", "value", "n"])
        for i, a in enumerate(names):
            for j in range(i + 1):
                w.writerow(["cor", a, names[j], m[i][j], N])
    print(f"wrote {TABLE}.csv: 20 items, n = {N}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 osf_verschuere2018_pclr.py <out dir>")
    main(sys.argv[1])
