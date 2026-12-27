#!/usr/bin/env python3
# Source: https://doi.org/10.7717/peerj.16174
# DOI: 10.7717/peerj.16174
# Shi, G., Liang, C., Zang, W., Bao, R., Yan, J., Yan, J., Zhou, L., & Wang, L. (2023). 24-hour movement behaviours and self-rated health in Chinese adolescents: a questionnaire-based survey in Eastern China [Data set]. PeerJ. https://doi.org/10.7717/peerj.16174
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: variable and value labels of the data file
# 2,407 pupils in eastern China. Self-rated health and fitness: 1 very poor to 5 very good. Screen time: 1 none to 9 seven hours or more a day. The homework question of the weekend is damaged in the file (times instead of codes) and left out; school and class are not kept.
# Item text: not shipped -- the variable labels name the topic of each question only; the answers are in the value labels
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import io
import os
import sys
import urllib.request
import zipfile

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "shi_2023_adolescent_fitness")
FILES = {
    'data.sav': ('https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10576499/supplementaryFiles#peerj-11-16174-s001.sav',
        '035592621d044239078e87dd0f4224be0c11885eb7d11d91a249ce7f1942538e'),
}

def sav(path):
    x, m = pyreadstat.read_sav(path)
    return x, m.variable_value_labels


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        url, member = url.split("#")
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = zipfile.ZipFile(io.BytesIO(r.read())).read(member)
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
    d, lab = sav(raw("data.sav"))
    assert len(d) == 2407
    d["id"] = range(1, 2408)
    d["cov_age"] = d["Q1.6"].astype("Int64")
    d["cov_grade"] = d["Q1.3"].astype("Int64")
    d["cov_gender"] = d["Q1.4"].map(lab["Q1.4"])
    covs = ["cov_age", "cov_grade", "cov_gender"]
    write("shi_2023_self_rated_fitness", d, [f"Q4.{i}" for i in range(1, 6)], [1, 2, 3, 4, 5], covs)
    write("shi_2023_screen_time", d, [f"Q5.{i}" for i in (1, 2, 3, 5, 6, 7)], list(range(1, 10)), covs)


if __name__ == "__main__":
    main()
