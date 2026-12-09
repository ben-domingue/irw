#!/usr/bin/env python3
# Source: https://zenodo.org/records/20622049
# DOI: 10.5281/zenodo.20622049 (data)
#   Haslimin AN, Santos KA, Hidayat D (2026). Employee Productivity Across IT Sectors Through Workplace Spirituality, Organizational Culture, Technostress, and Psychological Well-being [Data set]. Zenodo. https://doi.org/10.5281/zenodo.20622049
# License: CC BY 4.0 (Zenodo record)
# Data: Coding Kuisioner.xlsx, sheet Summary, 150 respondents, 1-5. Block names from the record title (employee
#   productivity, workplace spirituality, organizational culture, technostress, psychological well-being). EP7 is
#   not in the file.
# Covariates: age band, gender, education, tenure, position, company size (Indonesian labels mapped to English).
# Screens: 1 whole-row duplicate over items + covariates (19 over the items alone); 20 of 150 respondents give one
#   value on every item (straightlining, 13%), which accounts for every duplicate; kept as deposited, count pinned,
#   stated in the dictionary notes.
# PII: Domisili (Jabodetabek / outside) dropped as a geographic column.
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
URL = 'https://zenodo.org/api/records/20622049/files/Coding%20Kuisioner.xlsx/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 150
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 1
ID_COL = None
COVS = {'Umur': 'cov_age_band',
 'Jenis Kelamin': 'cov_gender',
 'Pendidikan Tertinggi': 'cov_education',
 'Masa kerja': 'cov_tenure',
 'Posisi Jabatan': 'cov_position',
 'Jumlah karyawan pada perusahaan': 'cov_company_size'}
COV_MAPS = {'cov_age_band': {'18-29 Tahun': '18-29', '30-45 Tahun': '30-45', '>45 Tahun': '>45'},
 'cov_gender': {'Wanita': 'female', 'Pria': 'male'},
 'cov_education': {'SMA': 'senior_high_school', 'S1': 'bachelor', 'S2': 'master', 'S3': 'doctorate'},
 'cov_tenure': {'< 6 Bulan': '<6_months',
                '6 Bulan - 1 Tahun': '6_months-1_year',
                '1 Tahun - 3 Tahun': '1-3_years',
                '> 3 Tahun': '>3_years'},
 'cov_position': {'Staff': 'staff',
                  'Officer': 'officer',
                  'Supervisor': 'supervisor',
                  'Manager': 'manager',
                  'Senior Manager': 'senior_manager',
                  'Director': 'director'},
 'cov_company_size': {'1-4 Orang': '1-4', '5 - 19 Orang': '5-19', '20 - 99 Orang': '20-99', '> 100 Orang': '>100'}}
RENAME = {}
BLOCKS = {'haslimin_2026_employee_productivity': ['EP1', 'EP2', 'EP3', 'EP4', 'EP5', 'EP6', 'EP8'],
 'haslimin_2026_organizational_culture': ['OC1', 'OC2', 'OC3', 'OC4', 'OC5', 'OC6', 'OC7', 'OC8'],
 'haslimin_2026_psychological_wellbeing': ['PW1', 'PW2', 'PW3', 'PW4', 'PW5', 'PW6', 'PW7', 'PW8'],
 'haslimin_2026_technostress': ['TS1', 'TS2', 'TS3', 'TS4', 'TS5', 'TS6', 'TS7', 'TS8', 'TS9', 'TS10'],
 'haslimin_2026_workplace_spirituality': ['WS1', 'WS2', 'WS3', 'WS4', 'WS5', 'WS6', 'WS7', 'WS8', 'WS9', 'WS10']}
# (lo, hi) response range per table
RANGES = {'haslimin_2026_employee_productivity': (1, 5),
 'haslimin_2026_organizational_culture': (1, 5),
 'haslimin_2026_psychological_wellbeing': (1, 5),
 'haslimin_2026_technostress': (1, 5),
 'haslimin_2026_workplace_spirituality': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'consent': 'first column, the consent question, constant',
 'works_in_it': 'second column, IT-company screening question, constant',
 'Domisili': 'residence region (geographic, dropped under the PII rule)'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Summary', header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    d = d.rename(columns=lambda c: str(c).strip())
    d = d.rename(columns={d.columns[0]: "consent", d.columns[1]: "works_in_it"})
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
