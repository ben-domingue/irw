#!/usr/bin/env python3
# Source: https://zenodo.org/records/15596604
# DOI: 10.5281/zenodo.15596604 (data)
#   Sarmiento Fernandez AF (2025). Survey of determinants of acceptance of mobile banking used by livestock farmers,
#   Antioquia, Colombia [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Encuesta ganaderos (respuestas).xlsx", Google Forms export: 132 livestock farmers in Antioquia, Spanish.
#   Respondents who did not consent are dropped (asserted below); 113 farmers answered the agreement statements. Twenty-two agreement statements answered on five
#   labelled points, mapped 1 = Totalmente en desacuerdo, 2 = En desacuerdo, 3 = Ni de acuerdo ni en desacuerdo, 4 = De
#   acuerdo, 5 = Totalmente de acuerdo.
# Tables: the deposit names no constructs; the statements fall in UTAUT-shaped blocks of four, four, four, three,
#   three, three and one in the form's order, read here by their wording (IRW's reading): _performance_expectancy
#   (s01-s04), _effort_expectancy (s05-s08), _social_influence (s09-s12), _perceived_security (s13-s15),
#   _behavioral_intention (s19-s21). Not carried: s16-s18 (a usage guide, system reliability, having seen others use
#   it -- no common construct) and s22 (a single recommendation item). item = s01..s22, the statement's position in
#   the form, asserted on the first and last stems; the full wording is in the column headers.
# id: a row index.
# Covariates: cov_age (years), cov_gender (Hombre/Mujer), cov_socioeconomic_stratum (1-3), cov_livestock_main
#   (Si/No), cov_education (labelled level). The other usage/access questions (internet, devices, frequency, products)
#   are single categorical questions, not carried; the distance-to-town question is dropped under the geographic rule.
# Screens: timestamps span 174 days, median gap 3.4 min. No whole-row duplicates; 49 respondents straightline the
#   agreement block, which accounts for the 47 repeated item patterns -- kept as respondents.
# PII: none (no names or emails).
# Item text: available as the column headers (Spanish stems); not shipped this batch.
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
URL = 'https://zenodo.org/api/records/15596604/files/Encuesta%20ganaderos%20(respuestas).xlsx/content'
N_ROWS = 132
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'ESCOLARIDAD': 'cov_education',
 'ESTRATO': 'cov_socioeconomic_stratum',
 'Edad': 'cov_age',
 'GANADERIA': 'cov_livestock_main',
 'Genero': 'cov_gender'}
COV_MAPS = {}
BLOCKS = {'sarmiento_2025_performance_expectancy': ['s01', 's02', 's03', 's04'],
 'sarmiento_2025_effort_expectancy': ['s05', 's06', 's07', 's08'],
 'sarmiento_2025_social_influence': ['s09', 's10', 's11', 's12'],
 'sarmiento_2025_perceived_security': ['s13', 's14', 's15'],
 'sarmiento_2025_behavioral_intention': ['s19', 's20', 's21']}
# (lo, hi) response range per table
RANGES = {'sarmiento_2025_performance_expectancy': (1, 5),
 'sarmiento_2025_effort_expectancy': (1, 5),
 'sarmiento_2025_social_influence': (1, 5),
 'sarmiento_2025_perceived_security': (1, 5),
 'sarmiento_2025_behavioral_intention': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'CONSENT': 'consent (non-consenting rows dropped)',
 'DEFINITION': 'empty definition column',
 'DISTANCIA': 'distance to town, geographic, dropped by rule',
 'Marca temporal': 'timestamp',
 'OTHER_0': 'single categorical usage/access question',
 'OTHER_1': 'single categorical usage/access question',
 'OTHER_2': 'single categorical usage/access question',
 'OTHER_3': 'single categorical usage/access question',
 'OTHER_4': 'single categorical usage/access question',
 'OTHER_5': 'single categorical usage/access question',
 'OTHER_6': 'single categorical usage/access question',
 'OTHER_7': 'single categorical usage/access question',
 'OTHER_8': 'single categorical usage/access question',
 'OTHER_9': 'single categorical usage/access question',
 's16': 'no common construct (guide, reliability, seen others)',
 's17': 'no common construct (guide, reliability, seen others)',
 's18': 'no common construct (guide, reliability, seen others)',
 's22': 'single recommendation item'}

LIK = {"Totalmente en desacuerdo": 1, "En desacuerdo": 2, "Ni de acuerdo ni en desacuerdo": 3, "De acuerdo": 4,
       "Totalmente de acuerdo": 5}


def load(content):
    d = pd.read_excel(io.BytesIO(content))
    cols = list(d.columns)
    first = next(i for i, c in enumerate(cols) if str(c).startswith("Te desempeñarías mejor"))
    assert len(cols) - first == 22 and str(cols[-1]).startswith("Recomendaría a otros"), (first, len(cols))
    ren = {cols[first + k]: f"s{k + 1:02d}" for k in range(22)}
    for c in cols:
        s = str(c)
        if s.startswith("CONSENTIMIENTO"): ren[c] = "CONSENT"
        elif s.startswith("Definición de Banca"): ren[c] = "DEFINITION"
        elif s.startswith("Genero"): ren[c] = "Genero"
        elif s.startswith("¿Cuál es su estrato"): ren[c] = "ESTRATO"
        elif s.startswith("¿La ganadería es su principal"): ren[c] = "GANADERIA"
        elif s.startswith("¿Cuál es la distancia"): ren[c] = "DISTANCIA"
        elif s.startswith("¿Cuál es el máximo nivel de escolaridad"): ren[c] = "ESCOLARIDAD"
    d = d.rename(columns=ren)
    other = [c for c in d.columns if c not in set(ren.values()) | {"Marca temporal", "Edad"}]
    d = d.rename(columns={c: f"OTHER_{i}" for i, c in enumerate(other)})
    return d


def prep(d):
    assert set(d["CONSENT"].dropna()) <= {"Si", "No"}
    d = d[d["CONSENT"] == "Si"].reset_index(drop=True)
    for c in [f"s{i:02d}" for i in range(1, 23)]:
        bad = set(d[c].dropna()) - set(LIK)
        assert not bad, (c, bad)
        d[c] = d[c].map(LIK)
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
