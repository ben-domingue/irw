#!/usr/bin/env python3
# Source: https://doi.org/10.5522/04/14816121
# DOI: 10.5522/04/14816121
# Kakoulidou, M., Le Cornu Knight, F., Filippi, R., & Hurry, J. (2021). The Effects of Choice on the Reading Comprehension and Enjoyment of Children with Severe Inattention and no Attentional Difficulties. Research on Child and Adolescent Psychopathology, 49(11), 1403-1417. https://doi.org/10.1007/s10802-021-00835-8
# Data: key_data.sav
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# Children in England, with severe inattention or no attentional difficulties, 119 children (the file's other 31 rows are blank).
# Reading motivation, 38 items, 1 very different from you to 4 a lot like you. New Group Reading Test, 20 sentence completion items and 28 text questions, 0/1.
# Conners teacher rating, 39 items, 0 not true at all to 3 very much true, filled in by the teacher; rater says so.
# Seven Conners items (9, 13, 19, 23, 25, 31, 34) and six motivation items (4, 6, 12, 23, 27, 28) are stored reversed (their value labels run the other way) and are returned to the answer given.
# The participant code is replaced by the row position.
# Item text: not shipped -- the variable labels carry the Conners and motivation wording, but these are published instruments with no grant found; the reading test items have no labels.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kakoulidou_2021_reading")
FILES = {
    'key_data.sav': ('https://ndownloader.figshare.com/files/28657440',
        'b3f4868a9d5e46ea3478a43977f2f180a2cc8b8a40213de96accf34609114cfd'),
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
    d = pd.read_spss(raw("key_data.sav"), convert_categoricals=False)
    d = d[d["Codenumber"].notna()].reset_index(drop=True)
    assert len(d) == 119 and d["Codenumber"].is_unique
    d["id"] = range(1, 120)
    d["cov_gender"] = d["Sex"].map({0: "male", 1: "female"})
    d["cov_sen_status"] = d["SENstatus"].map({1: "SEN support", 2: "education, health and care plan", 3: "none"})
    covs = ["cov_gender", "cov_sen_status"]
    motivation = [f"ReadingMotivationQuestion{i}" for i in range(1, 39)]
    write("kakoulidou_2021_reading_motivation", d, motivation, [1, 2, 3, 4], covs,
          undo=[f"ReadingMotivationQuestion{i}" for i in (4, 6, 12, 23, 27, 28)], top=5)
    ngrt = [c for c in d.columns if c.endswith("_NGRT") and ("SentenceCompletion" in c or "Question" in c)]
    assert len(ngrt) == 48
    write("kakoulidou_2021_reading_test", d, ngrt, [0, 1], covs)
    d["rater"] = "teacher"
    write("kakoulidou_2021_conners_teacher", d, [f"TeacherConnersItem{i}" for i in range(1, 40)], [0, 1, 2, 3], ["rater"] + covs,
          undo=[f"TeacherConnersItem{i}" for i in (9, 13, 19, 23, 25, 31, 34)], top=3)


if __name__ == "__main__":
    main()
