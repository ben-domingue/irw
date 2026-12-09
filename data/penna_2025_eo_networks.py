#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/BVZOBZ
# DOI: 10.7910/DVN/BVZOBZ (data); paper 10.1590/1982-7849rac2026240371.en
#   Penna B, Brito R (2025). Replication Data for: Entrepreneurial Orientation and SMEs’ Performance: The Role of Business Networks published by Revista de Administração Contemporânea [Data set]. Dataverse. https://doi.org/10.7910/DVN/BVZOBZ
# License: CC0 1.0 (Dataverse record)
# Data: Entrepreneurial Orientarion RAC database.xls, sheet Base, 155 firms, 1-5. Column prefixes are Portuguese
#   (INOV inovatividade, RISC risco, PROA proatividade, NET rede, DES desempenho); DIN is not expanded. The same file is
#   also deposited on Mendeley Data (cyhhvb4gd8); this Dataverse copy (CC0) is the one read.
# Covariates: data-collection wave (ONDA 1-3), manager age. Gender, education, sector and size are unlabelled codes, not carried.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- codes only in the deposit.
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
URL = 'https://dataverse.harvard.edu/api/access/datafile/13095452'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 155
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'ONDA': 'cov_collection_wave', 'IDADE_GESTOR': 'cov_manager_age'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'penna_2025_innovativeness': ['INOV1', 'INOV2', 'INOV3', 'INOV4', 'INOV5'],
 'penna_2025_risk_taking': ['RISC1', 'RISC2', 'RISC3', 'RISC4', 'RISC5'],
 'penna_2025_proactiveness': ['PROA1', 'PROA2', 'PROA3', 'PROA4'],
 'penna_2025_business_networks': ['NET_CLI', 'NET_FOR', 'NET_CON', 'NET_FEI', 'NET_ASS'],
 'penna_2025_din': ['DIN_OPORT', 'DIN_TECH', 'DIN_INOV', 'DIN_PD'],
 'penna_2025_performance': ['DES_VEN', 'DES_LUC', 'DES_CUS', 'DES_SAT', 'DES_QUALI', 'DES_PRDT']}
# (lo, hi) response range per table
RANGES = {'penna_2025_innovativeness': (1, 5),
 'penna_2025_risk_taking': (1, 5),
 'penna_2025_proactiveness': (1, 5),
 'penna_2025_business_networks': (1, 5),
 'penna_2025_din': (1, 5),
 'penna_2025_performance': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'NUM_FUNCLOG_1': 'derived score / grouping, not carried',
 'IDADE_EMPRESALOG_1': 'derived score / grouping, not carried',
 'INOV_SOMA': 'derived score / grouping, not carried',
 'RISC_SOMA': 'derived score / grouping, not carried',
 'PROA_SOMA': 'derived score / grouping, not carried',
 'OE': 'derived score / grouping, not carried',
 'NET_TRANSAC': 'derived score / grouping, not carried',
 'GRUPO': 'derived score / grouping, not carried',
 'NET_EXT': 'derived score / grouping, not carried',
 'NET_SOMA': 'derived score / grouping, not carried',
 'DIN_SOMA': 'derived score / grouping, not carried',
 'DES_FIN': 'derived score / grouping, not carried',
 'DES_OPER': 'derived score / grouping, not carried',
 'DES_SOMA': 'derived score / grouping, not carried',
 'OExNET_TRANS': 'derived score / grouping, not carried',
 'OExNET_EXT': 'derived score / grouping, not carried',
 'OE_centered': 'derived score / grouping, not carried',
 'NET_TRANS_centered': 'derived score / grouping, not carried',
 'NET_EXT_centered': 'derived score / grouping, not carried',
 'OEctrd_x_NET_TRANS_cntrd': 'derived score / grouping, not carried',
 'OEctrd_x_NET_EXT_cntrd': 'derived score / grouping, not carried',
 'COO_1': 'derived score / grouping, not carried',
 'COO_2': 'derived score / grouping, not carried',
 'ClientxOE': 'derived score / grouping, not carried',
 'FornxOE': 'derived score / grouping, not carried',
 'ConcorxOE': 'derived score / grouping, not carried',
 'FeiraxOE': 'derived score / grouping, not carried',
 'AssocxOE': 'derived score / grouping, not carried',
 'G_EO': 'derived score / grouping, not carried',
 'G_NET': 'derived score / grouping, not carried',
 'G_DFIN': 'derived score / grouping, not carried',
 'G_DOP': 'derived score / grouping, not carried',
 'Class_NET': 'derived score / grouping, not carried',
 'G_Innov': 'derived score / grouping, not carried',
 'G_Risk': 'derived score / grouping, not carried',
 'G_Proa': 'derived score / grouping, not carried',
 'ID': 'firm identifier (row index used)',
 'SEXO': 'unlabelled code',
 'GRAU': 'unlabelled education code',
 'CARGO': 'free-text job title',
 'SETOR': 'unlabelled sector code',
 'PORTE': 'unlabelled size code',
 'NUM_FUNC_1': 'number of employees, not carried',
 'IDADE_EMPRESA_1': 'firm age, not carried',
 'FATUR': 'revenue, not carried'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Base', header=0)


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
