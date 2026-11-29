#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/r9sb27g8nx
# DOI: 10.17632/r9sb27g8nx (data)
#   Pilathottathil MJ (2024). Factors affecting AI Mobile Banking Continuance Intention [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley Data record)
# Data: "AIMB DATA.csv", 715 users of AI mobile-banking apps; item codes by construct, all 1-5. No codebook.
# Tables, item = the deposit's code. Constructs named where the code is a standard expectation-confirmation /
#   TAM abbreviation: _usefulness (PU1-3), _ease_of_use (PEU1-3), _attitude (ATT1-3), _confirmation (EC1-3,
#   expectation confirmation), _satisfaction (SAT1-4), _continuance (CI1-4, continuance intention, the record's outcome);
#   _digital_fin_literacy (DFL1-4, read as digital financial literacy); _pi (PI1-4) and _pa (PA1-4) are not expanded
#   anywhere in the deposit and keep the codes.
# Covariates: cov_age (years). Gender, generation, education, employment, income, place, frequency and experience are
#   unlabelled codes, not carried; "Random" (a random number column) not carried.
# Screens: no timestamp; no whole-row duplicates.
# PII: none.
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
URL = 'https://data.mendeley.com/public-files/datasets/r9sb27g8nx/files/4b72dcba-a27a-4e7d-87da-7c6c301cfe6f/file_downloaded'
N_ROWS = 715
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'Age': 'cov_age'}
COV_MAPS = {}
BLOCKS = {'pilathottathil_2024_digital_fin_literacy': ['DFL1', 'DFL2', 'DFL3', 'DFL4'],
 'pilathottathil_2024_usefulness': ['PU1', 'PU2', 'PU3'],
 'pilathottathil_2024_ease_of_use': ['PEU1', 'PEU2', 'PEU3'],
 'pilathottathil_2024_attitude': ['ATT1', 'ATT2', 'ATT3'],
 'pilathottathil_2024_confirmation': ['EC1', 'EC2', 'EC3'],
 'pilathottathil_2024_satisfaction': ['SAT1', 'SAT2', 'SAT3', 'SAT4'],
 'pilathottathil_2024_pi': ['PI1', 'PI2', 'PI3', 'PI4'],
 'pilathottathil_2024_pa': ['PA1', 'PA2', 'PA3', 'PA4'],
 'pilathottathil_2024_continuance': ['CI1', 'CI2', 'CI3', 'CI4']}
# (lo, hi) response range per table
RANGES = {'pilathottathil_2024_digital_fin_literacy': (1, 5),
 'pilathottathil_2024_usefulness': (1, 5),
 'pilathottathil_2024_ease_of_use': (1, 5),
 'pilathottathil_2024_attitude': (1, 5),
 'pilathottathil_2024_confirmation': (1, 5),
 'pilathottathil_2024_satisfaction': (1, 5),
 'pilathottathil_2024_pi': (1, 5),
 'pilathottathil_2024_pa': (1, 5),
 'pilathottathil_2024_continuance': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Education': 'unlabelled code / random number',
 'Employment': 'unlabelled code / random number',
 'Experience': 'unlabelled code / random number',
 'Frequency': 'unlabelled code / random number',
 'Gen': 'unlabelled code / random number',
 'Gender': 'unlabelled code / random number',
 'Income': 'unlabelled code / random number',
 'Place': 'unlabelled code / random number',
 'Random': 'unlabelled code / random number'}

def load(content):
    d = pd.read_csv(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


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
