#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/26AE8
# DOI: 10.17605/OSF.IO/26AE8
# Tinhof, D. L., & Mayer, A. (2025). Offline and Online Personality Traits: Contextual Effects and Implications for Digital Behavior [Data set]. OSF. https://doi.org/10.17605/OSF.IO/26AE8
# Data: data.csv
# License: CC BY-NC-SA 4.0 (stated on the deposit)
# Codebook: none for the covariate codes; the supplement names the scales
# The same 60 items answered about oneself offline and online, twice (wave 1 and 2). The item code is the trait letter and the running number within the trait. Copies ending in R (reversed) and the scale scores are not used. The codes of sex, nationality, education and work are not explained in the deposit and are kept as codes.
# Item text: not shipped -- the file has item codes only; the Big Five Inventory-2 is held in the register.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tinhof_2026_online_personality")
FILES = {
    'data.csv': ('https://osf.io/download/gupvf/',
        '7533998f14a1e966722a86065002b8f1e6f2149b870cdf969aa85ea549e40657'),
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
    d = pd.read_csv(raw("data.csv"), sep=None, engine="python")
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["S1_Age"]
    for a, b in (("sex", "S1_Sex"), ("nationality", "S1_Nat"), ("education", "S1_Edu"), ("work", "S1_Work")):
        d["cov_" + a + "_code"] = d[b]
    covs = ["cov_age", "cov_sex_code", "cov_nationality_code", "cov_education_code", "cov_work_code"]
    write("tinhof_2026_internet_activities", d, [c for c in d.columns if re.fullmatch(r"S1_IA[A-Z][a-z]+", c)], [1, 2, 3, 4, 5], covs)
    for table, letter in (("tinhof_2026_bfi2_offline", "f"), ("tinhof_2026_bfi2_online", "n")):
        parts = []
        for wave in (1, 2):
            p = d[["id"] + covs + [f"S{letter}{wave}_{t}{i}" for i in range(1, 13) for t in "EACNO"]].copy()
            p.columns = [c.split("_", 1)[1] if re.match(r"S[fn][12]_", c) else c for c in p.columns]
            p["wave"] = wave
            parts.append(p)
        x = pd.concat(parts, ignore_index=True)
        write(table, x, [t + str(i) for i in range(1, 13) for t in "EACNO"], [1, 2, 3, 4, 5], covs + ["wave"])


if __name__ == "__main__":
    main()
