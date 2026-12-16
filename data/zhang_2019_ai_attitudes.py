#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/SGFRYA
# DOI: 10.7910/DVN/SGFRYA (data)
#   Zhang, B., & Dafoe, A. (2019). Replication Data for: Artificial Intelligence: American Attitudes and Trends
#   [Data set]. Harvard Dataverse. Report: Center for the Governance of AI, University of Oxford, January 2019.
# License: CC0 1.0 (Dataverse record)
# Data: YALE0065_OUTPUT.tab (an SPSS file), 2,000 US adults, YouGov, June 2018; codebook YALE0065_CODEBOOK.pdf. Eight
#   batteries, one table each, every respondent rating a random subset of the items (planned missingness: 5 of 15 or
#   of 13, 3 of 5). "I don't know", skipped and not asked are set missing; the scales run as stored:
#   Q1 likelihood of 15 global risks in the next 10 years (1 = very unlikely ... 7 = very likely);
#   Q2 size of their negative impact (1 = minimal ... 5 = catastrophic);
#   Q6 confidence in 15 actors to develop AI in the public's interest and Q7 in 13 actors to manage it
#   (1 = a great deal ... 4 = no confidence);
#   Q8 / Q9 likelihood that 13 AI governance challenges will affect many people in the US / around the world
#   (1-7 as Q1); Q10 importance of managing each challenge (1 = very ... 4 = not at all important);
#   Q14 likelihood that the US and China can cooperate on 5 AI issues (1-7).
# Covariates: birth year, gender, race, education, party ID (3), ideology (5); codes labelled.
# Screens: 22 straightliners; 50 repeated answer rows: 49 are respondents with no substantive answer on any shipped
#   battery (all "don't know" or skipped; they drop out of the tables), one is uniform.
# PII: none (inputstate dropped as a geo code; caseid replaced by the row number).
# Item text: not shipped -- the stems are the SPSS variable labels and the codebook; cheap later.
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
URL = "https://dataverse.harvard.edu/api/access/datafile/3474961?format=original"
N_ROWS = 2000
EXPECTED_DUP_ROWS = 50
EXPECTED_STRAIGHTLINERS = 22
ID_COL = None
P = "zhang_2019_ai_"
SPEC = [("Q1", 15, "risk_likelihood", 7), ("Q2", 15, "risk_impact", 5), ("Q6", 15, "conf_develop", 4),
        ("Q7", 13, "conf_manage", 4), ("Q8", 13, "challenge_us", 7), ("Q9", 13, "challenge_world", 7),
        ("Q10", 13, "challenge_importance", 4), ("Q14", 5, "us_china_coop", 7)]
BLOCKS = {P + name: [f"{q}_{i}" for i in range(1, n + 1)] for q, n, name, _ in SPEC}
PERMITTED = {P + name: list(range(1, top + 1)) for _, _, name, top in SPEC}
RECODE = {}
COVS = {"birthyr": ("cov_birth_year", None), "gender": ("cov_gender", {1: "male", 2: "female"}),
        "race": ("cov_race", {1: "white", 2: "black", 3: "hispanic", 4: "asian", 5: "native_american", 6: "mixed",
                              7: "other", 8: "middle_eastern"}),
        "educ": ("cov_education", {1: "no_hs", 2: "hs_graduate", 3: "some_college", 4: "2_year", 5: "4_year",
                                   6: "post_grad"}),
        "pid3": ("cov_party_id", {1: "democrat", 2: "republican", 3: "independent", 4: "other", 5: "not_sure"}),
        "ideo5": ("cov_ideology", {1: "very_liberal", 2: "liberal", 3: "moderate", 4: "conservative",
                                   5: "very_conservative", 6: "not_sure"})}
DERIVED = {}
NOT_CARRIED = {}


def read_sav(url, meta=False):
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(get(url))
        f.flush()
        d, m = pyreadstat.read_sav(f.name)
    return (d, m) if meta else d


def load():
    d = read_sav(URL)
    for q, n, _, top in SPEC:
        for i in range(1, n + 1):
            c = f"{q}_{i}"
            d[c] = d[c].where(d[c] <= top)
    for c in COVS:
        if c != "birthyr":
            d[c] = d[c].where(d[c] < 8)
    keep = set(COVS) | {c for v in BLOCKS.values() for c in v}
    for c in d.columns:
        if c not in keep:
            NOT_CARRIED[c] = {"caseid": "YouGov case id", "weight": "survey weight",
                              "inputstate": "state (geo code)"}.get(c, "other survey item, treatment flag or timing")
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
