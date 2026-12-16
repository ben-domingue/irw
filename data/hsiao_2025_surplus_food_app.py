#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/CVSV19
# DOI: 10.7910/DVN/CVSV19 (data)
#   Hsiao, C.-H., & Tang, K.-Y. (2025). Replication Data for: From food waste to consumer choice: Understanding the
#   drivers of surplus food app adoption through cost-benefit theory [Data set]. Harvard Dataverse.
# License: CC0 1.0 (Dataverse record)
# Data: "tasteme data.xls", 311 Taiwanese consumers, items on 1-7. Eight blocks (AL, CO, MS, PR, AW, IN, AI, RE; 3-4
#   items each), one table each. The deposit gives only the codes; the construct names are not stated, so the
#   tables carry the codes.
# Covariates: heard of the app, bought through the app, gender, age band, education, occupation (translated from the
#   Chinese labels).
# Screens: 7 straightliners; 5 repeated answer rows (3 straightliners repeating each other, 2 with varied answers; examined, kept and pinned).
# PII: none.
# Item text: not shipped -- the deposit holds codes only.
import io
import json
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
URL = "https://dataverse.harvard.edu/api/access/datafile/12083262"
N_ROWS = 311
EXPECTED_DUP_ROWS = 5
EXPECTED_STRAIGHTLINERS = 7
ID_COL = None
P = "hsiao_2025_sfa_"
_H = [('AL', 4), ('CO', 4), ('MS', 3), ('PR', 4), ('AW', 4), ('IN', 4), ('AI', 4), ('RE', 4)]
BLOCKS = {P + p.lower(): [f"{p}{i}" for i in range(1, n + 1)] for p, n in _H}
PERMITTED = {k: [1, 2, 3, 4, 5, 6, 7] for k in BLOCKS}
RECODE = {}
YN = {"否": "no", "是": "yes"}
OCC = {"學生": "student", "教育人員": "education", "待業": "unemployed", "服務業": "services", "醫療業": "healthcare",
       "律師": "lawyer", "社會福利": "social welfare", "資訊科技業": "IT", "退休": "retired", "商業": "commerce",
       "家管": "homemaker", "設計": "design", "建築業": "construction", "工業": "industry", "公務人員": "civil service",
       "餐飲業": "food service", "無": "none", "貨代": "freight forwarding", "軍警人員": "military/police",
       "金融服務": "financial services", "金融保險": "finance/insurance", "廣告行銷": "advertising/marketing",
       "講師": "lecturer"}
COVS = {"曾經聽聞": ("cov_heard_of_app", YN), "曾經購買": ("cov_bought_via_app", YN),
        "性別": ("cov_gender", {"女性": "female", "男性": "male"}),
        "年齡": ("cov_age_band", {"19歲(含)以下": "<=19", "20-29歲": "20-29", "30-39歲": "30-39",
                                   "40-49歲": "40-49", "50-59歲": "50-59", "60-69歲": "60-69", "70歲(含)以上": ">=70"}),
        "教育程度": ("cov_education", {"國中": "junior high", "高中（職）": "senior/vocational high",
                                      "大學（專）": "college/university", "碩士": "master", "博士": "doctorate"}),
        "職業": ("cov_occupation", OCC)}
DERIVED = {}
NOT_CARRIED = {}


def load():
    return pd.read_excel(io.BytesIO(get(URL)))


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    # whole-row duplicates over the item columns; every one was examined (see header)
    dups = int(num.duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("repeated answer rows", dups)
    straight = int((num.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL].astype(int)
    else:
        d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        if mapping is None:
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(mapping)
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
        covs.append(cov)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs) | set(DERIVED)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert len(items) >= 3, (name, "fewer than three items")
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        if name in RECODE:
            t["resp"] = t["resp"].map(RECODE[name])
            assert t["resp"].notna().all(), (name, "unmapped response")
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
