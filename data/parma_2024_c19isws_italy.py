#!/usr/bin/env python3
# Source: https://zenodo.org/records/10521799
# DOI: 10.5281/zenodo.10521799 (data)
#   Parma Uo (2024). COVID-19 International Wellbeing Study: Italian data [Data set]. Zenodo. https://doi.org/10.5281/zenodo.10521799
# License: CC BY 4.0 (Zenodo record)
# Data: DatiCleanFINALE.sav, 12,534 rows (Num). Q38_a-h: CES-D 8 (1-4); Q41_a-h: academic stress statements (1-5).
#   Wording and anchors from the .sav variable and value labels.
# Covariates: survey finished (0/1), survey language, gender, age, mother/father education (codes; labels in the .sav).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- cheap later: the .sav variable labels hold the English item wording.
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
URL = 'https://zenodo.org/api/records/10521799/files/DatiCleanFINALE.sav/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 9302
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = 'Num'
COVS = {'Finished': 'cov_finished',
 'Userlanguage': 'cov_survey_language',
 'Q1': 'cov_gender',
 'Q2': 'cov_age',
 'Q6': 'cov_mother_education',
 'Q7': 'cov_father_education'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'parma_2024_c19isws_cesd8': ['Q38_a', 'Q38_b', 'Q38_c', 'Q38_d', 'Q38_e', 'Q38_f', 'Q38_g', 'Q38_h'],
 'parma_2024_c19isws_academic_stress': ['Q41_a', 'Q41_b', 'Q41_c', 'Q41_d', 'Q41_e', 'Q41_f', 'Q41_g', 'Q41_h']}
# (lo, hi) response range per table
RANGES = {'parma_2024_c19isws_cesd8': (1, 4), 'parma_2024_c19isws_academic_stress': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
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


ITEMS = ['Q38_a', 'Q38_b', 'Q38_c', 'Q38_d', 'Q38_e', 'Q38_f', 'Q38_g', 'Q38_h', 'Q41_a', 'Q41_b', 'Q41_c', 'Q41_d', 'Q41_e', 'Q41_f', 'Q41_g', 'Q41_h']
KEEP = ["Num", "Finished", "Userlanguage", "Q1", "Q2", "Q6", "Q7"]


def prep(d):
    """keeps the id, six covariates and the two item blocks. Not carried: birthplace questions, field of study and
    tuition multi-selects, study/work hours, smoking and alcohol counts, Q8 borrowing question, the age band (Eta_R).
    Respondents with no answer on either block are dropped (12,534 -> 9,302)."""
    d = d[d[ITEMS].notna().any(axis=1)]
    return d[KEEP + ITEMS].reset_index(drop=True)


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
