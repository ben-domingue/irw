#!/usr/bin/env python3
# Source: https://zenodo.org/records/17764567
# DOI: 10.5281/zenodo.17764567 (data)
#   Sarker, Z. W. (2025). The Effect of Grit on Customer Engagement with Wellness Services [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: one Qualtrics export (choice text), the second part of a two-part Ohio University survey of US hotel guests;
#   346 responses (337 finished; unfinished responses kept for the items they answered). Nine batteries, 1-5, one table
#   each: perseverance (Q17, the eight Grit-S statements, 1 = not like me at all ... 5 = very much like me); resilience
#   (Q20, 10 statements, same anchors); protection motivation (Q27, 4); importance, when choosing a hotel, of in-room
#   wellness features (Q21, 7), wellness facilities (Q22, 7) and health-safety measures (Q23, 4) (1 = extremely
#   unimportant ... 5 = extremely important); intention to stay at a wellness hotel (Q18, 4), willingness to pay more
#   (Q24, 3), word of mouth (Q25, 3) (1 = very unlikely ... 5 = very likely). Grit-S's negatively worded items are kept
#   as answered.
# Covariates: gender, age band, ethnicity, marital status, household income band, education.
# Screens: 1 straightliner; 5 repeated answer rows, all among six unfinished responses with no item answered (they
#   drop out of the tables).
# PII: none (the recipient-name and external-reference columns are empty; weight, height and the wearable free text are
#   dropped).
# Item text: not shipped -- the statements are in the export's second header row; cheap later.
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
URL = ("https://zenodo.org/api/records/17764567/files/The+Effect+of+Grit+on+Customer+Engagement+of+Wellness+Services+"
       "in+the+Hospitality+Industry_November+29,+2025_11.59.csv/content")
N_ROWS = 346
EXPECTED_DUP_ROWS = 5
EXPECTED_STRAIGHTLINERS = 1
ID_COL = None
P = "sarker_2025_"
LIKE = {"Not like me at all": 1, "Not much like me": 2, "Somewhat like me": 3, "Mostly like me": 4,
        "Very much like me": 5}
IMP = {"Extremely unimportant": 1, "Unimportant": 2, "Neither important nor unimportant": 3, "Important": 4,
       "Extremely important": 5}
LIK = {"Very unlikely": 1, "Unlikely": 2, "Neither likely nor unlikely": 3, "Likely": 4, "Very likely": 5}
SPEC = [("Q17", 8, "grit", LIKE), ("Q20", 10, "resilience", LIKE), ("Q27", 4, "protection_motivation", LIKE),
        ("Q21", 7, "imp_room_wellness", IMP), ("Q22", 7, "imp_wellness_facilities", IMP),
        ("Q23", 4, "imp_health_safety", IMP), ("Q18", 4, "wellness_stay_intention", LIK),
        ("Q24", 3, "willingness_to_pay", LIK), ("Q25", 3, "word_of_mouth", LIK)]
BLOCKS = {P + name: [f"{q}_{i}" for i in range(1, n + 1)] for q, n, name, _ in SPEC}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {"Q1": ("cov_gender", {"Male": "male", "Female": "female", "Other": "other",
                              "Prefer not to answer": "prefer_not_to_answer"}),
        "Q2": ("cov_age_band", {"18-30": "18-30", "31-40": "31-40", "41-50": "41-50", "51-60": "51-60",
                                "61 and above": "61+"}),
        "Q4": ("cov_ethnicity", {"Caucasian": "white", "Asian": "asian", "African American": "black",
                                 "Latino or Hispanic": "hispanic", "Two or More": "two_or_more",
                                 "Other/Unknown": "other_unknown", "Native American": "native_american"}),
        "Q6": ("cov_marital", {"Unmarried": "unmarried", "Married": "married", "Other": "other"}),
        "Q8": ("cov_income_band", {"Less than 30,000": "under_30k", "30,000-49,999": "30k-50k",
                                   "50,000-69,999": "50k-70k", "70,000-99,999": "70k-100k",
                                   "More than 100,000": "over_100k"}),
        "Q9": ("cov_education", {"Some High School": "some_high_school", "High School": "high_school",
                                 "Associate Degree": "associate", "Bachelor's Degree": "bachelor",
                                 "Master's Degree": "master", "Ph.D. or higher": "phd",
                                 "Prefer not to answer": "prefer_not_to_answer"})}
DERIVED = {}
NOT_CARRIED = {}


def load():
    d = pd.read_csv(io.BytesIO(get(URL)), dtype=str)
    d = d.iloc[2:].reset_index(drop=True)
    assert d["RecipientLastName"].isna().all() and d["RecipientFirstName"].isna().all()
    assert d["ExternalReference"].isna().all()
    for q, n, _, mp in SPEC:
        for i in range(1, n + 1):
            c = f"{q}_{i}"
            s = d[c].dropna()
            assert s.isin(list(mp)).all(), (c, sorted(set(s) - set(mp)))
            d[c] = d[c].map(mp)
    keep = set(COVS) | {c for v in BLOCKS.values() for c in v}
    for c in d.columns:
        if c not in keep:
            NOT_CARRIED[c] = {"Q3": "weight (free text)", "Q33": "height (free text)",
                              "Q11_1_TEXT": "wearable device, free text",
                              "RecipientLastName": "empty", "RecipientFirstName": "empty",
                              "ExternalReference": "empty"}.get(c, "Qualtrics metadata, consent, or a single-item "
                                                                   "activity / hotel-stay question")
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
