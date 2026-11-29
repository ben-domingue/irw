#!/usr/bin/env python3
# Source: https://zenodo.org/records/24363899
# DOI: 10.5281/zenodo.24363899 (data)
#   Zhang S, Wu Y, Hu Y, Lu J (2026). Information literacy, self-directed learning ability, and nursing competence among
#   nurses: An anonymised dataset [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: Data.xlsx: a row of construct-dimension headers, a row of item codes (IL-1 .. NC-58; one typed "IL=10"), then
#   704 nurses from nine hospitals (pseudonymised). "Data Dictionary.xlsx" gives each item's domain and dimension, the
#   scale ranges and the demographic codes; the totals (IL-Total, SDL-Total, NC-Total) are not carried.
# Tables, item = the code with the hyphen removed (IL1 .. NC58), one per instrument, with the dictionary's dimensions:
#   _information_literacy (IL1-20, 1-5: awareness 1-4, ability 5-10, knowledge 11-16, ethics 17-20),
#   _self_directed_learning (SDL1-34, 1-5: self-motivational beliefs 1-14, task analysis 15-20, self-monitoring 21-30,
#   self-evaluation 31-34), _nursing_competence (NC1-58, 0-4: seven dimensions, 6-10 items each).
# Covariates (dictionary codes, which it says need confirmation against the questionnaire): cov_gender, cov_age,
#   cov_education, cov_position, cov_department. Professional titles, career plan and hospital pseudonym not carried.
# Screens: no timestamp; no whole-row duplicates.
# PII: none.
# Item text: not shipped -- the dictionary labels items "Information literacy item 1" etc.; wording not deposited.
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
URL = 'https://zenodo.org/api/records/24363899/files/Data.xlsx/content'
N_ROWS = 704
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'Age': 'cov_age',
 'Department': 'cov_department',
 'Education': 'cov_education',
 'Gender': 'cov_gender',
 'Job position': 'cov_position'}
COV_MAPS = {'cov_department': {1: 'general_ward', 2: 'icu', 3: 'operating_room', 4: 'other'},
 'cov_education': {1: 'junior_college', 2: 'bachelor', 3: 'master_or_above'},
 'cov_gender': {1: 'female', 2: 'male'},
 'cov_position': {1: 'head_nurse', 2: 'charge_nurse', 3: 'staff_nurse'}}
BLOCKS = {'zhang_2026_information_literacy': ['IL1',
                                     'IL2',
                                     'IL3',
                                     'IL4',
                                     'IL5',
                                     'IL6',
                                     'IL7',
                                     'IL8',
                                     'IL9',
                                     'IL10',
                                     'IL11',
                                     'IL12',
                                     'IL13',
                                     'IL14',
                                     'IL15',
                                     'IL16',
                                     'IL17',
                                     'IL18',
                                     'IL19',
                                     'IL20'],
 'zhang_2026_self_directed_learning': ['SDL1',
                                       'SDL2',
                                       'SDL3',
                                       'SDL4',
                                       'SDL5',
                                       'SDL6',
                                       'SDL7',
                                       'SDL8',
                                       'SDL9',
                                       'SDL10',
                                       'SDL11',
                                       'SDL12',
                                       'SDL13',
                                       'SDL14',
                                       'SDL15',
                                       'SDL16',
                                       'SDL17',
                                       'SDL18',
                                       'SDL19',
                                       'SDL20',
                                       'SDL21',
                                       'SDL22',
                                       'SDL23',
                                       'SDL24',
                                       'SDL25',
                                       'SDL26',
                                       'SDL27',
                                       'SDL28',
                                       'SDL29',
                                       'SDL30',
                                       'SDL31',
                                       'SDL32',
                                       'SDL33',
                                       'SDL34'],
 'zhang_2026_nursing_competence': ['NC1',
                                   'NC2',
                                   'NC3',
                                   'NC4',
                                   'NC5',
                                   'NC6',
                                   'NC7',
                                   'NC8',
                                   'NC9',
                                   'NC10',
                                   'NC11',
                                   'NC12',
                                   'NC13',
                                   'NC14',
                                   'NC15',
                                   'NC16',
                                   'NC17',
                                   'NC18',
                                   'NC19',
                                   'NC20',
                                   'NC21',
                                   'NC22',
                                   'NC23',
                                   'NC24',
                                   'NC25',
                                   'NC26',
                                   'NC27',
                                   'NC28',
                                   'NC29',
                                   'NC30',
                                   'NC31',
                                   'NC32',
                                   'NC33',
                                   'NC34',
                                   'NC35',
                                   'NC36',
                                   'NC37',
                                   'NC38',
                                   'NC39',
                                   'NC40',
                                   'NC41',
                                   'NC42',
                                   'NC43',
                                   'NC44',
                                   'NC45',
                                   'NC46',
                                   'NC47',
                                   'NC48',
                                   'NC49',
                                   'NC50',
                                   'NC51',
                                   'NC52',
                                   'NC53',
                                   'NC54',
                                   'NC55',
                                   'NC56',
                                   'NC57',
                                   'NC58']}
# (lo, hi) response range per table
RANGES = {'zhang_2026_information_literacy': (1, 5),
 'zhang_2026_self_directed_learning': (1, 5),
 'zhang_2026_nursing_competence': (0, 4)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Current professional title': 'not carried',
 'Hospital': 'hospital pseudonym',
 'IL-Total': 'total',
 'Intended professional title': 'not carried',
 'NC-Total': 'total',
 'SDL-Total': 'total',
 'career development plan': 'not carried'}

def load(content):
    raw = pd.read_excel(io.BytesIO(content), header=None)
    cols = []
    for j in range(raw.shape[1]):
        code = raw.iat[1, j]
        if isinstance(code, str) and re.match(r"^(IL|SDL|NC)\W*\d+$", code.strip()):
            m = re.match(r"^(IL|SDL|NC)\W*(\d+)$", code.strip())
            cols.append(f"{m.group(1)}{int(m.group(2))}")
        else:
            cols.append(str(raw.iat[0, j]).strip())
    d = raw.iloc[2:].reset_index(drop=True)
    d.columns = cols
    d = d.dropna(how="all")
    return d


def prep(d):
    d["Age"] = pd.to_numeric(d["Age"].astype(str).str.strip(), errors="raise")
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
