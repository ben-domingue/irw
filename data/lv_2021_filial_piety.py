#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/A_Cross-cultural_study_of_Filial_Piety_and_Well-being_The_mediating_role_of_Gratitude_and_Forgiveness/15043023
# DOI: 10.6084/m9.figshare.15043023.v1 (data)
#   Lv, Y. (2021). A Cross-cultural study of Filial Piety and Well-being: The mediating role of Gratitude and
#   Forgiveness [Data set]. figshare.
# License: CC BY 4.0 (DataCite record; the figshare API returns no licence)
# Data: data.xlsx, 603 students: 300 Chinese (89 men, 18-30) and 303 Muslim (204 men, 18-46), per the record's
#   description. Four scales shipped, one table each: life satisfaction (LSS, 5 items, 1-7), Gratitude Questionnaire-6
#   (GQ, 1-7), Heartland Forgiveness Scale (HFS, 18 items, 1-7), Dual Filial Piety Scale (DFPS, 16 items, 1-6).
#   GQ and HFS are stored as scored: every item correlates positively with its total and the deposit's GQ and HFS
#   columns equal the plain item sums, so the negatively worded items (GQ 3 and 6; the HFS's reversed items) arrive
#   already reversed. Left out: the Emmons Mood Indicator (EMI, 9 items) -- its NA column does not equal the sum of the
#   negative-mood items.
# Covariates: age, sex (1 = male, 2 = female; the group counts match the description), group (1 = Chinese,
#   2 = Muslim), plus religion, student origin, income, father's and mother's education as the deposit's codes.
# Screens: 0 straightliners; 1 repeated answer row over the 45 shipped items: adjacent rows 419 and 420. Kept,
#   count pinned.
# PII: none.
# Item text: not shipped -- the deposit holds codes only; the four scales are published instruments.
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
URL = "https://ndownloader.figshare.com/files/28926168"
N_ROWS = 603
EXPECTED_DUP_ROWS = 1
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "lv_2021_"
PARTS = [("LSS", "life_satisfaction", 5, 7), ("GQ", "gratitude_gq6", 6, 7), ("HFS", "forgiveness_hfs", 18, 7),
         ("DFPS", "filial_piety_dfps", 16, 6)]
BLOCKS = {P + name: [f"{p}_{i}" for i in range(1, n + 1)] for p, name, n, _ in PARTS}
PERMITTED = {P + name: list(range(1, top + 1)) for _, name, _, top in PARTS}
RECODE = {}
COVS = {"age": ("cov_age", None), "sex": ("cov_sex", {1: "male", 2: "female"}),
        "nation": ("cov_group", {1: "chinese", 2: "muslim"}), "religion": ("cov_religion_code", None),
        "origin": ("cov_origin_code", None), "income": ("cov_income_code", None),
        "father": ("cov_father_education_code", None), "mother": ("cov_mother_education_code", None)}
DERIVED = {c: "deposit composite" for c in ["PA", "NA", "LSS", "SWB", "GQ", "HFS", "RFP", "AFP"]}
NOT_CARRIED = {f"EMI_{i}": "Emmons Mood Indicator, left out (NA composite mismatch)" for i in range(1, 10)}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)))
    d.columns = [c.strip() for c in d.columns]
    d = d.rename(columns={"origin of student": "origin"})
    return d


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
