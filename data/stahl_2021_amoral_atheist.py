#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0246593
# DOI: 10.1371/journal.pone.0246593
# Paper: Ståhl (2021), PLOS ONE 16(2), e0246593.
# Data: journal.pone.0246593.s003.sav, journal.pone.0246593.s004.sav, journal.pone.0246593.s005.sav, journal.pone.0246593.s006.sav
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none
# Four surveys of adults in the United States and Sweden (179, 250, 2,131 and 2,062 people). Moral
# foundations including liberty (39 items, 1-6; Study 3 used the 17 relevance items), amorality
# (5, 1-5), Balanced Inventory of Desirable Responding (39 columns, 1-7), belief in a dangerous
# world (12, 1-7), exposure to credible religious displays (7, 1-7), moralized rationality (9,
# 1-7), short Empathy Quotient (22, 1-4) and consequentialist thinking (14 choices, 1-3).
# Direction: every item is as answered. An R in an item code marks an item the author reverses
# when scoring; recomputing the author's EQ and Study 3 moralized rationality scores from the file
# confirms those columns are not reversed. MR8R and MR9R in Study 3 are the MR8 and MR9 of Study 2,
# where they were reversed before deposit: the author's Study 2 score is the plain mean of the nine
# columns, and the Study 2 means (3.6 and 3.3) mirror the Study 3 means (4.3 and 4.5) in both
# countries. They are turned back with 8 - x, so both studies run in the direction of the wording.
# The moral foundations columns have longer names in Studies 1A and 1B (Fairness1) than in Studies
# 2 and 3 (Fair1); the short names are used, and the wording was compared across files.
# Cognitive Reflection Test answers are free text and are not carried.
# Item text: not shipped -- the variable labels hold the questions, taken from published scales; rights to the wording were not checked.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "stahl_2021_amoral_atheist")
FILES = {
    "journal.pone.0246593.s003.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0246593.s003",
        "ea572d8b466ae78d46ab16b6262ab3cb2a49854049ec40d0a2c71433d1a237da"),
    "journal.pone.0246593.s004.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0246593.s004",
        "7bb6361ccd7188d951d0197d290a42c8ad928a9ef21f694782a6f952800c30ff"),
    "journal.pone.0246593.s005.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0246593.s005",
        "ff0f475bee5ade657e111fb31bb682d54fe5e433caf3857caa1674f0f178bd04"),
    "journal.pone.0246593.s006.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0246593.s006",
        "9094903f11ac53e3bf72b2aab74ec5bb4fdb7c8e994a14f2a3fa8a2d16120e3d"),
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
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    studies = {}
    for k, study in enumerate(["Study 1A", "Study 1B", "Study 2", "Study 3"], 1):
        d, _ = pyreadstat.read_sav(raw(f"journal.pone.0246593.s00{k + 2}.sav"))
        long_names = {"Fairness": "Fair", "Loyalty": "Loy", "Authority": "Auth", "Purity": "Pure", "Liberty": "Lib", "Aut": "Auth", "Pur": "Pure"}
        d = d.rename(columns=lambda c: re.sub(r"^(Fairness|Loyalty|Authority|Purity|Liberty|Aut|Pur)(?=\d$)", lambda m: long_names[m[1]], c))
        d["id"] = [f"S{k}_{i}" for i in range(1, len(d) + 1)]
        d["cov_study"] = study
        d["cov_age"] = d["Age"].where(d["Age"].between(18, 110))     # ages such as 2 and 212 are typing errors
        d["cov_gender"] = d["Gender"].map({1: "male", 2: "female", 3: "other"})
        d["cov_country"] = "US" if k < 3 else d["Country"].map({0: "Sweden", 1: "US"} if k == 3 else {1: "US", 2: "Sweden"})
        # A later row that repeats an earlier row's answers to every question, when the answers vary.
        q = d[[c for c in d.columns if re.fullmatch(r"(Harm|Fair|Loy|Auth|Pure|Lib|MR|EQ|CTS|CRED|BDW|DesRes|Amorality)\d+R?", c)]]
        d["cov_repeated_row"] = (q.duplicated() & (q.nunique(axis=1) >= 3)).astype(int)
        print(study, len(d), "rows,", int(d["cov_repeated_row"].sum()), "repeated")
        studies[k] = d
    covs = ["cov_study", "cov_country", "cov_age", "cov_gender", "cov_repeated_row"]

    def ship(table, use, pattern, n, top):
        d = pd.concat([studies[k] for k in use], ignore_index=True)
        items = {c: c for c in d.columns if re.fullmatch(pattern, c)}
        assert len(items) == n, (table, len(items))
        write("stahl_2021_" + table, d, items, list(range(1, top + 1)), covs)

    ship("moral_foundations", [1, 2, 3, 4], r"(Harm|Fair|Loy|Auth|Pure|Lib)\d", 39, 6)
    ship("amorality", [1, 2], r"Amorality\d", 5, 5)
    ship("desirable_responding", [2], r"DesRes\d+R?", 39, 7)
    ship("dangerous_world", [3], r"BDW\d+", 12, 7)
    ship("religious_exposure", [3, 4], r"CRED\d", 7, 7)
    studies[4] = studies[4].rename(columns={"MR8R": "MR8", "MR9R": "MR9"})
    studies[3][["MR8", "MR9"]] = 8 - studies[3][["MR8", "MR9"]]         # reversed before deposit, see the header
    ship("moralized_rationality", [3, 4], r"MR\d", 9, 7)
    ship("empathy_quotient", [4], r"EQ\d+R?", 22, 4)
    ship("consequentialist_thinking", [4], r"CTS\d+", 14, 3)


if __name__ == "__main__":
    main()
