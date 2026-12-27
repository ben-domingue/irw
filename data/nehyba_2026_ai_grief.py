#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/EXHS6
# DOI: 10.17605/OSF.IO/EXHS6
# Nehyba, J. (2026). AI grief at work and study: Development of a self-report scale [Data set]. OSF. https://doi.org/10.17605/OSF.IO/EXHS6
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: data-and-code/codebook.csv
# Records the author flagged as signs of an AI agent are left out. unrecognized_loss was asked after at least one marked loss and ai_ambivalence only of AI users. id is the participant number, which is in random order. The two-item sets AC and HO and the two teaching items are not used.
# Item text: shipped from codebook.csv, except atai (Attitudes Towards Artificial Intelligence scale, no located grant).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nehyba_2026_ai_grief")
FILES = {
    'data.csv': ('https://osf.io/download/jpy5m/',
        '5de725e3d12eab4629701f6cd38f2904b9a2cd75c88e153cc25caca0db5de510'),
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
    d = d[d["flagged_ai_agent"] != 1].copy()
    d["id"] = d["participant"]
    ren = {"status": "status", "country": "country", "age": "age_band", "gender": "gender", "field": "field", "education": "education", "ai_use_frequency": "ai_use_frequency"}
    d = d.rename(columns={a: "cov_" + b for a, b in ren.items()})
    covs = ["cov_" + b for b in ren.values()]
    pick = lambda p: [c for c in d.columns if re.fullmatch(p, c)]
    r = lambda lo, hi: list(range(lo, hi + 1))
    write("nehyba_2026_ai_grief", d, pick(r"B\d+"), r(0, 4), covs)
    write("nehyba_2026_atai", d, pick(r"T\d"), r(0, 10), covs)
    write("nehyba_2026_phq4", d, pick(r"P\d"), r(0, 3), covs)
    write("nehyba_2026_unrecognized_loss", d, pick(r"C\d+"), r(1, 5), covs)
    write("nehyba_2026_ai_ambivalence", d, pick(r"D\d+"), r(1, 5), covs)
    write("nehyba_2026_ai_losses", d, pick(r"loss_A\d+"), r(0, 1), covs)
    write("nehyba_2026_ai_gains", d, pick(r"gain_A\d+"), r(0, 1), covs)


if __name__ == "__main__":
    main()
