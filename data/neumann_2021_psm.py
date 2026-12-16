#!/usr/bin/env python3
# Source: https://data.4tu.nl/articles/dataset/_/14039045
# DOI: 10.4121/14039045.v1 (data)
#   Neumann, O., & Schott, C. (2021). Dataset of the study "Behavioral Effects of Public Service Motivation among
#   Citizens: Testing the Case of Digital Co-Production" [Data set]. 4TU.ResearchData.
# License: CC0 (4TU.ResearchData record)
# Data: "Dataset.csv", 966 users of a Zurich citizen-reporting app surveyed; 753 answered at least one public service
#   motivation item and are kept. One table: the 12-item PSM short form (attraction to public policy making APM,
#   commitment to the public interest CPI, compassion COM, self-sacrifice SSF; three items each) on a 7-point
#   agreement scale, wording in the deposited codebook.
# Covariates: age, months since first report, number of reports. The gender column's stored codes (1/2) do not match
#   the codebook's 0/1 and are left out.
# Screens: 29 straightliners; 24 repeated answer rows (20 straightliners repeating each other, 4 with varied answers; examined, kept and pinned).
# PII: none. The internal user number is replaced by the row number.
# Item text: not shipped -- "Readme (Codebook).csv" in the deposit gives every item's wording.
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
URL = "https://data.4tu.nl/file/7f4db8f2-015a-40ac-b202-c9dbb5d24461/3eb68c9c-9647-4474-97f4-cb048539f8ac"
N_ROWS = 753
EXPECTED_DUP_ROWS = 24
EXPECTED_STRAIGHTLINERS = 29
ID_COL = None
P = "neumann_2021_"
BLOCKS = {P + "psm": ["PSM1APM", "PSM2APM", "PSM3APM", "PSM4CPI", "PSM5CPI", "PSM6CPI", "PSM7COM", "PSM8COM",
                      "PSM9COM", "PSM10SSF", "PSM11SSF", "PSM12SSF"]}
PERMITTED = {P + "psm": [1, 2, 3, 4, 5, 6, 7]}
RECODE = {}
COVS = {"D2": ("cov_age", None), "time": ("cov_months_since_first_report", None),
        "NumberOfReportsPerUser": ("cov_n_reports", None)}
DERIVED = {}
NOT_CARRIED = {"recipientLastName": "internal app user number", "finished": "survey-finished flag",
               "D1": "gender (codes do not match the codebook)", "D3": "Zurich resident flag", "D4": "education",
               "D5": "mother tongue", "D6": "employment", "D7": "work hours", "D8": "sector", "D9": "not in codebook"}


def load():
    d = pd.read_csv(io.BytesIO(get(URL)))
    return d[d[BLOCKS[P + "psm"]].notna().any(axis=1)].reset_index(drop=True)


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
