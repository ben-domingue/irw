#!/usr/bin/env python3
# Source: https://zenodo.org/records/22647104
# DOI: 10.5281/zenodo.22647104
# Maxfield, N. (2026). Post-Sentence Responses to Syntax–Plausibility Conflict in Dative Sentences Produced With versus Without Stuttering [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22647104
# Data: experimental_trial_data.csv
# License: GPL-3.0 (stated on the deposit)
# Codebook: none
# Adults who heard sentences spoken with or without stuttering, 224 people, 24 sentences each, and answered a yes/no question about each one.
# resp is 1 when the answer follows the literal grammar of the sentence and 0 when it does not.
# Each of 24 sentence frames has four versions (plausible or implausible, double object DO or prepositional PD) and each person heard one of them;
# the item code is the frame number and the version, so a person answers 24 of the 96 items.
# The separate attention-check sentences are left out.
# Item text: not shipped -- sentences and questions are in the data file (columns Sentence and ProbeQuestion); the deposit does not say whether they are the author's own or taken from earlier dative sentence studies.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "maxfield_2026_sentence_interpretation")
FILES = {
    'experimental_trial_data.csv': ('https://zenodo.org/api/records/22647104/files/experimental_trial_data.csv/content',
        'cb84067db838011adc0ab91e115dfbf0237058a4daeb9aa05f1d1e3b6329e628'),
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
    d = pd.read_csv(raw("experimental_trial_data.csv"))
    assert len(d) == 5376 and not d.duplicated(["Subject", "Item"]).any()
    version = d["Sentence Type"].str.strip().str.replace(" ", "_")
    d["code"] = "S" + d["Item"].astype(str).str.zfill(2) + "_" + version
    assert d.groupby("code")["Sentence"].nunique().eq(1).all() and d["code"].nunique() == 96
    w = d.pivot(index="Subject", columns="code", values="Response1Literal0Nonliteral").reset_index()
    w["id"] = w["Subject"]
    w["cov_speech"] = w["Subject"].map(d.groupby("Subject")["GroupMinusPoint5WoS"].first()).map({-0.5: "without stuttering", 0.5: "with stuttering"})
    write("maxfield_2026_sentence_interpretation", w, sorted(d["code"].unique()), [0, 1], ["cov_speech"])


if __name__ == "__main__":
    main()
