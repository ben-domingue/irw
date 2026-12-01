#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/NR9A7M
# DOI: 10.7910/DVN/NR9A7M (data)
#   Temple L (2019). Health & Wellbeing Study (CFC-14 subset) [Data set]. Harvard Dataverse.
# License: CC0 1.0 (Dataverse record)
# Data: CFC dataset 21032019.sav (Dataverse original, not the .tab conversion), 121 adults in Australia, the
#   14-item Consideration of Future Consequences scale (CFC01-CFC14), 1-7. Items are shipped as deposited (no
#   reversal applied by IRW); the CFC-14's reverse-worded items keep their raw direction.
# Covariates: age, sex, relationship status, income, education, employment, born in Australia, as deposited codes
#   (SPSS value labels in the file; harvested into covariate_labels). Dropped: BornOS (free text: country of birth
#   with year of arrival).
# Screens: whole-row duplicates over items + covariates pinned below; no timestamp column.
# PII: none.
# Item text: not shipped -- the CFC-14 is a published instrument (Joireman et al. 2012); the file has codes only.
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
URL = "https://dataverse.harvard.edu/api/access/datafile/3382059?format=original"
N_ROWS = 121
EXPECTED_DUP_ROWS = 0
ID_COL = "RespondentID"
BLOCKS = {"temple_2019_cfc14": [f"CFC{i:02d}" for i in range(1, 15)]}
RANGES = {"temple_2019_cfc14": (1, 7)}
COVS = {"Age": "cov_age", "Sex": "cov_sex", "RelationshipStatus": "cov_relationship_status", "Income": "cov_income",
        "Education": "cov_education", "Employment": "cov_employment", "BornAust": "cov_born_australia"}
COV_FUNCS = {}
NOT_CARRIED = {"BornOS": "free text: country of birth and year of arrival"}


def load(content):
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content)
        f.flush()
        d, meta = pyreadstat.read_sav(f.name)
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
