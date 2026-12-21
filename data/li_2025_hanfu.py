#!/usr/bin/env python3
# Source: https://plos.figshare.com/articles/dataset/Survey_questionnaire_raw_data_/30659349
# DOI: 10.1371/journal.pone.0337228 (article; data is supplement S3, 10.1371/journal.pone.0337228.s003)
#   Li, H., Ding, Y., Wu, Y., & Ye, J. (2025). PLOS ONE, 20, e0337228 (consumer purchase intention for modern Hanfu).
# License: CC BY 4.0 (PLOS supplement)
# Data: pone.0337228.s003.xlsx, 344 Chinese consumers x 22 items on 1-7; the headers are the English statements. Seven
#   blocks by content, one table each (item codes assigned here, in column order): Hanfu cultural identification
#   (culture1-3), product quality (quality1-3), customer service (service1-3), co-creation in design (cocreate1-3),
#   online page design (page1-4), social media (social1-3), purchase intention (intent1-3).
# Covariates: age, gender, education.
# Screens: 0 straightliners; 0 repeated answer rows.
# PII: none.
# Item text: not shipped -- the English statements are the column headers; cheap later.
import io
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
URL = "https://ndownloader.figshare.com/files/59700990"
N_ROWS = 344
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "li_2025_hanfu_"
PARTS = [("culture", 3), ("quality", 3), ("service", 3), ("cocreate", 3), ("page", 4), ("social", 3), ("intent", 3)]
NAMES = {"culture": "culture", "quality": "product_quality", "service": "customer_service", "cocreate": "cocreation",
         "page": "page_design", "social": "social_media", "intent": "purchase_intention"}
BLOCKS = {P + NAMES[p]: [f"{p}{i}" for i in range(1, n + 1)] for p, n in PARTS}
PERMITTED = {k: [1, 2, 3, 4, 5, 6, 7] for k in BLOCKS}
RECODE = {}
COVS = {"age": ("cov_age", None), "gender": ("cov_gender", None),
        "undergraduate": ("cov_education", {"high school": "high_school", "Junior college": "junior_college",
                                            "undergraduate": "undergraduate", "master degree": "master",
                                            "doctor degree": "doctorate"})}
DERIVED = {}
NOT_CARRIED = {}
FIRST = {"culture1": "I have a great fondness", "quality1": "The size of the product", "service1": "Customer service",
         "cocreate1": "I prefer brands", "page1": "The online page design", "social1": "I have met many people",
         "intent1": "I plan to spend more"}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)))
    codes = [c for v in BLOCKS.values() for c in v]
    src = list(d.columns[3:])
    assert len(src) == len(codes), len(src)
    ren = dict(zip(src, codes))
    for code, start in FIRST.items():
        assert [s for s, c in ren.items() if c == code][0].startswith(start), code
    return d.rename(columns=ren)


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
