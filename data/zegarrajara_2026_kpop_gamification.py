#!/usr/bin/env python3
# Source: https://zenodo.org/records/20691647
# DOI: 10.5281/zenodo.20691647 (data)
#   Zegarra-Jara DJ (2026). Gamification, User Experience and Loyalty in K-pop Fandoms: Survey Dataset from Peru
#   [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Gamificación en el K-pop - Limpia Versión Final.xlsx", sheet "Respuestas de formulario 1": Google Forms
#   export, 436 Peruvian K-pop fans (cleaned version). Items G1-G8 are 0-4 and every other item 1-7, as observed; the
#   record gives no anchors.
# Tables, item = the deposit's code: _gamification (G1-G8, 0-4), the three user-experience blocks _ux1 (EX1.1-1.6),
#   _ux2 (EX2.1-2.6), _ux3 (EX3.1-3.4) (1-7; the record does not name the three experience dimensions), _loyalty
#   (F1-F4, "fidelidad", 1-7).
# Covariates: cov_gender, cov_age (years, as entered), cov_occupation (as labelled, slugged Spanish). Not carried:
#   the timestamp, two consent/screen questions that are "Si" for everyone, Zona (geographic, dropped by rule),
#   favourite group (free text) and Estimulos (multi-select list).
# Screens: timestamps span 70 days, median gap 30 min; no whole-row duplicates and no duplicate item patterns.
# PII: none (no names or emails).
# Item text: not shipped -- codes only in the deposit.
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
URL = 'https://zenodo.org/api/records/20691647/files/Gamificaci%C3%B3n%20en%20el%20K-pop%20-%20Limpia%20Versi%C3%B3n%20Final.xlsx/content'
N_ROWS = 436
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'Edad': 'cov_age', 'Género': 'cov_gender', 'Ocupación': 'cov_occupation'}
COV_MAPS = {}
BLOCKS = {'zegarrajara_2026_gamification': ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7', 'G8'],
 'zegarrajara_2026_ux1': ['EX1.1', 'EX1.2', 'EX1.3', 'EX1.4', 'EX1.5', 'EX1.6'],
 'zegarrajara_2026_ux2': ['EX2.1', 'EX2.2', 'EX2.3', 'EX2.4', 'EX2.5', 'EX2.6'],
 'zegarrajara_2026_ux3': ['EX3.1', 'EX3.2', 'EX3.3', 'EX3.4'],
 'zegarrajara_2026_loyalty': ['F1', 'F2', 'F3', 'F4']}
# (lo, hi) response range per table
RANGES = {'zegarrajara_2026_gamification': (0, 4),
 'zegarrajara_2026_ux1': (1, 7),
 'zegarrajara_2026_ux2': (1, 7),
 'zegarrajara_2026_ux3': (1, 7),
 'zegarrajara_2026_loyalty': (1, 7)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Disposición': 'consent, constant',
 'Estímulos': 'multi-select list',
 'Grupo favorito': 'free text',
 'Influencia': 'screen, constant',
 'Marca temporal': 'timestamp',
 'Zona': 'geographic, dropped by rule'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


def prep(d):
    assert (d["Disposición"] == "Sí").all() and (d["Influencia"] == "Sí").all()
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
