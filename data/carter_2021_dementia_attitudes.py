#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0257337
# DOI: 10.1371/journal.pone.0257337
# Paper: Carter, Brown Wilson & Mitchell (2021), PLOS ONE 16(10), e0257337.
# Data: journal.pone.0257337.s001.sav
# License: CC BY 4.0 (stated on the article page; the data file is the article's own supporting information)
# Codebook: none; the .sav labels give wording and codes
# Players of a dementia awareness game. Approaches to Dementia Questionnaire, 19 items, 1 strongly disagree to 5 strongly agree,
#   item is "ADQ" plus the question number in the source column (T0_Q6_Sick is ADQ6).
#   Answers are as given (the file's _RECODED copies are not used). wave 1 is before the game (962 people), wave 2 after it (457).
# Item text: not shipped -- the labels hold the full wording of a published third-party questionnaire; rights were not checked.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "carter_2021_dementia_attitudes")
FILES = {
    "journal.pone.0257337.s001.sav": ("https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0257337.s001",
        "cb0c02caf6273cf97bc4aae8739f18ca9137c90e9593028f8dafc1994594dec0"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


def write(table, wide, items, allowed, covs, undo=(), top=None):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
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
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"] + (["wave"] if "wave" in covs else []))
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d, _ = pyreadstat.read_sav(raw("journal.pone.0257337.s001.sav"))
    assert len(d) == 997, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age_group"] = pd.to_numeric(d["CODE_Age"], errors="coerce").map(
        {1: "18-24", 2: "25-34", 3: "35-44", 4: "45-54", 5: "55-64", 6: "65 or older", 7: "under 18"})
    yes = {"0": "no", "1": "yes"}
    d["cov_gender"] = d["CODE_gender"].map({"0": "male", "1": "female"})
    d["cov_family_experience"] = d["CODE_PersonalExperienceOfDementia"].map(yes)
    d["cov_work_experience"] = d["CODE_WorkingExperience"].map(yes)
    covs = ["wave", "cov_age_group", "cov_gender", "cov_family_experience", "cov_work_experience"]
    cols = [c[3:] for c in d.columns if c.startswith("T0_Q") and not c.endswith("RECODED")]
    assert len(cols) == 19
    parts = []
    for wave, t in ((1, "T0_"), (2, "T1_")):
        p = d[["id"] + covs[1:] + [t + c for c in cols]].rename(columns={t + c: c for c in cols})
        p["wave"] = wave
        parts.append(p)
    items = {c: "ADQ" + c[1:].split("_")[0] for c in cols}
    assert sorted(int(v[3:]) for v in items.values()) == list(range(1, 20))
    write("carter_2021_dementia_attitudes", pd.concat(parts, ignore_index=True), items, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
