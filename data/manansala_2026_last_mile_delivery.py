#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/32587425
# DOI: 10.6084/m9.figshare.32587425 (data)
#   Manansala L (2026). DATASET_Value co-creation and customer satisfaction in last-mile delivery services: The roles
#   of digital accessibility and delivery service quality [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: "Value Co-Creation.dataset.xlsx", Sheet1: a row of construct headers, a row of full item wordings each
#   beginning with its code (e.g. "CPB1: I have asked others for information ..."), then 654 Chinese delivery-service
#   customers. The code is read from the start of each wording cell; all items 1-5.
# Tables, item = that code, constructs as the header row names them: _customer_participation (CPB1-16),
#   _customer_citizenship (CCB1-13), _personal_contact_qual (PCQ1-5), _customized_quality (CQ1-5),
#   _operational_quality (OQ1-5), _satisfaction (CS1-6), _digital_accessibility (DA1-4).
# Covariates: cov_age (years, as entered), cov_gender (the free-text answers "Female"/"Male", with "Man" and the
#   male sign read as male; every other entry -- "Difficult", "Do not ask", "South", a surname, etc. -- set missing).
#   Education and monthly income were typed free text (e.g. "6000", "11000 yuan") and are not carried.
# Screens: no timestamp; 10 rows repeat another in every column but NO.: every one a straightliner (all 3s, 4s or
#   5s), scattered through the file, read as respondents. Pinned below.
# PII: one gender cell holds what reads as a surname ("Zhou") -- incidental, nulled with the other non-answers.
# Item text: the second header row carries every item's English wording; not shipped this batch.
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
URL = 'https://ndownloader.figshare.com/files/65306385'
N_ROWS = 654
EXPECTED_DUP_ROWS = 10
ID_COL = 'NO.'
WAVE_COL = None
COVS = {'AGE': 'cov_age', 'GENDER': 'cov_gender'}
COV_MAPS = {'cov_gender': {'Female': 'female', 'Male': 'male', 'Man': 'male', '♂': 'male'}}
BLOCKS = {'manansala_2026_customer_participation': ['CPB1',
                                           'CPB2',
                                           'CPB3',
                                           'CPB4',
                                           'CPB5',
                                           'CPB6',
                                           'CPB7',
                                           'CPB8',
                                           'CPB9',
                                           'CPB10',
                                           'CPB11',
                                           'CPB12',
                                           'CPB13',
                                           'CPB14',
                                           'CPB15',
                                           'CPB16'],
 'manansala_2026_customer_citizenship': ['CCB1',
                                         'CCB2',
                                         'CCB3',
                                         'CCB4',
                                         'CCB5',
                                         'CCB6',
                                         'CCB7',
                                         'CCB8',
                                         'CCB9',
                                         'CCB10',
                                         'CCB11',
                                         'CCB12',
                                         'CCB13'],
 'manansala_2026_personal_contact_qual': ['PCQ1', 'PCQ2', 'PCQ3', 'PCQ4', 'PCQ5'],
 'manansala_2026_customized_quality': ['CQ1', 'CQ2', 'CQ3', 'CQ4', 'CQ5'],
 'manansala_2026_operational_quality': ['OQ1', 'OQ2', 'OQ3', 'OQ4', 'OQ5'],
 'manansala_2026_satisfaction': ['CS1', 'CS2', 'CS3', 'CS4', 'CS5', 'CS6'],
 'manansala_2026_digital_accessibility': ['DA1', 'DA2', 'DA3', 'DA4']}
# (lo, hi) response range per table
RANGES = {'manansala_2026_customer_participation': (1, 5),
 'manansala_2026_customer_citizenship': (1, 5),
 'manansala_2026_personal_contact_qual': (1, 5),
 'manansala_2026_customized_quality': (1, 5),
 'manansala_2026_operational_quality': (1, 5),
 'manansala_2026_satisfaction': (1, 5),
 'manansala_2026_digital_accessibility': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'EDU': 'free-text education', 'INCOME': 'free-text income'}

def load(content):
    raw = pd.read_excel(io.BytesIO(content), header=None)
    cols = ["NO.", "AGE", "GENDER", "EDU", "INCOME"]
    for j in range(5, raw.shape[1]):
        m = re.search(r"([A-Z]{2,4})(\d+)\s*[：:]", str(raw.iat[1, j]))
        assert m, (j, raw.iat[1, j])
        cols.append(m.group(1) + m.group(2))
    d = raw.iloc[2:].reset_index(drop=True)
    d.columns = cols
    return d.dropna(how="all")


def prep(d):
    d["GENDER"] = d["GENDER"].map(lambda v: v.strip() if isinstance(v, str) else v)
    d.loc[~d["GENDER"].isin(["Female", "Male", "Man", "♂"]), "GENDER"] = None
    d["AGE"] = pd.to_numeric(d["AGE"], errors="coerce")
    d["NO."] = d["NO."].astype(int)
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
