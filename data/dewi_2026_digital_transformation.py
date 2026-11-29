#!/usr/bin/env python3
# Source: https://zenodo.org/records/18138574
# DOI: 10.5281/zenodo.18138574 (data)
#   Dewi AAIMH, Sofian JW, Simangunsong AKA, Syahchari DH (2026). Why Do Some Digital Transformation Initiatives
#   Succeed? Evidence from Indonesia's Pulp and Paper Sector [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: the record's one workbook: a row of English statements ("In my organization, ..."), a row of item codes, then
#   183 professionals in Indonesia's pulp and paper industry (the record's N). No anchors; every response is within
#   1-5, so 1-5.
# Tables, item = the deposit's code, constructs from the record abstract (digital leadership, digital infrastructure,
#   digital literacy, digital transformation): _digital_leadership (DL1-13), _digital_infrastructure (DI1-5),
#   _digital_literacy (DLT1-15), _digital_transformation (DT1-6).
# id: a row index.
# Covariates: none in the file.
# Screens: 12 rows repeat another row exactly; all 12 are straightliners, scattered through the file; kept. Pinned
#   below.
# PII: none.
# Item text: the English statements are the first header row (not shipped here).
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
URL = 'https://zenodo.org/api/records/18138574/files/Why%20Do%20Some%20Digital%20Transformation%20Initiatives%20Succeed%3F%20Evidence%20from%20Indonesia%E2%80%99s%20Pulp%20and%20Paper%20Sector.xlsx/content'
N_ROWS = 183
EXPECTED_DUP_ROWS = 12
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'dewi_2026_digital_leadership': ['DL1',
                                  'DL2',
                                  'DL3',
                                  'DL4',
                                  'DL5',
                                  'DL6',
                                  'DL7',
                                  'DL8',
                                  'DL9',
                                  'DL10',
                                  'DL11',
                                  'DL12',
                                  'DL13'],
 'dewi_2026_digital_infrastructure': ['DI1', 'DI2', 'DI3', 'DI4', 'DI5'],
 'dewi_2026_digital_literacy': ['DLT1',
                                'DLT2',
                                'DLT3',
                                'DLT4',
                                'DLT5',
                                'DLT6',
                                'DLT7',
                                'DLT8',
                                'DLT9',
                                'DLT10',
                                'DLT11',
                                'DLT12',
                                'DLT13',
                                'DLT14',
                                'DLT15'],
 'dewi_2026_digital_transformation': ['DT1', 'DT2', 'DT3', 'DT4', 'DT5', 'DT6']}
# (lo, hi) response range per table
RANGES = {'dewi_2026_digital_leadership': (1, 5),
 'dewi_2026_digital_infrastructure': (1, 5),
 'dewi_2026_digital_literacy': (1, 5),
 'dewi_2026_digital_transformation': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    return pd.read_excel(io.BytesIO(content), header=1)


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
