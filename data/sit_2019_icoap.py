#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.30r34f7
# DOI: 10.5061/dryad.30r34f7
# Sit, R. W. S., Chan, D. C. C., Wong, W., Yip, B. H. K., Chow, L. L. Y., & Wong, S. (2019). Data from: Translation, cross-cultural adaptation and validation of the traditional Chinese intermittent and constant osteoarthritis pain (ICOAP) questionnaire for knee osteoarthritis [Data set]. Dryad. https://doi.org/10.5061/dryad.30r34f7
# Data: data.sav
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# 110 patients with knee osteoarthritis in Hong Kong, seen twice (wave 1 and 2). The SF-12 items have two, three, five or six answers.
# Item text: not shipped -- no wording in the file; ICOAP and SF-12 are published scales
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "sit_2019_icoap")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/4967685/files/ICOAP.sav/content',
        'f40582835feb480d4c7af58e0e89a049eb13ad5307871f45d0a894ea8c09f831'),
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
    d = pd.read_spss(raw("data.sav"), convert_categoricals=False)
    assert len(d) == 110
    d["id"] = range(1, 111)
    d["cov_age_group"] = d["Age_Group"].map({1: "50-59", 2: "60-69", 3: "70-78"})
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female"})
    covs = ["wave", "cov_age_group", "cov_gender"]
    for name, cols, allowed in (("icoap", [f"ICOAP_{i}_S" for i in range(1, 12)], [0, 1, 2, 3, 4]),
                                ("sf12", ["SF12_" + x for x in "1 2a 2b 3a 3b 4a 4b 5 6a 6b 6c 7".split()], [1, 2, 3, 4, 5, 6])):
        parts = [d[["id"] + covs[1:]].assign(wave=w, **{c: d[f"v{w}_{c}"] for c in cols}) for w in (1, 2)]
        write("sit_2019_" + name, pd.concat(parts, ignore_index=True), cols, allowed, covs)


if __name__ == "__main__":
    main()
