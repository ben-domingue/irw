#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35465077
# DOI: 10.6084/m9.figshare.35465077
# Data: Sleep quality Dataset_cleaned.sav
# License: CC BY 4.0 (figshare's DataCite record for the DOI)
# Codebook: none; the .sav variable and value labels document the columns
# Adolescents aged 10-19 in Calabar, Nigeria, 666 people.
#   psqi            Pittsburgh Sleep Quality Index, the 0-3 rated questions (survey questions 13-25)
#   sleep_hygiene   Sleep Hygiene Index, survey questions 31-42, 0 never to 4 always
#   k10             Kessler Psychological Distress Scale, survey questions 43-52, 1 none of the time to 5 all of the time
# item is "q" plus the survey question number that opens the source column name. Questions 22 and 25 of the PSQI have their own
#   answer labels (very good to very bad; no problem to a very big problem).
# Not carried over: local government area, ward and ethnic group; bed-partner questions 26-30; scores and regression diagnostics.
# Item text: not shipped -- third-party scales; the column names carry shortened wording only.
# PII: none beyond the area fields left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ubah_2026_adolescent_sleep")
FILES = {
    "sleep_quality_cleaned.sav": ("https://ndownloader.figshare.com/files/72915931",
        "12879121a803a696ca3a788f8e97f3d170be118122d93a3c5be39f34c8d5fca6"),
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
    d, _ = pyreadstat.read_sav(raw("sleep_quality_cleaned.sav"))
    assert len(d) == 666, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["@_1_Age"].astype("Int64")
    d["cov_sex"] = d["@_2_Sex"].map({1: "male", 2: "female"})
    d["cov_education"] = d["@_6_Level_of_Education"].map({1: "no formal education", 2: "primary", 3: "secondary", 4: "tertiary"})
    q = {}
    for c in d.columns:
        parts = c.split("_")
        if c.startswith("@_") and parts[1].isdigit():
            q[int(parts[1])] = c
    d["cov_repeated_row"] = repeated(d, [q[i] for i in list(range(13, 26)) + list(range(31, 53))])
    covs = ["cov_age", "cov_sex", "cov_education"]
    if d["cov_repeated_row"].any():
        print("repeated rows", int(d["cov_repeated_row"].sum()))
        covs.append("cov_repeated_row")
    write("ubah_2026_psqi", d, {q[i]: f"q{i}" for i in range(13, 26)}, [0, 1, 2, 3], covs)
    write("ubah_2026_sleep_hygiene", d, {q[i]: f"q{i}" for i in range(31, 43)}, [0, 1, 2, 3, 4], covs)
    write("ubah_2026_k10", d, {q[i]: f"q{i}" for i in range(43, 53)}, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
