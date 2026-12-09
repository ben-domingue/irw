#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.27173424.v1
# DOI: 10.6084/m9.figshare.27173424.v1 (data)
#   Gama Z (2024). Dataset on qualitative and quantitative research on barriers to patient safety culture assessments. [Data set]. figshare. https://doi.org/10.6084/m9.figshare.27173424.v1
# License: CC BY 4.0 (figshare record)
# Data: 'Database - quanti.xlsx', sheet Brutos (436 rows, 272 answering any statement). Labels Discordo totalmente ..
#   Concordo totalmente coded 1-5. The Coorden sheet is a subset of these respondents.
# Covariates: NSP role (coordinator / member / other).
# Screens: 2 whole-row duplicates over the 23 items + role: one straightliner pair and one pair with a varied pattern
#   (four values); kept, pinned.
# PII: federal unit of the hospital dropped (geographic); response IDs replaced by row index.
# Item text: not shipped -- cheap later: the sheet headers carry the Portuguese statements.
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
URL = 'https://ndownloader.figshare.com/files/49618665'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 272
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 2
ID_COL = None
COVS = {'nsp_role': 'cov_nsp_role'}
COV_MAPS = {'cov_nsp_role': {'Sou coordenador(a) do NSP': 'nsp_coordinator',
                  'Sou membro(a) do NSP': 'nsp_member',
                  'Outros': 'other'}}
RENAME = {}
BLOCKS = {'gama_2024_pscs_barriers': ['eq_1',
                             'eq_2',
                             'eq_3',
                             'eq_4',
                             'eq_5',
                             'eq_6',
                             'eq_7',
                             'ext_1',
                             'ext_2',
                             'ext_3',
                             'ext_4',
                             'ext_5',
                             'ext_6',
                             'hosp_1',
                             'hosp_2',
                             'hosp_3',
                             'hosp_4',
                             'hosp_5',
                             'hosp_6',
                             'hosp_7',
                             'lead_1',
                             'lead_2',
                             'lead_3']}
# (lo, hi) response range per table
RANGES = {'gama_2024_pscs_barriers': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Brutos', header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


CODES = ['eq_1', 'eq_2', 'eq_3', 'eq_4', 'eq_5', 'eq_6', 'eq_7', 'ext_1', 'ext_2', 'ext_3', 'ext_4', 'ext_5', 'ext_6', 'hosp_1', 'hosp_2', 'hosp_3', 'hosp_4', 'hosp_5', 'hosp_6', 'hosp_7', 'lead_1', 'lead_2', 'lead_3']
LIKERT = {"Discordo totalmente": 1, "Discordo": 2, "Indiferente": 3, "Concordo": 4, "Concordo totalmente": 5}


def prep(d):
    """the 23 statement columns (sheet columns 6-28, Portuguese wording, numbered 1-7, 1-6, 1-7, 1-3 within four
    sections) are renamed by position and their labels mapped to 1-5. Respondents with no statement answered are
    dropped (436 -> 272). Not carried: response ID and seed (platform), submit date, last page, start language,
    the free second NSP question, and the hospital's federal unit (geographic)."""
    st = list(d.columns[6:29])
    assert st[0].startswith("1. Existem outras") and st[-1].startswith("3.")
    d = d.rename(columns=dict(zip(st, CODES)))
    for c in CODES:
        assert set(d[c].dropna()) <= set(LIKERT), (c, set(d[c].dropna()) - set(LIKERT))
        d[c] = d[c].map(LIKERT)
    d = d[d[CODES].notna().any(axis=1)]
    role = d.columns[29]
    return d[[role] + CODES].rename(columns={role: "nsp_role"}).reset_index(drop=True)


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
