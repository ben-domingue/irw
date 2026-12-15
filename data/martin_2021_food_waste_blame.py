#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/LI00AP
# DOI: 10.7910/DVN/LI00AP (data)
#   Wilson N (2021). Replication Data for: Attribution of Blame for Food Waste [Data set]. Harvard Dataverse. Data and
#   Stata code for the paper "Attribution of Blame for Food Waste" by Eliot Martin, Eliza Hallett, Linlin Fan, Brenna
#   Ellison and Norbert Wilson (article not located, 2026-12-14).
# License: CC0 1.0 (Dataverse record)
# Data: one Stata file (downloaded as the original .dta), 1,506 US adults, a subsample of a larger food-waste choice
#   experiment. The six items ask who is to blame for the food wasted in the United States: respondents drag each
#   stakeholder (government, food service, grocery stores, food manufacturers, farmers, individuals) into "Primarily",
#   "Somewhat" or "Not to Blame". Stored 0/1/2 = primarily/somewhat/not; shipped with the authors' own recode in the
#   do-file (0=3, 1=2, 2=1), so 1 = not to blame, 3 = primarily to blame. A blank cell (69-146 per item) is a stakeholder
#   the respondent did not place and is dropped. `item` keeps the Stata variable name.
# Covariates (codes as written out in the do-file): gender (the variable is labelled Female, 1 = female), education, race, SNAP/WIC receipt, food-pantry receipt,
#   number of children under 18. Not carried: age, income, region and household size (codes not given anywhere in the
#   deposit); the shopping-practice yes/no questions, enjoyment of shopping and what is done with uneaten food (other
#   single questions); the two free-text fields.
# Screens: run over the six items only, so repeated strings are expected (3 categories, 6 items) and not pinned to
#   people (1,156). 38 straightliners: respondents who place every stakeholder in one box.
# PII: none (the free-text fields hold food-handling answers and race descriptions; not carried).
# Item text: not shipped -- the question and its three boxes are quoted in the do-file comments, stakeholders by name;
#   cheap later.
import tempfile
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
URL = "https://dataverse.harvard.edu/api/access/datafile/5425196?format=original"
N_ROWS = 1506
EXPECTED_DUP_ROWS = 1156  # 6 items x 3 categories; see Screens
EXPECTED_STRAIGHTLINERS = 38
ID_COL = "uin"
ITEMS = ["blamegovt", "blamefs", "blamegroc", "blamefm", "blamefarm", "blameind"]
BLOCKS = {"martin_2021_food_waste_blame": ITEMS}
PERMITTED = {k: [1, 2, 3] for k in BLOCKS}
RECODE = {"martin_2021_food_waste_blame": {0: 3, 1: 2, 2: 1}}
YN = {1: "yes", 0: "no"}
COVS = {"sex": ("cov_gender", {1: "female", 0: "male"}),
        "edu": ("cov_education", {1: "some_high_school", 2: "high_school_ged", 3: "associates_technical",
                                  4: "some_college", 5: "bachelors", 6: "advanced"}),
        "race": ("cov_race", {1: "white", 2: "black", 3: "hispanic_latino", 4: "american_indian_alaska_native",
                              5: "asian_pacific_islander", 6: "other", 7: "more_than_one"}),
        "snap": ("cov_snap_wic", YN), "pantry": ("cov_food_pantry", YN),
        "numkids": ("cov_children_under_18", {0: "0", 1: "1", 2: "2", 3: "3", 4: "4_plus"})}
DERIVED = {}
NOT_CARRIED = {"age": "codes not given in the deposit", "income": "codes not given in the deposit",
               "region": "codes not given in the deposit", "hhsize": "codes not given in the deposit",
               "racetxt": "free text", "uneatentxt": "free text", "uneaten": "single question",
               "enjoyshop": "single question", "list": "shopping practice, single yes/no question",
               "coupons": "shopping practice, single yes/no question", "bulk": "shopping practice, single yes/no question",
               "multistore": "shopping practice, single yes/no question",
               "online": "shopping practice, single yes/no question", "mealkit": "shopping practice, single yes/no question"}


def load():
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".dta") as f:
        f.write(get(URL))
        f.flush()
        d, _ = pyreadstat.read_dta(f.name)
    assert set(d["sex"].dropna()) <= {0, 1}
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
