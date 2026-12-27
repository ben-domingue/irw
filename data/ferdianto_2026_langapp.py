#!/usr/bin/env python3
# Source: https://zenodo.org/records/21468220
# DOI: 10.5281/zenodo.21468220
# Ferdianto, F., Hardjoloekito, M. H., Ramdhania, S., & Amelia, C. Z. (2026). HOW AI-DRIVEN PERSONALIZATION AND GAMIFICATION SHAPE CONTINUANCE INTENTION IN MOBILE LANGUAGE LEARNING APPLICATIONS Dataset [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21468220
# Data: Questionnaires_Result_-_How_AI-Driven_Personalization_and_Gamification_Shape_Continuance_Intention_in_Mobile_Language_Learning_Applications.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 426 people, 25 items.
# The deposit does not say which end of the scale is agreement.
# Item text: not shipped -- the deposit holds item codes only, no wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ferdianto_2026_langapp")
FILES = {
    'Questionnaires_Result_-_How_AI-Driven_Personalization_and_Gamification_Shape_Continuance_Intention_in_Mobile_Language_Learning_Applications.csv': ('https://zenodo.org/api/records/21468220/files/Questionnaires%20Result%20-%20How%20AI-Driven%20Personalization%20and%20Gamification%20Shape%20Continuance%20Intention%20in%20Mobile%20Language%20Learning%20Applications.csv/content',
        'bf91d4fa1094800ba110bd1fd1d1ff19196629472343ca983cfb9e3dbb1ba5ea'),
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
    d = pd.read_csv(raw('Questionnaires_Result_-_How_AI-Driven_Personalization_and_Gamification_Shape_Continuance_Intention_in_Mobile_Language_Learning_Applications.csv'))
    assert len(d) == 426
    d["id"] = range(1, 427)
    scales = {
        'personalization': [f"AIP{i}" for i in range(1, 6)],
        'usefulness': [f"PU{i}" for i in range(1, 6)],
        'gamification': [f"GAM{i}" for i in range(1, 6)],
        'engagement': [f"UE{i}" for i in range(1, 6)],
        'continuance': [f"CI{i}" for i in range(1, 6)],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_repeated_row']
    for name, items in scales.items():
        write("ferdianto_2026_langapp_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
