#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.t76hdr88q
# DOI: 10.5061/dryad.t76hdr88q
# Bunce, C., Eggleston, A., Brennan, R., & Over, H. (2025). To what extent is research on infrahumanization confounded by intergroup preference?. Royal Society Open Science, 12(4), 241348. https://doi.org/10.1098/rsos.241348
# Data: emotion_ratings.xlsx, infrahumanization_experiment.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: https://datadryad.org/api/v2/files/3972299/download
# 250 emotion words and what adults think of them, plus an experiment on Christians and Muslims.
# bunce_2025_emotion_norms: a stimulus-norming study, so id is the word, item the dimension (humanness, prosociality, valence) and rater the person, resp 0-100.
# Three separate samples of 200 people each rated all words on one dimension, so the rater code starts with the dimension.
# bunce_2025_emotion_familiarity: id is the person (600), item the word, resp 1 if the person knows the word and 0 if not.
# bunce_2025_emotion_attribution: how strongly Christians (ingroup) or Muslims (outgroup) typically feel each emotion, 0-100, 72 items, 140 people;
# the item code is the word set (most or least confounded with prosociality), the group and the word as spelled in the file.
# Left out: people the authors excluded, attention checks, mean ratings, and two-item measures of group preference and dehumanization.
# Item text: bunce_2025_emotion_attribution shipped (column headings). The other two not shipped -- the item codes are the dimension names or the words, and the exact questions are not in the deposit.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bunce_2025_emotion_words")
FILES = {
    'emotion_ratings.xlsx': ('https://datadryad.org/api/v2/files/3972297/download',
        'b9657aac99a4e7c5024c411d7384af1b45b9a236ab67ccaa2e4811d1e2f4a07b'),
    'infrahumanization_experiment.xlsx': ('https://datadryad.org/api/v2/files/3972296/download',
        '7b2d9a65e5ae416ee57ba2e4e41e7f3b0ed33fbe28100f48c3abb9f3cf4b0507'),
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
    book = pd.read_excel(raw("emotion_ratings.xlsx"), sheet_name=None)
    parts = []
    for sheet in ("Humanness", "Prosociality", "Valence"):
        d = book[sheet].iloc[2:]
        assert d.shape == (200, 251)
        x = d.melt(id_vars=["SubjectID"], var_name="id", value_name="resp")
        x["item"] = sheet.lower()
        x["rater"] = sheet.lower() + "_" + x["SubjectID"].astype(int).astype(str)
        parts.append(x[["id", "item", "resp", "rater"]])
    norms = pd.concat(parts, ignore_index=True)
    norms["resp"] = pd.to_numeric(norms["resp"])
    norms["id"] = norms["id"].str.strip()
    assert len(norms) == 150000 and norms["id"].nunique() == 250 and norms["resp"].between(0, 100).all()
    assert not norms.duplicated(["id", "item", "rater"]).any()
    fails = [c for c in run_qc(norms) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    norms.sort_values(["id", "item"], kind="stable").to_csv(os.path.join(OUT, "bunce_2025_emotion_norms.csv"), index=False)
    print("bunce_2025_emotion_norms: 250 words, 600 raters, 150000 rows")

    d = book["Familiarity"].iloc[2:].reset_index(drop=True)
    words = [c for c in d.columns if c != "SubjectID"]
    d[words] = d[words].apply(lambda c: c.map({"Yes": 1, "No": 0}))
    assert len(d) == 600 and d[words].notna().all().all()
    d["id"] = range(1, 601)
    write("bunce_2025_emotion_familiarity", d, words, [0, 1], [])

    d = pd.read_excel(raw("infrahumanization_experiment.xlsx"), header=None)
    head = d.iloc[1]
    d = d.iloc[2:]
    d = d[d[1] == 1].reset_index(drop=True)
    assert len(d) == 140
    items = {}
    for c in range(26, 98):
        group, word = re.fullmatch(r"How strongly do you think (Christians|Muslims) typically feel (?:feels )?(\w+)\?", head[c].strip()).groups()
        items[c] = ("most" if c < 66 else "least") + "_" + group.lower() + "_" + word
    d["id"] = range(1, 141)
    d["cov_age"] = d[3]
    d["cov_gender"] = d[4].str.strip().map({"Male": "male", "Female": "female"})
    d["cov_order"] = d[2]
    write("bunce_2025_emotion_attribution", d, items, range(101), ["cov_age", "cov_gender", "cov_order"])


if __name__ == "__main__":
    main()
