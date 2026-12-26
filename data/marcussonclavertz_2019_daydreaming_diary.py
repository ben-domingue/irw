#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0225529
# DOI: 10.1371/journal.pone.0225529
# Marcusson-Clavertz, D., West, M., Kjell, O. N. E., & Somer, E. (2019). A daily diary study on maladaptive daydreaming, mind wandering, and sleep disturbances: Examining within-person and between-persons relations. PLOS ONE, 14(11), e0225529. https://doi.org/10.1371/journal.pone.0225529
# Data: pone.0225529.s001.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://ndownloader.figshare.com/files/19989788
# Daily diary, 126 adults who report maladaptive daydreaming, up to 8 days each; wave is the study day.
# Maladaptive Daydreaming Scale (daily form), 16 items, 0-10; mind wandering, 4 items, 1-6; PROMIS sleep disturbance, 8 items, 1-5.
# cov_control_error is 1 when that day's control question was answered wrongly.
# Item text: not shipped -- variable labels are the item codes and there are no value labels; S3 codebook has no wording.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "marcussonclavertz_2019_daydreaming_diary")
FILES = {
    'pone.0225529.s001.sav': ('https://ndownloader.figshare.com/files/19989782',
        '7692976a06b060e3cbb351077bbba33e69f114b1946cb8b6044a6ea94d9f759d'),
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
    d = pd.read_spss(raw("pone.0225529.s001.sav"), convert_categoricals=False)
    assert len(d) == 1008 and d["ID"].nunique() == 126
    d["id"] = d["ID"].astype(int)
    d["wave"] = d["studyday"].astype(int)
    d["cov_gender"] = d["GENDER"].map({1: "male", 2: "female", 3: "other"})
    d["cov_age_group"] = d["Agebinned"].map({1: "20 or younger", 2: "21-31", 3: "32-41", 4: "42 or older"})
    d["cov_control_error"] = d["error_control"]
    covs = ["wave", "cov_gender", "cov_age_group", "cov_control_error"]
    write("marcussonclavertz_2019_mds", d, [f"MDS{i}" for i in range(1, 17)], list(range(11)), covs)
    write("marcussonclavertz_2019_mind_wandering", d, [f"MWQ{i}" for i in range(1, 5)], [1, 2, 3, 4, 5, 6], covs)
    write("marcussonclavertz_2019_promis_sleep", d, [f"PROMIS{i}" for i in range(1, 9)], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
