#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/7rwgt336tv
# DOI: 10.17632/7rwgt336tv.1 (data)
#   Mercader V, Galván-Vela E, salazar M, Ravina-Ripoll R (2025). Business ethics, corporate social responsibility and fostering  innovation as predictors of employee happiness [Data set]. Mendeley Data. https://doi.org/10.17632/7rwgt336tv.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: Database Ethics.xlsx (sheet Hoja1), 323 respondents, 1-7. Block names from the record abstract (personal and
#   social ethics, innovative behaviour, business training, CSR, workplace and personal happiness) matched to the Spanish
#   codes (Etica, CoInn comportamiento innovador, CapEm capacitacion empresarial, ResSos responsabilidad social, HaW, PH).
# Covariates: gender, age, academic degree, years of professional experience, company sector, size and type (deposited codes).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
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
URL = 'https://data.mendeley.com/public-api/zip/7rwgt336tv/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Business ethics, corporate social responsibility a/Database Ethics.xlsx'
N_ROWS = 323
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'Genero': 'cov_gender',
 'Edad': 'cov_age',
 'Grado académico': 'cov_academic_degree',
 'Años de experiencia trabajando como profesional con título universitario': 'cov_professional_experience',
 'Sector de la empresa que trabaja': 'cov_company_sector',
 'Tamaño de la empresa que trabaja': 'cov_company_size',
 'Estilo o tipo de la empresa que trabaja': 'cov_company_type'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'mercader_2025_ethics': ['Etica1',
                          'Etica2',
                          'Etica3',
                          'Etica4',
                          'Etica5',
                          'Etica6',
                          'Etica7',
                          'Etica8',
                          'Etica9',
                          'Etica10',
                          'Etica11',
                          'Etica12',
                          'Etica13',
                          'Etica14',
                          'Etica15',
                          'Etica16',
                          'Etica17',
                          'Etica18',
                          'Etica19',
                          'Etica20'],
 'mercader_2025_innovative_behaviour': ['CoInn1',
                                        'CoInn2',
                                        'CoInn3',
                                        'CoInn4',
                                        'CoInn5',
                                        'CoInn6',
                                        'CoInn7',
                                        'CoInn8',
                                        'CoInn9',
                                        'CoInn10',
                                        'CoInn11',
                                        'CoInn12'],
 'mercader_2025_business_training': ['CapEm1',
                                     'CapEm2',
                                     'CapEm3',
                                     'CapEm4',
                                     'CapEm5',
                                     'CapEm6',
                                     'CapEm7',
                                     'CapEm8',
                                     'CapEm9',
                                     'CapEm10',
                                     'CapEm11',
                                     'CapEm12'],
 'mercader_2025_csr': ['ResSos1',
                       'ResSos2',
                       'ResSos3',
                       'ResSos4',
                       'ResSos5',
                       'ResSos6',
                       'ResSos7',
                       'ResSos8',
                       'ResSos9',
                       'ResSos10',
                       'ResSos11',
                       'ResSos12',
                       'ResSos13',
                       'ResSos14',
                       'ResSos15'],
 'mercader_2025_happiness_at_work': ['HaW1', 'HaW2', 'HaW3', 'HaW4', 'HaW5', 'HaW6', 'HaW7', 'HaW8', 'HaW9', 'HaW10'],
 'mercader_2025_personal_happiness': ['PH1',
                                      'PH2',
                                      'PH3',
                                      'PH4',
                                      'PH5',
                                      'PH6',
                                      'PH7',
                                      'PH8',
                                      'PH9',
                                      'PH10',
                                      'PH11',
                                      'PH12',
                                      'PH13',
                                      'PH14',
                                      'PH15']}
# (lo, hi) response range per table
RANGES = {'mercader_2025_ethics': (1, 7),
 'mercader_2025_innovative_behaviour': (1, 7),
 'mercader_2025_business_training': (1, 7),
 'mercader_2025_csr': (1, 7),
 'mercader_2025_happiness_at_work': (1, 7),
 'mercader_2025_personal_happiness': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name=0, header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    d = d.rename(columns=lambda c: str(c).strip())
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
