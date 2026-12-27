#!/usr/bin/env python3
# Source: https://zenodo.org/records/16073
# DOI: 10.5281/zenodo.16073
# Presaghi, F., Manca, M., Rodriguez-Franco, L., & Curcio, G. (2015). A Questionnaire for the Assessment of Violent Behaviors in Young Couples: The Italian Version of Dating Violence Questionnaire (DVQ). PLOS ONE, 10(5), e0126089. https://doi.org/10.1371/journal.pone.0126089
# Data: total_sample_test_retest_PLOSONE.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# 418 Italian university students; 237 or fewer answered the retest and the follow-up scales. wave 1 is the first test, wave 2 the retest.
# Dating Violence Questionnaire, 42 behaviours of the partner. Frequency (cuv..a), 0 never to 4 almost always. Distress (cuv..b), 0-4, how much the behaviour bothered the person.
# Eysenck Personality Questionnaire-Revised short form, 48 yes/no items; Breaking Relationship Scale, 7 behaviours after the break-up, 0/1.
# Questions 43 to 61 (facts about the relationship) and income and work are not used. 19 rows share a participant code with another row but differ in age or answers, so the id is the row.
# Item text: not shipped -- the file has item numbers only; the DVQ-Italian version has a PsycTESTS record (10.1037/t46662-000) and the EPQ-R is a commercial test.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "presaghi_2015_dating_violence")
FILES = {
    'total_sample_test_retest_PLOSONE.csv': ('https://zenodo.org/api/records/16073/files/total_sample_test_retest_PLOSONE.csv/content',
        'ffbc61e48cd0109f9069be64c830a5e08f3bc862e9bff169b50397177be234d5'),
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
    d = pd.read_csv(raw("total_sample_test_retest_PLOSONE.csv"))
    assert len(d) == 418
    d["id"] = range(1, 419)
    d["cov_age"] = d["eta"]
    d["cov_gender"] = d["gender"].map({1: "male", 2: "female"})
    covs = ["cov_age", "cov_gender"]
    for kind, name in (("a", "frequency"), ("b", "distress")):
        codes = [f"cuv{i}{kind}" for i in range(1, 43)]
        first = d[["id"] + covs + codes].assign(wave=1)
        second = d[["id"] + covs + [c + "_r" for c in codes]].rename(columns={c + "_r": c for c in codes}).assign(wave=2)
        write("presaghi_2015_dvq_" + name, pd.concat([first, second], ignore_index=True), codes, [0, 1, 2, 3, 4], ["wave"] + covs)
    write("presaghi_2015_epqr_s", d, [f"ey{i}" for i in range(1, 49)], [0, 1], covs)
    write("presaghi_2015_breakup_reaction", d, [f"brs{i}" for i in range(1, 8)], [0, 1], covs)


if __name__ == "__main__":
    main()
