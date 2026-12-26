#!/usr/bin/env python3
# Source: https://zenodo.org/records/24676529
# DOI: 10.5281/zenodo.24676529
# mint, m. (2026). How Transparent Packaging Shapes Sustainable Agri Food Consumption through Psychological Ownership [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24676529
# Data: study1_clean_english.csv, study2_clean_english.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/24676529/files/QuestionnaireI.docx/content
# Two experiments with the same scales, 200 and 211 people; cov_study tells them apart. All items 1-7: psychological ownership (3), purchase intention (3),
# environmental attitudes (nep, 4). nep_item4 is worded the other way and is as answered (it correlates negatively with the other three).
# cov_condition is the assigned package: study 1 crosses transparency and material label, study 2 has three window sizes. No arm is a plain control, so there is no treat column.
# The depositor's name is given only as "mint, mint".
# Item text: not shipped -- English wording is in QuestionnaireI.docx and QuestionnairII.docx in the deposit; the NEP is held and the other two scales name
# no source.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mint_2026_packaging")
FILES = {
    'study1_clean_english.csv': ('https://zenodo.org/api/records/24676529/files/study1_clean_english.csv/content',
        'bb4b4ec8d8ec90288ff3d3591ca7d47ad81198611572192d9508ded336b7c1db'),
    'study2_clean_english.csv': ('https://zenodo.org/api/records/24676529/files/study2_clean_english.csv/content',
        '31fecc992fdaa2478f63a0fc673eaa6d8d638c38df38a707940c854ae618148c'),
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
    a = pd.read_csv(raw("study1_clean_english.csv"))
    b = pd.read_csv(raw("study2_clean_english.csv"))
    assert len(a) == 200 and len(b) == 211
    a["cov_condition"] = a["transparency_condition"] + "; " + a["material_label_condition"]
    b["cov_condition"] = "Window: " + b["window_ratio_condition"]
    d = pd.concat([a.assign(cov_study=1), b.assign(cov_study=2)], ignore_index=True)
    assert d["participant_id"].is_unique
    d["id"] = d["participant_id"]
    d["cov_gender"] = d["gender"].str.lower()
    d["cov_age_group"] = d["age_group"]
    d["cov_education"] = d["education"]
    nep = {"nep_item1": "nep_item1", "nep_item2": "nep_item2", "nep_item3": "nep_item3", "nep_item4_reverse_keyed": "nep_item4_reverse_keyed"}
    for name, items in [("psychological_ownership", [f"po_item{i}" for i in (1, 2, 3)]), ("purchase_intention", [f"pi_item{i}" for i in (1, 2, 3)]), ("nep", nep)]:
        write(f"mint_2026_{name}", d, items, list(range(1, 8)), ["cov_study", "cov_condition", "cov_gender", "cov_age_group", "cov_education"])


if __name__ == "__main__":
    main()
