#!/usr/bin/env python3
# Source: https://osf.io/t43ym
# DOI: 10.1371/journal.pone.0339325 (paper; the OSF project osf.io/t43ym has no DOI)
# Mattingley, W., Panther, F., Todd, S., Hay, J., King, J., & Keegan, P. J. (2024). Exploring the role of meaning in non-Māori speakers’ 'proto-lexicon’ [Data set]. OSF. https://osf.io/t43ym
# Data: word_learning.tsv, demographics.tsv, definitions.tsv, identification_2.tsv, identification_3.tsv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: TechnicalSupplement.html
# word_learning: learners choose the picture-paired word in three cycles; resp 1 is a correct choice. word_definitions: whether people who do not speak Maori give a good definition of a Maori word (1) or not (0). word_identif: how sure people are that a string is a real Maori word (1 to 5); the spelling is the one shown. Response times recorded in milliseconds are given in seconds. Lexical tasks have a floor of 50 people in the IRW.
# Item text: none needed: the items are the words.
# PII: numeric participant codes made by the authors; dates and times of answers are not carried.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mattingley_2024_maori_words")
FILES = {
    'word_learning.tsv': ('https://osf.io/download/694f116db81334005095fc34/',
        '8f126505af358f986f7e9362f786293caba85644eb7f713de8497696b783bb5a'),
    'demographics.tsv': ('https://osf.io/download/8rfvp/',
        '9232746145b55ac471465fa0495fbf7f5b8cc0d1bf0709d0cd44567cc0262ac9'),
    'definitions.tsv': ('https://osf.io/download/my2px/',
        'b0795f64a081979393398bcf1f4d02a32985dc7740c71ecb9663d21f77915706'),
    'identification_2.tsv': ('https://osf.io/download/v2xb4/',
        'd39362e7152ad27e49f125fa395f2653e23760b8b4e9dcb3c883c704fe71f0c5'),
    'identification_3.tsv': ('https://osf.io/download/694f119fef3b58e367f34e10/',
        '4c6c1915c9aa7e28af77d57d5f79a8229d308be9cc54cf1927078669572202ec'),
}

def trials(table, d, covs, trial, floor=100, allowed=(0, 1)):
    """Write a table with one row per trial; `trial` lists the trial_ columns."""
    d = d.dropna(subset=["item", "resp"]).copy()
    d["resp"] = d["resp"].astype(int)
    assert d["resp"].isin(allowed).all()
    d.loc[~(d["rt"] > 0), "rt"] = float("nan")
    d["rt"] = d["rt"].round(4)
    d = d[["id", "item", "resp", "rt"] + trial + covs].sort_values(["id"] + trial)
    assert not d.duplicated(["id", "item"] + trial).any()
    assert d["id"].nunique() >= floor and d["item"].nunique() >= 3
    fails = [c for c in run_qc(d, permitted_values=list(allowed)) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    d.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {d['id'].nunique()} ids, {d['item'].nunique()} items, {len(d)} rows")


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_csv(raw("word_learning.tsv"), sep="\t")
    g = pd.read_csv(raw("demographics.tsv"), sep="\t").rename(columns={"age": "cov_age_band", "gender": "cov_gender", "education": "cov_education_code", "maoriProf": "cov_maori_proficiency", "maoriExpo": "cov_maori_exposure"})
    covs = ["cov_age_band", "cov_gender", "cov_education_code", "cov_maori_proficiency", "cov_maori_exposure"]
    d["trial_number"] = d.groupby("PID").cumcount() + 1
    d = d.merge(g[["jatosId"] + covs], left_on="PID", right_on="jatosId", how="left", validate="m:1")
    assert d["cov_gender"].notna().mean() > 0.95
    d = d.rename(columns={"word": "item", "correct": "resp", "cycle": "trial_cycle"})
    d["id"], d["rt"] = d["PID"], d["response_time_keyboard_response"] / 1000
    d["itemcov_type"] = d["type"]
    trials("mattingley_2024_word_learning", d, covs + ["itemcov_type"], ["trial_number", "trial_cycle"])

    d = pd.read_csv(raw("definitions.tsv"), sep="\t")
    d = d.rename(columns={"word": "item", "trialNumber": "trial_number", "age": "cov_age_band", "gender": "cov_gender", "education": "cov_education", "maoriProf": "cov_maori_proficiency", "maoriExpo": "cov_maori_exposure"})
    d["id"], d["rt"], d["resp"] = d["PID"], d["reactionTime"], d["enteredResponse"].map({"not good": 0, "good": 1})
    trials("mattingley_2024_word_definitions", d, [c.replace("_code", "") for c in covs], ["trial_number"], floor=50)

    d = pd.read_csv(raw("identification_2.tsv"), sep="\t")
    d["id"] = d["workerId"]
    d = d.rename(columns={"stimulus": "item", "enteredResponse": "resp", "trialNumber": "trial_number", "type": "itemcov_type"})
    d["rt"] = d["reactionTime"] / 1000
    trials("mattingley_2024_word_identif", d, ["itemcov_type"], ["trial_number"], allowed=(1, 2, 3, 4, 5))

    d = pd.read_csv(raw("identification_3.tsv"), sep="\t")
    d = d.rename(columns={"stimulus": "item", "enteredResponse": "resp", "trialNumber": "trial_number", "type": "itemcov_type"})
    d["id"], d["rt"] = d["PID"], d["reactionTime"]
    trials("mattingley_2024_word_identif_exp3", d, ["itemcov_type"], ["trial_number"], floor=50, allowed=(1, 2, 3, 4, 5))


if __name__ == "__main__":
    main()
