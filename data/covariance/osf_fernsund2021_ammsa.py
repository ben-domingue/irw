"""Covariance family (irw_cov, source = "cov"): sample covariances of the 30 items of the
Swedish Acceptance of Modern Myths About Sexual Aggression Scale (AMMSA).

Source: Fernsund, H. E., & Luke, T. J. (2021). Measuring Rape Myth Acceptance in Sweden:
Psychometric Properties of a Swedish Translation of The Acceptance of Modern Myths About
Sexual Aggression Scale. PsyArXiv, https://doi.org/10.31234/osf.io/h79t8 (CC BY 4.0).
Matrix: OSF, https://osf.io/b6qf7 (CC BY 4.0), "CFA four-factor model.AmosOutput", table
"Sample Covariances (Group number 1)": the observed moments, not the implied ones.

The file is read as text; nothing in it is run. The script checks N (386) and that the
covariances imply the file's own Sample Correlations. Those agree with the deposit's
"Bivariate correlations between AMMSA items.pdf" within rounding in the 434 cells of 435
that could be read from the PDF (compared on 2026-12-24). The deposit also has
the matrix for 511 people, which adds those who failed the attention check; not stored.

Modification (2026-12-24): reshaped to the long lower-triangle layout in
data/covariance/README.md, items in numeric order. Values unchanged, at the precision stored.

Usage: python3 data/covariance/osf_fernsund2021_ammsa.py <out dir>
"""
import csv
import re
import sys
import urllib.request
from pathlib import Path

URL = "https://osf.io/download/f2wcz/"
TABLE = "fernsund_2021_ammsa30"


def matrix(s, name):
    i = s.index(f'summary="{name} (Group number 1)"')
    d = {}
    rows = []
    for r in re.findall(r"<tr.*?</tr>", s[i:s.index("</table>", i)], re.S):
        x = [float(v.replace(",", ".")) for v in re.findall(r'<td[^>]* ?x="([^"]+)"', r)]
        if x:
            rows.append((re.search(r"AMMSA_\d\d_\w+", r).group(0), x))
    for i, (a, x) in enumerate(rows):
        if len(x) != i + 1:
            raise SystemExit(f"{name}: row {a} has {len(x)} values")
        for j, v in enumerate(x):
            d[a, rows[j][0]] = d[rows[j][0], a] = v
    return sorted(a for a, _ in rows), d


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "irw-cov-build"})
    with urllib.request.urlopen(req, timeout=300) as r:
        s = r.read().decode("utf-8")
    if re.findall(r"Sample size = (\d+)", s) != ["386"]:
        raise SystemExit("unexpected sample size")
    v, c = matrix(s, "Sample Covariances")
    v2, k = matrix(s, "Sample Correlations")
    if v != v2 or [int(x[6:8]) for x in v] != list(range(1, 31)):
        raise SystemExit("unexpected items")
    with open(out / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["stat", "var1", "var2", "value", "n"])
        for i, a in enumerate(v):
            for b in v[:i + 1]:
                if abs(c[a, b] / (c[a, a] * c[b, b]) ** 0.5 - k[a, b]) > 1e-9:
                    raise SystemExit(f"{a}, {b}: covariance and correlation disagree")
                w.writerow(["cov", a, b, c[a, b], 386])
    print(f"wrote {TABLE}.csv: 30 items, n = 386")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 osf_fernsund2021_ammsa.py <out dir>")
    main(sys.argv[1])
