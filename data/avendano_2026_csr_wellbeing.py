#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/dtg8c5bxbf
# DOI: 10.17632/dtg8c5bxbf.1 (data)
#   Avendaño-Rito MdC, Leyva-Hernández SN, Cruz-Cruz E (2026). Corporate social responsability and well-being in Oaxaca, Mexico [Data set]. Mendeley Data. https://doi.org/10.17632/dtg8c5bxbf.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: Data CSR.xlsx, sheet 'Data set CSR', 184 respondents, 1-5. Block names are the Spanish prefixes read with
#   the record description (CSR and subjective well-being): ETIC etica, FILA filantropica, AMBI ambiental, LEGA legal,
#   PRSE productos/servicios, BIES/BIEE/BISE bienestar emocional/economico/social, UNI universalismo, SEGU seguridad,
#   TRAD tradicion, IDEN identidad; PREA is not expanded.
# Covariates: gender (deposited code).
# Screens: 2 whole-row duplicates: three straightliners (one value on every item); kept, pinned.
# PII: none
# Item text: not shipped -- codes only in the deposit.
import io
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

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://data.mendeley.com/public-api/zip/dtg8c5bxbf/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Corporate social responsability and well-being in/Data CSR.xlsx'
N_ROWS = 184
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 2
ID_COL = None
COVS = {'GENE': 'cov_gender'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'avendano_2026_csr_ethical': ['ETIC1', 'ETIC2', 'ETIC3', 'ETIC4', 'ETIC5', 'ETIC6', 'ETIC7', 'ETIC8', 'ETIC9'],
 'avendano_2026_csr_philanthropic': ['FILA1', 'FILA2', 'FILA3', 'FILA4', 'FILA5', 'FILA6'],
 'avendano_2026_csr_environmental': ['AMBI1', 'AMBI2', 'AMBI3', 'AMBI4', 'AMBI5', 'AMBI6', 'AMBI7', 'AMBI8'],
 'avendano_2026_csr_legal': ['LEGA1', 'LEGA2', 'LEGA3', 'LEGA4', 'LEGA5'],
 'avendano_2026_csr_products_services': ['PRSE1', 'PRSE2', 'PRSE3', 'PRSE4', 'PRSE5', 'PRSE6', 'PRSE7', 'PRSE8'],
 'avendano_2026_wb_emotional': ['BIES1', 'BIES2', 'BIES3', 'BIES4', 'BIES5', 'BIES6'],
 'avendano_2026_wb_economic': ['BIEE1', 'BIEE2', 'BIEE3', 'BIEE4', 'BIEE5'],
 'avendano_2026_wb_social': ['BISE1', 'BISE2', 'BISE3', 'BISE4', 'BISE5'],
 'avendano_2026_values_universalism': ['UNI1',
                                       'UNI2',
                                       'UNI3',
                                       'UNI4',
                                       'UNI5',
                                       'UNI6',
                                       'UNI7',
                                       'UNI8',
                                       'UNI9',
                                       'UNI10',
                                       'UNI11',
                                       'UNI12'],
 'avendano_2026_values_security': ['SEGU1', 'SEGU2', 'SEGU3', 'SEGU4', 'SEGU5', 'SEGU6', 'SEGU7', 'SEGU8', 'SEGU9'],
 'avendano_2026_values_tradition': ['TRAD1', 'TRAD2', 'TRAD3', 'TRAD4', 'TRAD5', 'TRAD6', 'TRAD7', 'TRAD8', 'TRAD9'],
 'avendano_2026_identity': ['IDEN1', 'IDEN2', 'IDEN3', 'IDEN4', 'IDEN5', 'IDEN6', 'IDEN7', 'IDEN8', 'IDEN9'],
 'avendano_2026_prea': ['PREA1', 'PREA2', 'PREA3', 'PREA4', 'PREA5', 'PREA6', 'PREA7', 'PREA8', 'PREA9']}
# (lo, hi) response range per table
RANGES = {'avendano_2026_csr_ethical': (1, 5),
 'avendano_2026_csr_philanthropic': (1, 5),
 'avendano_2026_csr_environmental': (1, 5),
 'avendano_2026_csr_legal': (1, 5),
 'avendano_2026_csr_products_services': (1, 5),
 'avendano_2026_wb_emotional': (1, 5),
 'avendano_2026_wb_economic': (1, 5),
 'avendano_2026_wb_social': (1, 5),
 'avendano_2026_values_universalism': (1, 5),
 'avendano_2026_values_security': (1, 5),
 'avendano_2026_values_tradition': (1, 5),
 'avendano_2026_identity': (1, 5),
 'avendano_2026_prea': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Data set CSR', header=0)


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
