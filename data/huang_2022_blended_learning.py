#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/wrcyz2rdjn
# DOI: 10.17632/wrcyz2rdjn (data)
#   Huang Q (2022). First-year Students' Blended Learning [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley record)
# Data: 507 Mendeley.xlsx, sheet FacilitatingBlendedLearningMix: 507 first-year students of the 2020-21 cohort (the
#   record says 508), 41 items in eight code-named blocks (pc, sec, ac, md, cp, pb, sdb, oa), 1-5. Neither the record
#   nor the file names the blocks, so the tables keep the codes. Each block is internally coherent (mean inter-item
#   r 0.39-0.65).
# Covariates: age band, gender, birthplace, family support, part-time support, prior online / blended courses,
#   blend intensity, GPA band (each label's leading option number dropped). Dropped: nationality (free-typed;
#   birthplace carries the same information).
# Screens: whole-row duplicates over items + covariates pinned below; no timestamp column.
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
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://data.mendeley.com/public-files/datasets/wrcyz2rdjn/files/eb203aa5-f164-4265-8b84-d40073176198/file_downloaded"
N_ROWS = 507
EXPECTED_DUP_ROWS = 0
ID_COL = "No"
SIZES = {"pc": 5, "sec": 5, "ac": 4, "md": 6, "cp": 6, "pb": 6, "sdb": 5, "oa": 4}
BLOCKS = {f"huang_2022_bl_{k}": [f"{k}{i}" for i in range(1, n + 1)] for k, n in SIZES.items()}
RANGES = {k: (1, 5) for k in BLOCKS}


def lab(v):
    """'2. 18-21' -> '18_21'; drops the leading option number"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", re.sub(r"^\d+\.\s*", "", str(v).strip()).lower()).strip("_")


COVS = {"age": "cov_age_group", "gender": "cov_gender", "birth": "cov_birthplace", "familysupport": "cov_family_support",
        "ptsupport": "cov_parttime_support", "priorOL": "cov_prior_online_courses",
        "priorBL": "cov_prior_blended_courses", "Blendintensity": "cov_blend_intensity", "GPA": "cov_gpa_band"}
COV_FUNCS = {c: lab for c in COVS.values()}
NOT_CARRIED = {"nationality": "free-typed (e.g. 'Hongkonger' / 'Hong Konger'); birthplace carries the same information"}


def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    return d



def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load(get(URL))
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicate submissions, over the substantive columns (items + covariate sources)
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = list(COVS.values())
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs)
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
