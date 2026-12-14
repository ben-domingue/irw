#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/32815121
# DOI: 10.6084/m9.figshare.32815121.v1 (data)
#   Akbar FF, Rokhim R, Pusparini ES (2026). Entrepreneurial and Ambidextrous Strategies to Enhance the Supply Chain
#   Resilience of Indonesian Livestock Farm Businesses [Data set]. figshare. (No article located, 2026-12-14.)
# License: CC BY 4.0 (DataCite record; the figshare API's license field is empty)
# Data: "Data Set - CFA.xlsx": 246 Indonesian livestock farm businesses, 47 items, 1-7 observed (anchors not given).
#   The record names four themes -- farm resource availability, entrepreneurial orientation, organizational
#   ambidexterity, supply chain resilience -- but does not expand the item prefixes. INV/PRO/RST are read as
#   innovativeness, proactiveness and risk-taking and ship as one entrepreneurial-orientation table; every other prefix
#   ships as its own table under its code (FNC, GVT, CMI, EXT, EPR, ABC, ACA, RSC). `item` is the source column name.
# Covariates: commodity, founding period, respondent gender, firm size (labels from the workbook's Info sheet).
# Screens: 2 straightliners (kept, pinned); no repeated answer rows.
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
URL = "https://ndownloader.figshare.com/files/66071705"
N_ROWS = 246
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 2
ID_COL = "Respondent Code"
PARTS = [("akbar_2026_entrep_orientation", [("INV", 3), ("PRO", 3), ("RST", 3)]), ("akbar_2026_fnc", [("FNC", 3)]),
         ("akbar_2026_gvt", [("GVT", 3)]), ("akbar_2026_cmi", [("CMI", 5)]), ("akbar_2026_ext", [("EXT", 6)]),
         ("akbar_2026_epr", [("EPR", 6)]), ("akbar_2026_abc", [("ABC", 6)]), ("akbar_2026_aca", [("ACA", 6)]),
         ("akbar_2026_rsc", [("RSC", 3)])]
BLOCKS = {name: [f"{p}{i:02d}" for p, n in pre for i in range(1, n + 1)] for name, pre in PARTS}
RANGES = {k: (1, 7) for k in BLOCKS}
COVS = {"Commodity": "cov_commodity", "Firm Age": "cov_firm_established", "Gender": "cov_gender",
        "Firm Size": "cov_firm_size"}
COV_FUNCS = {"cov_commodity": {1: "broiler_poultry", 2: "layer_poultry", 3: "other_poultry", 4: "large_ruminant",
                               5: "small_ruminant", 6: "swine", 7: "multi_commodity"}.get,
             "cov_firm_established": {1: "2020-2025", 2: "2010-2019", 3: "2000-2009", 4: "1990-1999",
                                      5: "1980-1989", 6: "1970-1979", 7: "before 1970"}.get,
             "cov_gender": {1: "male", 2: "female"}.get, "cov_firm_size": {1: "small", 2: "medium", 3: "large"}.get}
NOT_CARRIED = {}


def load():
    return pd.read_excel(io.BytesIO(get(URL)), sheet_name="246 sample data set")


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
