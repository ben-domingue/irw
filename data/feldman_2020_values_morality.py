#!/usr/bin/env python3
# Source: https://osf.io/6qs5g
# DOI: 10.1177/1948550620933434
# Paper: Feldman (2021), Personal values and moral foundations: Examining relations and joint prediction of moral variables. Social Psychological and Personality Science, 12(5), 676-686.
# Data: mytype.sav, swv.sav, measuring_morality.sav
# License: CC BY 4.0 (the OSF node's licence, read from the OSF API)
# Codebook: none as a separate file; variable and value labels in the .sav files, materials in the supplement at https://osf.io/download/hy6fz/
# Three of the five samples in the paper. The fifth, yourmorals.org, is not in the deposit.
# feldman_2020_pvq40: Portrait Values Questionnaire, 40 items, myType Facebook application.
# Recorded 0-5; higher means more like me (the power items correlate positively with the
# depositor's power score).
# feldman_2020_ssvs: Short Schwartz's Value Survey, one item for each of ten values, Survey of
# World Views 2012, 33 countries; -1 opposed to my values, 0 not important, 7 of supreme
# importance. cov_repeated_row marks 5 rows identical to an earlier row in every column of the
# file.
# Measuring Morality, a US national survey: feldman_2020_pvq21 (1 very much like me to 6 not like
# me at all, so LOWER means more like me, the opposite of pvq40), feldman_2020_moral_sacredness
# (18 items: how much money it would take to do each act, 1 $0 to 8 never for any amount) and
# feldman_2020_moral_identity (10 items, 1 completely disagree to 7 completely agree; MI4 and MI7
# are negatively worded and are as answered).
# Not built: moral foundations scores (deposited only as scale means), the single Heinz item and
# the single dictator-game choice.
# Item text: not shipped -- the stems are in the .sav variable labels, but the rights to the Schwartz value scales, the Moral Foundations Sacredness Scale and the moral identity scale were not checked.
# PII: the deposit's myPersonality file has a full date-of-birth column. That file is not used in any form (ruled by ben-domingue, 2026-12-25); the three files read here have no names, emails, dates of birth or other identifiers.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "feldman_2020_values_morality")
FILES = {
    "mytype.sav": ("https://osf.io/download/p4zwk/",
        "2509b67ba655948c61083ff59889f5f143033653bc4fc4e978b66a8b69054628"),
    "swv.sav": ("https://osf.io/download/ruc9a/",
        "a1de9c9adbd142147afcb59355423a0e4de9b81be3d076e75bd58327356e1ff7"),
    "measuring_morality.sav": ("https://osf.io/download/u5zag/",
        "0217f5e8b3e30e0699698460acb8e0e70ac8e2cebabe56050571259682a39fe7"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(items.values()), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside", allowed)
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"]).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    # myType Facebook application: PVQ-40, 0-5
    d, _ = pyreadstat.read_sav(raw("mytype.sav"))
    assert d.shape == (38049, 59), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["age"]
    d["cov_gender"] = d["gender"].where(d["gender"].isin(["male", "female"]))
    pvq = [f"values_{i}" for i in range(2906, 2946)]
    write("feldman_2020_pvq40", d, {c: c for c in pvq}, [0, 1, 2, 3, 4, 5], ["cov_age", "cov_gender"])

    # Survey of World Views, 33 countries: Short Schwartz's Value Survey, -1 to 7
    d, m = pyreadstat.read_sav(raw("swv.sav"))
    assert d.shape == (8883, 20) and d["Nation"].nunique() == 33, d.shape
    val = [f"VAL{i}" for i in range(1, 11)]
    d = d.dropna(subset=val, how="all").copy()
    rep = d.duplicated() & (d[val].nunique(axis=1) >= 3)              # whole row repeats an earlier one
    assert rep.sum() == 5
    d["cov_repeated_row"] = rep.astype(int)
    d["id"] = d.index + 1
    d["cov_country"] = d["Nation"]
    d["cov_age"] = d["D_AGE"]
    d["cov_gender"] = d["D_SX"].map(m.variable_value_labels["D_SX"])
    write("feldman_2020_ssvs", d, {c: c for c in val}, list(range(-1, 8)),
          ["cov_country", "cov_age", "cov_gender", "cov_repeated_row"])

    # Measuring Morality, US national sample
    d, _ = pyreadstat.read_sav(raw("measuring_morality.sav"))
    assert d.shape == (1519, 146), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["PPAGE"]
    d["cov_gender"] = d["PPGENDER"].map({1: "male", 2: "female"})
    for table, p, n, top in [("feldman_2020_pvq21", "SV", 21, 6), ("feldman_2020_moral_sacredness", "MFSS", 18, 8),
                             ("feldman_2020_moral_identity", "MI", 10, 7)]:
        write(table, d, {f"{p}{i}": f"{p}{i}" for i in range(1, n + 1)}, list(range(1, top + 1)), ["cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
