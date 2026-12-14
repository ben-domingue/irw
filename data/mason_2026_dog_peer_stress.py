#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/SB4EPO
# DOI: 10.1002/jad.70247 (paper), 10.7910/DVN/SB4EPO (data)
#   Mason, N., King, E. K., Mingo, E. C., Bebezova, R., Callina, K., & Mueller, M. K. (2026). Adolescent-Dog
#   Relationship Quality and Coping With Peer Stress. Journal of Adolescence, 98(7), 2650-2664.
# License: CC0 1.0 (Dataverse record; the CC BY-NC-ND on the article does not cover the data)
# Data: PDRI_AdaptiveCoping_4June2025.tab (original csv), 514 US adolescents aged 13-17 at recruitment with high social
#   anxiety and a parent of each, year 1. Teens (t*) report on themselves; parents (p*) answer parallel items about the
#   teen, so each instrument ships once per reporter. id = teen / family and is shared across the six tables.
#   tpdri/ppdri 1-33: dog relationship items, 1-5 frequency (30 scored items plus 3 further items, all same format).
#   trsq/prsq 1-9: peer-stress items of the Responses to Stress Questionnaire, 1-4 (not at all .. very).
#   trsqc/prsqc 1-57: RSQ coping and involuntary-response items, 1-4 (not at all .. a lot).
# Scoring: raw; friction items are not reversed. Blank cells are " ". Scale and factor scores not carried.
# Covariates: teen age (rounded to 0.1 year), sex, gender identity, Hispanic origin (yes/no), race flags; parent sex.
# PII: free-text answers about the dog (three columns) dropped, and REDCap record_id replaced by the row index.
# Item text: not shipped -- the codebook withholds the RSQ wording as proprietary to its authors. It prints the dog
#   relationship stems, a published instrument (the six pet-dog relationship qualities of Kerns et al. 2023) with no reuse terms found (silence holds).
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

URL = "https://dataverse.harvard.edu/api/access/datafile/14484360?format=original"
BLOCKS = {"mason_2026_dog_relationship_teen": ("tpdri", 33, 5),
          "mason_2026_dog_relationship_parent": ("ppdri", 33, 5),
          "mason_2026_peer_stress_teen": ("trsq", 9, 4),
          "mason_2026_peer_stress_parent": ("prsq", 9, 4),
          "mason_2026_stress_response_teen": ("trsqc", 57, 4),
          "mason_2026_stress_response_parent": ("prsqc", 57, 4)}
SEX = {0: "male", 1: "female"}
GENDER = {0: "man", 1: "woman", 2: "non-binary", 3: "transgender man", 4: "transgender woman",
          5: "genderqueer/gender fluid", 6: "prefer not to say", 7: "self-described"}
RACE = {1: "black", 2: "white", 3: "american_indian", 4: "asian", 5: "pacific_islander", 6: "mena", 7: "other",
        8: "no_answer"}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-batch/1.0 (research)"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def ship(name, t, lo, hi):
    """t: id, item, resp, optional wave/date, cov_*; drops missing, checks range, QCs, writes"""
    t = t.dropna(subset=["resp"]).copy()
    assert (t["resp"] % 1 == 0).all() and t["resp"].between(lo, hi).all(), (name, sorted(t["resp"].unique()))
    t["resp"] = t["resp"].astype(int)
    key = [c for c in ("id", "wave", "item") if c in t]
    assert not t.duplicated(key).any(), name
    front = [c for c in ("id", "item", "resp", "wave", "date") if c in t]
    t = t[front + [c for c in t if c.startswith("cov_")]].sort_values(key)
    fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
    assert not fails, (name, fails)
    t.to_csv(OUT / f"{name}.csv", index=False)
    print(name, len(t), t["id"].nunique(), t["item"].nunique())


def main():
    d = pd.read_csv(fetch(URL), encoding="utf-8-sig", low_memory=False)
    assert len(d) == 514 and d["record_id"].is_unique

    def num(c):
        s = d[c].replace(r"^\s*$", None, regex=True)
        out = pd.to_numeric(s, errors="coerce")
        assert out.notna().sum() == s.notna().sum(), c
        return out

    o = pd.DataFrame({"id": range(1, len(d) + 1)})
    o["cov_age"] = num("teenagecalc").round(1)
    o["cov_sex"] = num("tsex").map(SEX)
    o["cov_gender_identity"] = num("tgender").map(GENDER)
    o["cov_hispanic"] = num("tethnic").map({0: 0, 1: 1, 2: 1, 3: 1, 4: 1}).astype("Int64")
    for k, v in RACE.items():
        o[f"cov_race_{v}"] = num(f"trace___{k}").astype("Int64")
    o["cov_parent_sex"] = num("psex").map(SEX)
    covs = [c for c in o if c.startswith("cov_")]
    for name, (p, n, hi) in BLOCKS.items():
        items = [f"{p}{i}_y1" for i in range(1, n + 1)]
        w = pd.concat([o] + [num(c).rename(c) for c in items], axis=1)
        ship(name, w.melt(id_vars=["id"] + covs, value_vars=items, var_name="item", value_name="resp"), 1, hi)


if __name__ == "__main__":
    main()
