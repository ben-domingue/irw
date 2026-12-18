#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/TE0GI0
# DOI: 10.7910/DVN/TE0GI0 (data)
#   Kriner, D., & Kreps, S. (2022). Replication Data for: Will COVID-19 Vaccine Mandates Affect Attitudes toward the
#   Vaccine and Participation in Mandate-Affected Activities? Evidence from the United States [Data set]. Harvard
#   Dataverse.
# License: CC0 1.0 (Dataverse record)
# Data: kk_vax_mandate_data.tab (a Stata 14 file), 1,245 US adults from NORC's AmeriSpeak panel, August 2021, in a
#   four-arm experiment (control / FDA approval / approval + lottery / approval + mandate). Two batteries, one table
#   each, 1-7, with 77 / 98 / 99 (don't know, skipped on web, refused) set missing: COR1A-C, beliefs that the Pfizer
#   and Moderna vaccines are safe, important for children and effective (1 = strongly agree ... 7 = strongly
#   disagree, as stored); COR2A-G, whether a vaccine mandate at school, work, government offices, church,
#   restaurants, movie theatres and sporting events would make the respondent less or more likely to go there
#   (1 = much less likely ... 7 = much more likely).
# Covariates: experimental arm, gender, age, race/ethnicity, education (5 levels), household income (4 levels), census
#   region, party ID (5 levels), interview mode; labels from the Stata value labels.
# Screens: 81 straightliners; 447 repeated answer rows. Expected: ten 7-point items in two blocks, COR2 one question
#   over seven venues; the common rows are block-wise (all 4 = no difference: 66; strongly agree on COR1 with all 4
#   or all 7 on COR2: 45 and 41).
# PII: none (CaseId is NORC's case number, replaced by the row number; STATE dropped).
# Item text: not shipped -- the stems are the Stata variable labels; cheap later.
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
URL = "https://dataverse.harvard.edu/api/access/datafile/5655742?format=original"
N_ROWS = 1245
EXPECTED_DUP_ROWS = 447
EXPECTED_STRAIGHTLINERS = 81
ID_COL = None
P = "kriner_2021_"
BLOCKS = {P + "vaccine_beliefs": ["COR1A", "COR1B", "COR1C"],
          P + "mandate_venues": [f"COR2{x}" for x in "ABCDEFG"]}
PERMITTED = {k: [1, 2, 3, 4, 5, 6, 7] for k in BLOCKS}
RECODE = {}
COVS = {"arm": ("cov_condition", None), "GENDER": ("cov_gender", {1: "male", 2: "female"}), "AGE": ("cov_age", None),
        "RACETHNICITY": ("cov_race_ethnicity", {1: "white", 2: "black", 3: "other", 4: "hispanic", 5: "multiracial",
                                                6: "asian"}),
        "EDUC5": ("cov_education", {1: "less_than_hs", 2: "hs_graduate", 3: "some_college_or_vocational",
                                    4: "bachelor", 5: "postgraduate"}),
        "INCOME4": ("cov_income", {1: "under_30k", 2: "30k-60k", 3: "60k-100k", 4: "100k_plus"}),
        "REGION4": ("cov_region", {1: "northeast", 2: "midwest", 3: "south", 4: "west"}),
        "PartyID5": ("cov_party_id", {1: "democrat", 2: "lean_democrat", 3: "independent", 4: "lean_republican",
                                      5: "republican"}),
        "SURV_MODE": ("cov_mode", {1: "phone", 2: "web"})}
KEEP = set(COVS) | {c for v in BLOCKS.values() for c in v}


def load():
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".dta") as f:
        f.write(get(URL))
        f.flush()
        d, m = pyreadstat.read_dta(f.name, encoding="latin1")
    arms = d[["control", "approval", "lottery", "mandate"]]
    assert (arms.sum(axis=1) == 1).all()
    d["arm"] = arms.idxmax(axis=1)
    assert m.variable_value_labels["SURV_MODE"] == {1: "Phone interview", 2: "Web Interview"}
    for c in [c for v in BLOCKS.values() for c in v]:
        d[c] = d[c].where(d[c] <= 7)
    for c in ["PartyID5"]:
        d[c] = d[c].where(d[c] > 0)
    for c in ["control", "approval", "lottery", "mandate"]:
        DERIVED[c] = "arm dummy, folded into cov_condition"
    for c in d.columns:
        if c not in KEEP and c not in DERIVED and c != "arm":
            NOT_CARRIED[c] = ("NORC case number" if c == "CaseId" else
                              "other survey item, weight, recode or timing variable; STATE is a geo code")
    return d


DERIVED = {}
NOT_CARRIED = {}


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
