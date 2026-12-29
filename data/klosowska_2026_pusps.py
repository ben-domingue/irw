#!/usr/bin/env python3
# Source: https://doi.org/10.57903/UJ/FEMCMH
# DOI: 10.57903/UJ/FEMCMH
# Kłosowska, J., Prochwicz, K., & Sznajder, D. (2026). Development and Psychometric Evaluation of the Premonitory Urge for Skin Picking Scale - research data [Data set]. Jagiellonian University Repository (RODBUK). https://doi.org/10.57903/UJ/FEMCMH
# Data: Dataset_Questionnaires.csv
# License: CC0 1.0 (CC0 1.0 on the Jagiellonian University Repository (RODBUK) record)
# Codebook: Codebook_Questionnaires.csv
# Polish adults who pick their skin, 131 people. Premonitory Urge for Skin Picking Scale (9, 1-4), Skin Picking Scale-Revised (8, 0-4) and MAIA-2 items (24, 0-5).
# Item text: not shipped; the codebook gives item numbers.
# PII: none in the file. The demographics are in a separate file with no stated link and are not merged.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "klosowska_2026_pusps")
FILES = {
    "Dataset_Questionnaires.csv": ("https://uj.rodbuk.pl/api/access/datafile/40575?format=original",
        "4434816464c741f8c3bf2de1e6feea3a2238b4e6b8f45ba07cd6e049def7562f"),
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
    d = pd.read_csv(raw("Dataset_Questionnaires.csv"), sep=";", encoding="utf-8-sig")
    assert len(d) == 131
    d["id"] = range(1, 132)
    write("klosowska_2026_pusps", d, [f"PUSPS_{i}" for i in range(1, 10)], [1, 2, 3, 4], [])
    write("klosowska_2026_sps_r", d, [f"SPS_R_{i}" for i in range(1, 9)], [0, 1, 2, 3, 4], [])
    write("klosowska_2026_maia2", d, [f"MAIA_2_{i}" for i in range(1, 25)], [0, 1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
