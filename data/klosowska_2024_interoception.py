#!/usr/bin/env python3
# Source: https://doi.org/10.57903/UJ/DFKYZF
# DOI: 10.57903/UJ/DFKYZF
# Kłosowska, J., Cieśla, A., Szymańska, D., Jankowska, A., & Prochwicz, K. (2024). Interoception as a predictor of emotion regulation strategies and intensity of body-focused repetitive behaviors among individuals with skin picking symptoms [Data set]. Jagiellonian University Repository (RODBUK). https://doi.org/10.57903/UJ/DFKYZF
# Data: Database_v1.csv
# License: CC0 1.0 (CC0 1.0 on the Jagiellonian University Repository (RODBUK) record)
# Codebook: Codebook.csv
# Polish adults with and without skin picking, 136 people. Skin Picking Scale-Revised (8, 0-4), Regulation of Emotion Systems Survey (38, 1-5), Multidimensional Assessment of Interoceptive Awareness (32, 0-5), and a phone diary with up to 21 prompts that asked which of six ways of handling an emotion was used (0/1).
# wave is the prompt number, 1-21, in the diary table. Scale scores and heartbeat measures are left out.
# Item text: not shipped; the codebook gives item numbers.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "klosowska_2024_interoception")
FILES = {
    "Database_v1.csv": ("https://uj.rodbuk.pl/api/access/datafile/5797?format=original",
        "fa35efd1da99f5e609674e8b3598564a96d439d3c47e14d7c5d1539b5abe9b28"),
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
    d = pd.read_csv(raw("Database_v1.csv"), sep=";", encoding="utf-8-sig", decimal=",")
    assert len(d) == 136
    d["id"] = range(1, 137)
    d["cov_group"], d["cov_gender"], d["cov_age"], d["cov_education"] = d["Group"], d["Gender"], d["Age"], d["Education"]
    covs = ["cov_group", "cov_gender", "cov_age", "cov_education"]
    write("klosowska_2024_sps_r", d, [f"SPS_R_{i}" for i in range(1, 9)], [0, 1, 2, 3, 4], covs)
    write("klosowska_2024_ress", d, [f"RESS_item_{i}" for i in range(1, 39)], [1, 2, 3, 4, 5], covs)
    write("klosowska_2024_maia", d, [f"MAIA_item_{i}" for i in range(1, 33)], [0, 1, 2, 3, 4, 5], covs)
    ways = ["Rumination", "supression", "expression", "relaxation", "distraction", "reappraisal"]
    x = pd.concat([d[["id"] + covs + [f"EMA_{w}_{k}" for w in ways]].rename(columns={f"EMA_{w}_{k}": f"EMA_{w}" for w in ways}).assign(wave=k) for k in range(1, 22)], ignore_index=True)
    write("klosowska_2024_ema_regulation", x, [f"EMA_{w}" for w in ways], [0, 1], ["wave"] + covs)


if __name__ == "__main__":
    main()
