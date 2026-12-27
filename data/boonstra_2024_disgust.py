#!/usr/bin/env python3
# Source: https://doi.org/10.34894/AULILF
# DOI: 10.34894/AULILF
# Boonstra, F., de Jong, P. J., Schulz, R., & Glashouwer, K. A. (2024). Data: Disgust in anorexia nervosa: testing a theoretical model connecting negative body image to disgust propensity, disgust sensitivity, and self-disgust [Data set]. DataverseNL. https://doi.org/10.34894/AULILF
# Data: Disgust_AN_data_anonymized.sav
# License: CC BY-NC 4.0 (CC BY-NC 4.0 on the DataverseNL record)
# Codebook: none
# Adolescents with anorexia nervosa and a comparison group in the Netherlands, 126 people. Disgust Propensity and Sensitivity Scale (16, 1-5), Eating Disorder Examination Questionnaire (attitude and frequency items scored 0-6), Self-Disgust Eating Disorder Scale (16, 1 strongly agree to 7 strongly disagree) and Body Checking and Avoidance Questionnaire (27, 1-4).
# Reversed copies and scale scores are left out, as are the EDE-Q questions that ask for a number of times or days. One EDE-Q item has a few answers above 6, which are dropped.
# cov_group: 1 anorexia, 2 comparison.
# Item text: not shipped; the Dutch wording is in the variable labels, but the terms of the four instruments' Dutch versions were not established.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "boonstra_2024_disgust")
FILES = {
    "Disgust_AN_data_anonymized.sav": ("https://dataverse.nl/api/access/datafile/552946?format=original",
        "c69ff1a34a9434222c7612f4bb46f276957f70e3f00d405a624963b2cb952043"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_spss(raw("Disgust_AN_data_anonymized.sav"), convert_categoricals=False)
    assert len(d) == 126
    d["id"] = range(1, 127)
    d["cov_group"] = d["Group"]
    covs = ["cov_group"]
    write("boonstra_2024_dpss_r", d, [f"DPSS_R_{i}" for i in range(1, 17)], [1, 2, 3, 4, 5], covs)
    ede = [f"EDE_Q_1_12_{i}" for i in range(1, 13)] + ["EDE_Q_19_1", "EDE_Q_20_1", "EDE_Q_21_1"] + [c for c in d.columns if c.startswith("EDE_Q_22_28_")]
    write("boonstra_2024_ede_q", d, ede, [0, 1, 2, 3, 4, 5, 6], covs)
    write("boonstra_2024_sdes", d, [f"SDES_{i}" for i in range(1, 17)], [1, 2, 3, 4, 5, 6, 7], covs)
    write("boonstra_2024_bcaq", d, [f"BCAQ_{i}" for i in range(1, 28)], [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
