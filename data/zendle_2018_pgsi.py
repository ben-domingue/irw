#!/usr/bin/env python3
# Source: https://plos.figshare.com/articles/dataset/Video_game_loot_boxes_are_linked_to_problem_gambling_Results_of_a_large-scale_survey/7372025
# DOI: 10.1371/journal.pone.0206767
#   Zendle, D., & Cairns, P. (2018). Video game loot boxes are linked to problem gambling: Results of a large-scale
#   survey. PLOS ONE, 13(11), e0206767.
# License: CC BY 4.0 (PLOS supplementary data)
# Data: "pone.0206767.s001.sav", 7,422 adult gamers recruited online. Problem Gambling Severity Index, nine items
#   PGSI1-PGSI9 scored 0-3 (never, sometimes, most of the time, almost always; the .sav value labels read 1-4 but the
#   stored values are 0-3, the PGSI scoring the paper uses); one table.
# Covariates: age, gender (the authors' cleaned coding), nationality (cleaned), household income band, education,
#   work situation, ever bought a loot box, monthly loot-box spend band, ever bought other microtransactions,
#   monthly spend on them.
# Screens: 5,729 straightliners (5,726 answering 0 to every item, the expected answer for people with no
#   gambling problems on this screener; 2 answering 3 throughout, 1 answering 1) and 6,975 repeated answer rows
#   (5,726 of them straightliners repeating each other, the rest low-score patterns such as a single 1, which nine
#   0-3 items leave few ways to vary); examined, kept and pinned.
# PII: none. The Qualtrics ResponseId is replaced by the row number; the free-text gender and nationality answers are
#   superseded by the authors' cleaned columns.
# Item text: not shipped -- held. The English wording is in the .sav variable labels; PGSI is held in the rights
#   register (no open reuse terms).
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
URL = "https://ndownloader.figshare.com/files/13630604"
N_ROWS = 7422
EXPECTED_DUP_ROWS = 6975
EXPECTED_STRAIGHTLINERS = 5729
ID_COL = None
BLOCKS = {"zendle_2018_pgsi": [f"PGSI{i}" for i in range(1, 10)]}
PERMITTED = {k: [0, 1, 2, 3] for k in BLOCKS}
RECODE = {}
_SPEND = {1: "under $1", 2: "$1-5", 3: "$5-10", 4: "$10-15", 5: "$15-20", 6: "$20-30", 7: "$30-40",
          8: "$40-50", 9: "$50-75", 10: "$75-100", 11: "$100-200", 12: "$200-300", 13: "over $300"}
COVS = {"AGE": ("cov_age", None), "GenderCleaned": ("cov_gender", None),
        "NationalityCleaned": ("cov_nationality", None),
        "INCOME": ("cov_household_income", {1: "under $10,000", 2: "$10,000-14,999", 3: "$15,000-19,999",
                                            4: "$20,000-24,999", 5: "$25,000-29,999", 6: "$30,000-34,999",
                                            7: "$35,000-39,999", 8: "$40,000-44,999", 9: "$45,000-49,999",
                                            10: "$50,000-54,999", 11: "$55,000-59,999", 12: "$60,000-69,999",
                                            13: "$70,000-79,999", 14: "$80,000-89,999", 15: "$90,000-100,000",
                                            16: "over $100,000"}),
        "EDUCATION": ("cov_education", {1: "less than high school", 2: "high school", 3: "some college",
                                        4: "bachelor's", 5: "master's", 6: "professional degree", 7: "doctorate"}),
        "WORK": ("cov_work", {1: "employed full-time", 2: "employed part-time", 3: "unemployed",
                              4: "student, employed part-time", 5: "student, employed full-time",
                              6: "student, not employed", 7: "retired", 8: "homemaker", 9: "other"}),
        "Ever_Bought_LootBox": ("cov_ever_bought_lootbox", {1: "yes", 2: "no"}),
        "LootboxSpend": ("cov_lootbox_spend_month", _SPEND),
        "Ever_Bought_Other_Microtransaction": ("cov_ever_bought_microtransaction", {1: "yes", 2: "no"}),
        "OtherMicrotransactionSpend": ("cov_microtransaction_spend_month", _SPEND)}
DERIVED = {}
NOT_CARRIED = {"ResponseId": "Qualtrics response id (row number used)",
               "GENDER": "free-text gender (cleaned version carried)",
               "NATIONALITY": "free-text nationality (cleaned version carried)"}


def load():
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(get(URL))
        f.flush()
        d, _ = pyreadstat.read_sav(f.name)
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
