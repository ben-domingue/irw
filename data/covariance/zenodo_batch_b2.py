"""Covariance family (irw_cov, source = "cov"): two observed correlation matrices
deposited on Zenodo without their raw data.

1. cordovadelgado_2025_buss19 -- Cordova-Delgado, M., Guevara-Saravia, M. A.,
   Munoz-Aguirre, M., Puza-Mendoza, G. M., & Oyola-Garcia, A. E. (2025).
   Analisis de la matriz de correlaciones empleada en Consistencia del
   Cuestionario de Agresion de Buss y Perry en estudiantes universitarias
   peruanas de Enfermeria. Zenodo, https://doi.org/10.5281/zenodo.14816792
   (CC BY 4.0). One PDF page, read with `pdftotext -layout`. N = 175 (deposit
   description and the article, Rev Inf Cient 104, e4794). The page prints means
   and STANDARD ERRORS ("EE = error estandar"), not SDs, so only the mean rows are
   written. Significance stars are dropped and decimal commas become points.
2. ma_2026_teacheraiuse9 -- Ma, D., & Wang, X. (2026). Replication package for
   "Beyond Intention: Self-Efficacy as the Strongest Partial Correlate of Teachers'
   Self-Reported AI-Use Frequency". Zenodo, https://doi.org/10.5281/zenodo.23685198
   (CC BY 4.0). output/exploratory_results.json holds N = 12,834 and the means, SDs
   and Pearson correlations of nine scale means (blocks A-I), computed with
   np.corrcoef by code/03_exploratory_checks.py in the deposit. The four-construct
   output/aggregate_correlations.csv is checked against it and gives the four
   alphas (output/aggregate_descriptives.csv).
   output/model_implied_correlations.csv is model output and is not used.

Modification (2026-12-24): reshaped to the long lower-triangle layout in
data/covariance/README.md. Values unchanged, at the precision printed or stored.

Usage: python3 data/covariance/zenodo_batch_b2.py <out dir>   (needs pdftotext)
"""
import csv
import io
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

API = "https://zenodo.org/api/records/{}/files/{}/content"
BUSS = (14816792, "Análisis de la matriz de correlaciones empleada en Consistencia del Cuestionario "
        "de Agresión de Buss y Perry en estudiantes universitarias peruanas de Enfermería.pdf")
MA = (23685198, "需要上传的材料.zip")
CONSTRUCT = {"A": "AI literacy", "B": "AI self-efficacy", "C": "Self-reported AI-use frequency",
             "D": "Behavioral intention", "E": "Work stress", "F": "Knowledge acquisition",
             "G": "Innovative work behavior", "H": "Job crafting", "I": "AI uncertainty"}


def get(rec, name):
    req = urllib.request.Request(API.format(rec, urllib.parse.quote(name)),
                                 headers={"User-Agent": "irw-cov-build"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def write(out, table, names, cor, n, extra):
    with open(out / f"{table}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["stat", "var1", "var2", "value", "n"])
        for a, i in enumerate(names):
            for j in names[:a]:
                w.writerow(["cor", i, j, cor[(j, i)], n])
            w.writerow(["cor", i, i, "1", n])
        for stat, vals in extra:
            for i in names:
                if i in vals:
                    w.writerow([stat, i, "", vals[i], n])
    print(f"wrote {table}.csv: {len(names)} variables")


def buss(out):
    txt = subprocess.run(["pdftotext", "-layout", "-", "-"], input=get(*BUSS),
                         capture_output=True, check=True).stdout.decode("utf-8")
    names, mean, cor = [f"P{i}" for i in range(1, 20)], {}, {}
    for line in txt.split("\n"):
        m = re.match(r"\s*(P\d+)\s+(\d,\d\d)\s+(\d,\d\d)\s+(.*)$", line)
        if not m:
            continue
        i, cells = names.index(m[1]), m[4].split()
        if len(cells) != 19 - i or cells[0] != "1":
            raise SystemExit(f"{m[1]}: unexpected row {cells}")
        mean[m[1]] = m[2].replace(",", ".")
        for j, c in zip(names[i + 1:], cells[1:]):
            if not re.fullmatch(r"-?0,\d{3}\*{0,2}", c):
                raise SystemExit(f"{m[1]}, {j}: {c!r}")
            cor[(m[1], j)] = c.rstrip("*").replace(",", ".")
    if len(mean) != 19 or len(cor) != 171:
        raise SystemExit("matrix not read in full")
    write(out, "cordovadelgado_2025_buss19", names, cor, 175, [("mean", mean)])


def ma(out):
    z = zipfile.ZipFile(io.BytesIO(get(*MA)))
    d = json.loads(z.read("output/exploratory_results.json"))
    if d["N"] != 12834 or len(d["corr"]) != 36:
        raise SystemExit("unexpected contents")
    names = list(CONSTRUCT)
    cor = {tuple(k.split("-")): repr(v) for k, v in d["corr"].items()}
    back = {v: k for k, v in CONSTRUCT.items()}
    rd = lambda p: csv.DictReader(io.StringIO(z.read(p).decode("utf-8")))
    for r in rd("output/aggregate_correlations.csv"):
        for c, v in r.items():
            if c != "construct" and c != r["construct"]:
                k = tuple(sorted((back[r["construct"]], back[c])))
                if abs(float(v) - float(cor[k])) > 0.00056:
                    raise SystemExit(f"{k}: {v} against {cor[k]}")
    rel = {back[r["construct"]]: r["cronbach_alpha"] for r in rd("output/aggregate_descriptives.csv")}
    L = lambda x: CONSTRUCT[x]
    write(out, "ma_2026_teacheraiuse9", [L(x) for x in names],
          {(L(a), L(b)): v for (a, b), v in cor.items()}, d["N"],
          [("mean", {L(k): repr(v) for k, v in d["means"].items()}),
           ("sd", {L(k): repr(v) for k, v in d["sds"].items()}),
           ("rel", {L(k): v for k, v in rel.items()})])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 zenodo_batch_b2.py <out dir>")
    o = Path(sys.argv[1])
    o.mkdir(parents=True, exist_ok=True)
    buss(o)
    ma(o)
