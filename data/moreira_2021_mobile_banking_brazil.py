#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/p3r7njtr5b
# DOI: 10.17632/p3r7njtr5b (data)
#   Moreira F (2021). Mobile banking utilitarian factors and relationship marketing dimensions perception [Data set].
#   Mendeley Data.
# License: CC BY 4.0 (Mendeley Data record)
# Data: "Tabular data.xlsx", sheet "Planilha de Respostas": survey-platform export, 402 completed responses from
#   mobile banking users in the Distrito Federal, Brazil (August-October 2018). Two rated blocks, each introduced by an
#   empty section-header column whose text gives the anchors (1 = discordo fortemente ... 5 = concordo fortemente):
#   question 8, 18 statements on the mobile banking service (utilitarian factors), and question 9, 15 statements on
#   the relationship with the financial institution (relationship marketing). Each statement is its own column, headed
#   by its full Portuguese wording.
# Tables: _utilitarian (question 8) and _relationship (question 9). item = u01..u18 and r01..r15, the statement's
#   position within its block in the deposit's column order; the headers are full sentences with punctuation and are
#   not usable as codes. The mapping is the header order of the file and is asserted on the first words of the first
#   and last statement of each block below.
# Covariates: cov_gender, cov_age_group, cov_marital_status, cov_education, cov_income, cov_institution_type (as
#   labelled, slugged Portuguese). City of residence is dropped under the geographic rule; the platform's response id,
#   resume code, start and end times and the constant completion status are not carried.
# Screens: timestamps span 61 days, median gap 2 min; no whole-row duplicates; 2 rows repeat another's item pattern.
# PII: none (no names or emails).
# Item text: available as the column headers (Portuguese stems); not shipped this batch.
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
URL = 'https://data.mendeley.com/public-files/datasets/p3r7njtr5b/files/786fe2a9-8e1c-43a4-9bba-1d7c8cff3861/file_downloaded'
N_ROWS = 402
EXPECTED_DUP_ROWS = 0
ID_COL = '_ID da resposta'
WAVE_COL = None
COVS = {'1. 1. Gênero': 'cov_gender',
 '2. 2. Idade': 'cov_age_group',
 '3. 3. Estado civil': 'cov_marital_status',
 '4. 4. Escolaridade': 'cov_education',
 'MOREIRA_INCOME': 'cov_income',
 'MOREIRA_INSTITUTION': 'cov_institution_type'}
COV_MAPS = {}
BLOCKS = {'moreira_2021_mobile_banking_utilitarian': ['u01',
                                             'u02',
                                             'u03',
                                             'u04',
                                             'u05',
                                             'u06',
                                             'u07',
                                             'u08',
                                             'u09',
                                             'u10',
                                             'u11',
                                             'u12',
                                             'u13',
                                             'u14',
                                             'u15',
                                             'u16',
                                             'u17',
                                             'u18'],
 'moreira_2021_mobile_banking_relationship': ['r01',
                                              'r02',
                                              'r03',
                                              'r04',
                                              'r05',
                                              'r06',
                                              'r07',
                                              'r08',
                                              'r09',
                                              'r10',
                                              'r11',
                                              'r12',
                                              'r13',
                                              'r14',
                                              'r15']}
# (lo, hi) response range per table
RANGES = {'moreira_2021_mobile_banking_utilitarian': (1, 5), 'moreira_2021_mobile_banking_relationship': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Data e hora': 'end time',
 'Estado da participação': 'completion status, constant',
 'MOREIRA_CITY': 'city of residence, geographic, dropped by rule',
 'MOREIRA_Q8': 'section header column, empty',
 'MOREIRA_Q9': 'section header column, empty',
 'Resume-Code': 'platform resume code',
 'Start': 'start time'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    cols = list(d.columns)
    q8 = next(i for i, c in enumerate(cols) if str(c).startswith("8. Segundo"))
    q9 = next(i for i, c in enumerate(cols) if str(c).startswith("9. Segundo"))
    assert q9 - q8 - 1 == 18 and len(cols) - q9 - 1 == 15, (q8, q9, len(cols))
    assert str(cols[q8 + 1]).startswith("Eu acho que usar o mobile banking me deixa") and \
        str(cols[q9 - 1]).startswith("Eu posso usar o mobile banking de qualquer lugar")
    assert str(cols[q9 + 1]).startswith("Eu acho que a minha instituição financeira provê") and \
        str(cols[-1]).startswith("Acredito que a minha instituição financeira cumpre com seus")
    ren = {cols[q8 + k]: f"u{k:02d}" for k in range(1, 19)}
    ren.update({cols[q9 + k]: f"r{k:02d}" for k in range(1, 16)})
    ren[cols[q8]] = "MOREIRA_Q8"
    ren[cols[q9]] = "MOREIRA_Q9"
    for c in cols:
        if str(c).startswith("5. 5. Renda"):
            ren[c] = "MOREIRA_INCOME"
        if str(c).startswith("6. 6. Cidade"):
            ren[c] = "MOREIRA_CITY"
        if str(c).startswith("7. 7. Tipo"):
            ren[c] = "MOREIRA_INSTITUTION"
    d = d.rename(columns=ren)
    assert d["MOREIRA_Q8"].isna().all() and d["MOREIRA_Q9"].isna().all()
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
