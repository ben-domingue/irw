#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/4HX9Y
# DOI: 10.17605/OSF.IO/4HX9Y (paper 10.1371/journal.pone.0265839)
# Ejelöv, E. (2020). Norm attribution [Data set]. OSF. https://doi.org/10.17605/OSF.IO/4HX9Y
# Data: experiment_1.sav, experiment_2.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: labels in the files
# Two experiments (cov_study) on why others buy eco-labelled products. The item codes of experiment 1 are used for both. People who failed the attention check are kept.
# Item text: norm_attribution not shipped -- items adapted from the Motivation Toward the Environment Scale, a published scale without a located grant (wording in the SPSS labels). choice_exp2 shipped for the questions with labels.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ejelov_2020_norm_attribution")
FILES = {
    'experiment_1.sav': ('https://osf.io/download/6dxz2/',
        '561c43e9f62fb14c0e13d27228d69f01707c06f4842d2e9dd2c80e82434b1ee7'),
    'experiment_2.sav': ('https://osf.io/download/zkfw8/',
        '60d76c1d6dd28b1ee5ab863191922559d136ad1bb10817f49f0a6e7466815d56'),
}

def sav(name):
    """(frame, metadata) of an SPSS file."""
    return pyreadstat.read_sav(raw(name))


def lab(d, m, c):
    """Text of the value labels of column c."""
    return d[c].map({k: v.strip().lower() for k, v in m.variable_value_labels[c].items()})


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
    names = ["critisism", "recogition", "pleasureimproving", "likefeel", "avoidupsetting", "friendsinsist", "pleasuremastering", "pleasurecontributing"]
    other = ["AvoidCritisism", "RecognitionOthers", "PleasureImprovingQuality", "Likefeel", "AvoidUpsetting", "Friendsinsist", "PleasureMastering", "PleasureContributing"]
    parts = []
    for n in (1, 2):
        d, m = sav(f"experiment_{n}.sav")
        d["id"] = [f"{n}_{i}" for i in range(1, len(d) + 1)]
        d["cov_study"] = f"experiment {n}"
        d["cov_age"] = d["Age"]
        d["cov_gender"] = lab(d, m, "Gender")
        d["cov_condition"] = lab(d, m, "Condition_before_exclusion_criteria").str.replace(" norm", "")
        parts.append(d.rename(columns={"MTES_" + a: "MTES_" + b for a, b in zip(other, names)}))
    covs = ["cov_study", "cov_age", "cov_gender", "cov_condition"]
    write("ejelov_2020_norm_attribution", pd.concat(parts, ignore_index=True), ["MTES_" + i for i in names], list(range(1, 8)), covs)
    write("ejelov_2020_choice_exp1", parts[0], [c for c in parts[0].columns if re.fullmatch(r"DV_.*choice_.*", c)], [0, 1], covs[1:])
    write("ejelov_2020_choice_exp2", parts[1], [c for c in parts[1].columns if re.fullmatch(r"DV_.*", c)], list(range(1, 8)), covs[1:])


if __name__ == "__main__":
    main()
