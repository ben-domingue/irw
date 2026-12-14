#!/usr/bin/env python3
# Source: https://zenodo.org/records/24341903
# DOI: 10.5281/zenodo.24341903 (data)
#   Sabaruddinsah, Yahya A, Asiah N, Ismail T (2026). Survey Data on Big Data Analytics Capabilities, Green
#   Innovation, Institutional Support, and Sustainable Performance in Indonesian Manufacturing Micro, Small, and
#   Medium-Sized Enterprises [Data set]. Zenodo. (No article located, 2026-12-14.)
# License: CC BY 4.0 (Zenodo record)
# Data: Data_Set_Awal.xlsx, sheet "Data Res": 250 owners and senior managers of Indonesian manufacturing MSMEs,
#   cross-sectional survey, March-June 2026; 1 = strongly disagree ... 5 = strongly agree (record). Four constructs of
#   nine items, each three dimensions x three items (dimension named in the item code): BDAC, GI, FPIS, PSP. One table
#   per construct; `item` is the source column name. The second file holds PLS latent-variable scores only.
# Covariates: none shipped. Firm_Size and Firm_Age are coded 1-3 and the deposit does not label the codes.
#   Dropped: FPIS_Global, PSP_Global (single global-assessment items on another scale, 1 = very poor ... 5 = very good).
# Screens: no straightliners, no repeated answer rows, no two rows agree on more than 90% of the items.
# PII: none.
# Item text: not shipped -- the deposit has codes only and no questionnaire; no article located.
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
URL = "https://zenodo.org/api/records/24341903/files/Data_Set_Awal.xlsx/content"
N_ROWS = 250
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = "Respondent"
DIMS = [("sabaruddinsah_2026_bdac", "BDAC", ["Technology", "Management", "Human_Analytics"]),
        ("sabaruddinsah_2026_green_innovation", "GI", ["Product", "Process", "Management"]),
        ("sabaruddinsah_2026_inst_support", "FPIS", ["Regulatory", "Financial", "Technical"]),
        ("sabaruddinsah_2026_sust_performance", "PSP", ["Economic", "Environmental", "Social"])]
BLOCKS = {name: [f"{p}_{d}_{i}" for d in dims for i in (1, 2, 3)] for name, p, dims in DIMS}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {}
COV_FUNCS = {}
NOT_CARRIED = {"FPIS_Global": "single global item, other scale", "PSP_Global": "single global item, other scale",
               "Firm_Size": "codes not labelled in the deposit", "Firm_Age": "codes not labelled in the deposit"}


def load():
    return pd.read_excel(io.BytesIO(get(URL)), sheet_name="Data Res")


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicates over the substantive columns, after the drops made in load()
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    straight = int((d[items_all].apply(pd.to_numeric).nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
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
        assert len(items) >= 3, (name, "fewer than three items")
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
