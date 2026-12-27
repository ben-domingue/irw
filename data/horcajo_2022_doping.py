#!/usr/bin/env python3
# Source: https://doi.org/10.21950/9SX6GY
# DOI: 10.21950/9SX6GY
# Horcajo, J., & Mateos, R. (2022). The relationship between attitudes towards doping and behavioural intentions to dope: The role of attitude certainty [Data set]. e-cienciaDatos. https://doi.org/10.21950/9SX6GY
# Data: attitude_certainty_and_doping.sav
# License: CC BY 4.0 (CC BY 4.0 on the e-cienciaDatos record)
# Codebook: readme.txt
# Athletes, 166 people. Attitude toward doping (Performance Enhancement Attitude Scale, 17 items, 1-6), certainty of that attitude, intention to dope, attitude toward legalising doping, its certainty, and support for legalisation (all 1-9).
# Item text: not shipped; the variable labels are positional.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "horcajo_2022_doping")
FILES = {
    "attitude_certainty_and_doping.sav": ("https://edatos.consorciomadrono.es/api/access/datafile/10157?format=original",
        "b238770b794c3921ec5a1b46b01dc489cbbe483c4f0f7934a6b2640897f5566b"),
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
    d = pd.read_spss(raw("attitude_certainty_and_doping.sav"), convert_categoricals=False)
    assert len(d) == 166
    d["id"] = range(1, 167)
    d["cov_age"], d["cov_sex"] = d[next(c for c in d.columns if c.lower() in ("age", "edad"))], d[next(c for c in d.columns if c.lower() in ("sex", "sexo", "gender"))]
    covs = ["cov_age", "cov_sex"]
    nine = list(range(1, 10))
    write("horcajo_2022_peas", d, [f"peas{i}" for i in range(1, 18)], [1, 2, 3, 4, 5, 6], covs)
    write("horcajo_2022_doping_certainty", d, [f"certdop{i}" for i in range(1, 4)], nine, covs)
    write("horcajo_2022_doping_intention", d, [f"BID{i}" for i in range(1, 4)], nine, covs)
    write("horcajo_2022_legalize_attitude", d, [f"attleg{i}" for i in range(1, 9)], nine, covs)
    write("horcajo_2022_legalize_certainty", d, [f"certleg{i}" for i in range(1, 4)], nine, covs)
    write("horcajo_2022_legalize_intention", d, [f"BIL{i}" for i in range(1, 7)], nine, covs)


if __name__ == "__main__":
    main()
