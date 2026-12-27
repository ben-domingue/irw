#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/2EB4K
# DOI: 10.17605/OSF.IO/2EB4K (paper 10.1371/journal.pone.0276143)
# Buvár, Á. (2022). Influencer's COVID-19 message in sponsored posts [Data set]. OSF. https://doi.org/10.17605/OSF.IO/2EB4K
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# An experiment with sponsored posts of influencers; the groups differ in the COVID-19 message and the brand. The codes of gender, education and the groups are not explained in the deposit and are kept as codes.
# Item text: not shipped -- the file has item codes only; the scales are named in the paper.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "buvar_2022_influencer")
FILES = {
    'data.csv': ('https://osf.io/download/8tfeq/',
        '75c577956a89a631d83db7709a7bd6b62fa4ba512c70170014da045c9e913e2d'),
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
    d = pd.read_csv(raw("data.csv"), sep=None, engine="python", encoding="utf-8-sig")
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = pd.to_numeric(d["age"], errors="coerce")
    for a, b in (("gender", "gender"), ("education", "edu"), ("covid_message", "gr_cov"), ("brand", "group_brand")):
        d["cov_" + a + "_code"] = pd.to_numeric(d[b], errors="coerce")
    covs = ["cov_age", "cov_gender_code", "cov_education_code", "cov_covid_message_code", "cov_brand_code"]
    r = lambda p, n: [f"{p}_{i}" for i in range(1, n + 1)]
    write("buvar_2022_parasocial", d, r("EPSI", 6), list(range(1, 8)), covs)
    write("buvar_2022_ad_attitude", d, r("ad_att", 5), list(range(1, 8)), covs)
    write("buvar_2022_congruence", d, r("con", 4), list(range(1, 8)), covs)
    write("buvar_2022_source_credibility", d, r("att", 5) + r("trust", 5) + r("exp", 5), list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
