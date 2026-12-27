#!/usr/bin/env python3
# Source: https://zenodo.org/records/24552618
# DOI: 10.5281/zenodo.24552618
# Franck, J. (2026). Achievement Emotions in Migrant Language Learning [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24552618
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: description of the deposit
# 405 adult migrants learning the language of the host country. Answers are 1 to 5. The emotion items name the emotion and the number of the statement. Whether the person was forced to leave (cov_forced) leaves out the seven answers with the third code.
# Item text: not shipped -- the file has item codes only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "franck_2026_migrant_emotions")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/24552618/files/panorama_DAT.csv/content',
        '36feac127fe9ca4e70e6182d9cc403a69836809c42f04601f83ab15509117284'),
}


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
    d = pd.read_csv(raw("data.csv"))
    assert len(d) == 405
    d["id"] = range(1, 406)
    d["cov_forced"] = d["contrainte01"].map({1: "forced", 2: "voluntary"})
    d["cov_age"], d["cov_ses"], d["cov_language_skill"] = d["age"], d["ses_perso"], d["competences_langue"]
    covs = ["cov_forced", "cov_age", "cov_ses", "cov_language_skill"]
    t, five = "franck_2026_migrant_", [1, 2, 3, 4, 5]
    write(t + "control", d, [f"control_{i}" for i in range(1, 9)], five, covs)
    write(t + "value", d, [f"valeur_{i}" for i in range(1, 7)], five, covs)
    write(t + "emotions", d, [f"{e}_classe{i}" for e in ("plaisir", "espoir", "fierte", "colere", "anxiete", "honte", "desespoir", "ennui") for i in range(1, 5)], five, covs)


if __name__ == "__main__":
    main()
