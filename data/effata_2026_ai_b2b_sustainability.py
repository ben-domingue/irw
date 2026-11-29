#!/usr/bin/env python3
# Source: https://zenodo.org/records/20106155
# DOI: 10.5281/zenodo.20106155 (data)
#   Effata (2026). Can Artificial Intelligence Adoption Redefine Business Sustainability Practices in Indonesian B2B
#   Companies? [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Kuesioner AI dan pengaruhnya terhadap sustainabilitas B2B (Responses).xlsx": sheet "Form Responses 1" holds
#   109 respondents; Sheet2 holds 90 rows that are all among those 109 (checked), so only the first sheet is read.
#   Blocks IED1-5, CP1-6, AIA1-3, BS1-4 (1-5). The record cites the instrument's source, Singh & Mishra (2025), Acta
#   Psychologica, doi:10.1016/j.actpsy.2025.105762, whose abstract defines the four: "Artificial Intelligence Adoption
#   (AIA) on Internal Environmental Dynamism (IED), Competitive Pressures (CP) and Business Sustainability (BS)".
# Tables, item = the deposit's code: _internal_env_dynamism (IED), _competitive_pressures (CP), _ai_adoption (AIA),
#   _business_sustainability (BS).
# Covariates (as labelled, slugged Indonesian): cov_age_group, cov_company_size, cov_industry, cov_experience.
# Screens: no timestamp; 4 rows repeat another: rows with demographics but no item answers at all (they contribute
#   no responses); pinned below.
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
URL = 'https://zenodo.org/api/records/20106155/files/Kuesioner%20AI%20dan%20pengaruhnya%20terhadap%20sustainabilitas%20B2B%20(Responses).xlsx/content'
N_ROWS = 109
EXPECTED_DUP_ROWS = 4
ID_COL = None
WAVE_COL = None
COVS = {'Jenis/tipe industri yang dijalani': 'cov_industry',
 'Jumlah karyawan di perusahaan': 'cov_company_size',
 'Pengalaman kerja di sektor B2B atau penggunaan AI': 'cov_experience',
 'Umur': 'cov_age_group'}
COV_MAPS = {}
BLOCKS = {'effata_2026_internal_env_dynamism': ['IED1', 'IED2', 'IED3', 'IED4', 'IED5'],
 'effata_2026_competitive_pressures': ['CP1', 'CP2', 'CP3', 'CP4', 'CP5', 'CP6'],
 'effata_2026_ai_adoption': ['AIA1', 'AIA2', 'AIA3'],
 'effata_2026_business_sustainability': ['BS1', 'BS2', 'BS3', 'BS4']}
# (lo, hi) response range per table
RANGES = {'effata_2026_internal_env_dynamism': (1, 5),
 'effata_2026_competitive_pressures': (1, 5),
 'effata_2026_ai_adoption': (1, 5),
 'effata_2026_business_sustainability': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Form Responses 1")
    d.columns = [str(c).strip() for c in d.columns]
    d = d.dropna(how="all").reset_index(drop=True)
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
