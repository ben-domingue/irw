#!/usr/bin/env python3
# Source: https://zenodo.org/records/21995163
# DOI: 10.5281/zenodo.21995163 (data)
#   Carrillo Labella R, Zamarreño Aramendia G (2026). Dataset for: Deconstructing the Illusion of Mastery: Cognitive
#   Recalibration and Productive Failure in Higher Education [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: Dataset_GenAI_Socratic_Scaffolding_Higher_Education.xlsx, Sheet1: a row of block headers, a row of codes, then
#   106 business students, each with PRE_Qk and POST_Qk for Q1-Q17 (1-5), and the depositor's eight block means
#   (Media_GAP1_PRE ... Media_TEORICO_POST, not carried). The block of each item is read from the means' denominators
#   (fifths for GAP1, quarters for the others) and asserted below: every Media_* column equals the mean of its items.
# Tables, item = Qk (the same code at both waves), wave = pre / post: _productive_failure (GAP 1 "Fracaso Productivo y
#   Andamiaje", Q1-Q5), _data_literacy (GAP 2 "Alfabetizacion de Datos y Decision Estrategica", Q6-Q9),
#   _autonomy (GAP 3 "Autonomia y Rol Docente", Q10-Q13), _theoretical_content (GAP 4 "Contenido Teorico
#   (Direccion y Liderazgo)", Q14-Q17).
# id: a row index. ID_Alumno codes (two letters and two digits, e.g. LA13) may be initials, so they are not carried.
# Covariates: none in the file.
# Screens: no timestamp column; 2 student-waves repeat another student's same-wave answers exactly (pinned
#   below); no student's answers repeat another student's at both waves.
# PII: see id above.
# Item text: not shipped -- block names only; the item wording is in the article.
import io
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://zenodo.org/api/records/21995163/files/Dataset_GenAI_Socratic_Scaffolding_Higher_Education.xlsx/content'
N_ROWS = 212
EXPECTED_DUP_ROWS = 2
ID_COL = 'row'
WAVE_COL = 'wave_label'
COVS = {}
COV_MAPS = {}
BLOCKS = {'carrillolabella_2026_productive_failure': ['Q1', 'Q2', 'Q3', 'Q4', 'Q5'],
 'carrillolabella_2026_data_literacy': ['Q6', 'Q7', 'Q8', 'Q9'],
 'carrillolabella_2026_autonomy': ['Q10', 'Q11', 'Q12', 'Q13'],
 'carrillolabella_2026_theoretical_content': ['Q14', 'Q15', 'Q16', 'Q17']}
# (lo, hi) response range per table
RANGES = {'carrillolabella_2026_productive_failure': (1, 5),
 'carrillolabella_2026_data_literacy': (1, 5),
 'carrillolabella_2026_autonomy': (1, 5),
 'carrillolabella_2026_theoretical_content': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

GAPS = {"GAP1": (1, 5), "GAP2": (6, 9), "GAP3": (10, 13), "TEORICO": (14, 17)}


def load(content):
    raw = pd.read_excel(io.BytesIO(content), header=None)
    cols = [str(c).strip() for c in raw.iloc[1]]
    d = raw.iloc[2:].reset_index(drop=True)
    d.columns = cols
    d = d.drop(columns=[c for c in d.columns if c == "nan"])
    assert len(d) == 106 and d["ID_Alumno"].is_unique
    for g, (a, b) in GAPS.items():
        for w in ("PRE", "POST"):
            m = d[[f"{w}_Q{i}" for i in range(a, b + 1)]].astype(float).mean(axis=1)
            assert (m - d[f"Media_{g}_{w}"].astype(float)).abs().max() < 1e-9, (g, w)
    d["row"] = range(1, len(d) + 1)
    long = []
    for w in ("PRE", "POST"):
        x = d[["row"] + [f"{w}_Q{i}" for i in range(1, 18)]].copy()
        x.columns = ["row"] + [f"Q{i}" for i in range(1, 18)]
        x["wave_label"] = w.lower()
        long.append(x)
    return pd.concat(long, ignore_index=True)


def prep(d):
    return d


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = load(r.content)
    assert len(d) == N_ROWS, len(d)
    d = prep(d)
    dups = int(d.drop(columns=[c for c in (ID_COL,) if c], errors="ignore").duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d.duplicated([ID_COL] + ([WAVE_COL] if WAVE_COL else [])).any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        assert not WAVE_COL
        d["id"] = range(1, len(d) + 1)
    if WAVE_COL:
        d["wave"] = d[WAVE_COL]
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = (["wave"] if WAVE_COL else []) + list(COVS.values())
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", WAVE_COL} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
