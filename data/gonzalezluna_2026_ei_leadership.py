#!/usr/bin/env python3
# Source: https://zenodo.org/records/21517220
# DOI: 10.5281/zenodo.21517220 (data)
#   Gonzalez Luna F (2026). Base de datos Inteligencia Emocional y Liderazgo Distribuido. [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21517220
# License: CC BY 4.0 (Zenodo record)
# Data: Base de datos Liderazgo Situado e Inteligencia Emocional.sav, 410 respondents, 1-5; SPSS variable labels
#   carry the Spanish statements. The deposit's distributed-leadership total is not the plain item sum; items ship raw.
# Covariates: gender, age, sector, role, education, school level worked in, tenure band.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- cheap later: SPSS variable labels carry the Spanish statements.
import io
import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = Path(os.environ.get("IRW_OUT_DIR") or REPO_ROOT / "automated_finding" / "irw_output")
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://zenodo.org/api/records/21517220/files/Base%20de%20datos%20Liderazgo%20Situado%20e%20Inteligencia%20Emocional.sav/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 410
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'SEXO': 'cov_gender',
 'EDAD': 'cov_age',
 'LABORA': 'cov_sector',
 'GESTIÓN': 'cov_role',
 'ESTUDIOS': 'cov_education',
 'NIVELEDUCA': 'cov_school_level',
 'ANTIGÜEDAD': 'cov_tenure_band'}
COV_MAPS = {'cov_gender': {1.0: 'female', 2.0: 'male', 3.0: 'neither', 4.0: 'unsure'},
 'cov_sector': {1.0: 'public', 2.0: 'private', 3.0: 'both'},
 'cov_role': {1.0: 'teaching',
              2.0: 'administrative',
              3.0: 'directive',
              4.0: 'supervision',
              5.0: 'maintenance',
              6.0: 'other'},
 'cov_education': {1.0: 'primary', 2.0: 'secondary', 3.0: 'upper_secondary', 4.0: 'bachelor', 5.0: 'postgraduate'},
 'cov_school_level': {1.0: 'preschool', 2.0: 'primary', 3.0: 'secondary', 4.0: 'upper_secondary', 5.0: 'higher'},
 'cov_tenure_band': {1.0: 'under_1', 2.0: '1_5', 3.0: '6_10', 4.0: '11_15', 5.0: '16_20', 6.0: '21_plus'}}
RENAME = {}
BLOCKS = {'gonzalezluna_2026_emotional_intelligence': ['CAMBIAN',
                                              'POSITIVA',
                                              'FACIALES',
                                              'EXPERIMENTO',
                                              'TONODEVOZ',
                                              'INTERPRETAR',
                                              'EMPRENDO',
                                              'CONFIAR',
                                              'ANTICIPO',
                                              'POSIBILIDADES',
                                              'DESAFÍO',
                                              'ESPERO',
                                              'MISPROBLM',
                                              'MIRARLA',
                                              'FELICITO',
                                              'COMPARTIR',
                                              'FELIZ',
                                              'BUENHUMOR',
                                              'NUEVAIDEA',
                                              'ANTES',
                                              'EVENTOS',
                                              'ÁNIMO',
                                              'IMPRESIÓN',
                                              'SUPERAR',
                                              'CAMBIOVEO'],
 'gonzalezluna_2026_distributed_leadership': ['LIBERTAD',
                                              'TAREASGRAL',
                                              'TOMADECIS',
                                              'DECIDO',
                                              'ELECCIÓN',
                                              'GUSTO',
                                              'ÉXITOS',
                                              'INNOVO',
                                              'MODIFICO',
                                              'NECESIDADES',
                                              'OCURREN',
                                              'ACTSERVICIO',
                                              'SATISFACER',
                                              'INICIATIVA',
                                              'PRESUPUESTO',
                                              'EXPRESO',
                                              'COORDINAR',
                                              'RENDICIÓN',
                                              'ENCOMIENDAN',
                                              'CREATIVO',
                                              'ADMINISTRATIVAS',
                                              'CAPACIDADES']}
# (lo, hi) response range per table
RANGES = {'gonzalezluna_2026_emotional_intelligence': (1, 5), 'gonzalezluna_2026_distributed_leadership': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'INTELEMOC': 'total / mean / outlier-screen derived score, not carried',
 'LIDERADIST': 'total / mean / outlier-screen derived score, not carried',
 'INTELEMOC_m': 'total / mean / outlier-screen derived score, not carried',
 'LIDERADIST_m': 'total / mean / outlier-screen derived score, not carried',
 'z_huber': 'total / mean / outlier-screen derived score, not carried',
 'atipico_huber': 'total / mean / outlier-screen derived score, not carried',
 'LIDERADIST_wins': 'total / mean / outlier-screen derived score, not carried'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    import pyreadstat, tempfile
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content); f.flush()
        d, _ = pyreadstat.read_sav(f.name, user_missing=False)
    return d


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    return d


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    content = zipfile.ZipFile(io.BytesIO(r.content)).read(ZIP_MEMBER) if ZIP_MEMBER else r.content
    d = load(content)
    d.columns = [str(c).strip() for c in d.columns]
    d = d.rename(columns=RENAME)
    d = prep(d)
    assert len(d) == N_ROWS, len(d)
    if ID_COL:
        assert (d[[ID_COL, "wave"]] if "wave" in d else d[ID_COL]).duplicated().sum() == 0, "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[src] = d[src].map(lambda v: v.strip() if isinstance(v, str) else v)
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        else:
            d[cov] = d[src]
    covs = list(dict.fromkeys(COVS.values()))
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    dup_cols = items_all + [c for c in COVS if c not in items_all] + (["wave"] if "wave" in d else [])
    dups = int(d[dup_cols].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicates", dups)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", "wave"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        wv = ["wave"] if name in WAVE_TABLES else []
        src = d if (wv or "wave" not in d) else d[d["wave"] == WAVE_BASE]
        t = src[["id"] + wv + covs + items].melt(id_vars=["id"] + wv + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        if name in DROP_VALUES:
            t.loc[t["resp"].isin(DROP_VALUES[name]), "resp"] = np.nan
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + wv + covs].sort_values(["id"] + wv + ["item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
