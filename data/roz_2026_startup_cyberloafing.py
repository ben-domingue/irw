#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/34229631
# DOI: 10.6084/m9.figshare.34229631 (data)
#   Roz K, Sawitri HSR, Sunaryo S, Wahyuni S (2026). [Dataset] Cyberloafing: Good or bad? Understanding psychological
#   pathways among startup employees. figshare.
# License: CC BY 4.0 (figshare record)
# Data: Dataset.xlsx, sheet "Full Data": 243 employees of Indonesian startups; the record names the constructs --
#   workload (WL), job stress (JS), emotional exhaustion (EE), cyberloafing (CBL), innovative work behaviour (IWB) --
#   all 1-5. The deposit also carries the questionnaire PDF and SmartPLS reports; the depositor's means and latent-
#   variable scores are not carried.
# Tables, item = the deposit's code, constructs as the record names them.
# Covariates (as labelled): cov_gender, cov_age (years), cov_employment_status, cov_tenure, cov_education, cov_sector.
# Screens: no timestamp; no whole-row duplicates.
# PII: none.
# Item text: in the deposit's Research Questionnaire.pdf; not shipped this batch.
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
URL = 'https://ndownloader.figshare.com/files/69785070'
N_ROWS = 243
EXPECTED_DUP_ROWS = 0
ID_COL = 'No'
WAVE_COL = None
COVS = {'Age': 'cov_age',
 'Employment status': 'cov_employment_status',
 'Gender': 'cov_gender',
 'Highest education': 'cov_education',
 'Startup sector': 'cov_sector',
 'Tenure': 'cov_tenure'}
COV_MAPS = {}
BLOCKS = {'roz_2026_workload': ['WL1', 'WL2', 'WL3', 'WL4', 'WL5'],
 'roz_2026_emotional_exhaustion': ['EE1', 'EE2', 'EE3', 'EE4', 'EE5', 'EE6', 'EE7', 'EE8', 'EE9'],
 'roz_2026_innovative_work_behavior': ['IWB1', 'IWB2', 'IWB3', 'IWB4', 'IWB5', 'IWB6', 'IWB7', 'IWB8'],
 'roz_2026_job_stress': ['JS1', 'JS2', 'JS3', 'JS4', 'JS5', 'JS6', 'JS7', 'JS8', 'JS9'],
 'roz_2026_cyberloafing': ['CBL1', 'CBL2', 'CBL3', 'CBL4', 'CBL5', 'CBL6', 'CBL7', 'CBL8']}
# (lo, hi) response range per table
RANGES = {'roz_2026_workload': (1, 5),
 'roz_2026_emotional_exhaustion': (1, 5),
 'roz_2026_innovative_work_behavior': (1, 5),
 'roz_2026_job_stress': (1, 5),
 'roz_2026_cyberloafing': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Dummy': "depositor's mean / latent-variable score",
 'LV scores - Cyberloafing': "depositor's mean / latent-variable score",
 'LV scores - Emotional Exhaustion': "depositor's mean / latent-variable score",
 'LV scores - Innovative Work Behavior': "depositor's mean / latent-variable score",
 'LV scores - Job Stress': "depositor's mean / latent-variable score",
 'LV scores - WorkLoad': "depositor's mean / latent-variable score",
 'Mean Cyberloafing': "depositor's mean / latent-variable score",
 'Mean Emotional Exhaustion': "depositor's mean / latent-variable score",
 'Mean Innovative Work Behavior': "depositor's mean / latent-variable score",
 'Mean Job Stress': "depositor's mean / latent-variable score",
 'Mean Workload': "depositor's mean / latent-variable score"}

def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Full Data")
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
