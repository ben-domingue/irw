#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0225240
# DOI: 10.1371/journal.pone.0225240
# Barzykowski, K., Majda, A., Szkup, M., & Przyłęcki, P. (2019). The Polish version of the Cultural Intelligence Scale: Assessment of its reliability and validity among healthcare professionals and medical faculty students [Data set]. PLOS ONE. https://doi.org/10.1371/journal.pone.0225240
# Data: S2.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 385 healthcare staff and students in Poland. The workbook has a font tag that openpyxl refuses; the script removes the tag in memory. The Cultural Intelligence Scale was answered twice (wave 1 and 2). Answers are as given, so scales with statements in both directions hold both. In the two attitude blocks yes is 1, no is 0 and do not know is missing.
# Item text: shipped for the marriage and refugees tables (headings, in English only). Not shipped for the published scales; the headings give only scale names and numbers
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import io
import os
import re
import sys
import urllib.request
import zipfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "barzykowski_2019_cqs")
FILES = {
    'S2.xlsx': ('https://ndownloader.figshare.com/files/19690607',
        '1d948a47499a6fa2b1c9a27733512070db29a4c94acab539f69be649ca68438e'),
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
    buf = io.BytesIO()
    with zipfile.ZipFile(raw("S2.xlsx")) as z, zipfile.ZipFile(buf, "w") as out:
        for n in z.namelist():
            out.writestr(n, re.sub(rb"<family [^>]*/>", b"", z.read(n)))
    d = pd.read_excel(buf)
    d = d[d["CCCI_1x_1"].notna() | d["CQS_1x_1"].notna()].reset_index(drop=True)
    print(len(d))
    d.columns = [" ".join(str(c).split()) for c in d.columns]
    d["id"] = range(1, len(d) + 1)
    d["cov_gender"] = d["Gender"].map({"Female": "female", "Male": "male", "k": "female", "m": "male"})
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce")
    d["cov_group"] = d["Group"]
    covs = ["cov_gender", "cov_age", "cov_group"]
    first = {"ESS": "Emphatic Sensitiveness Scale_(ESS)_1", "SNCCS": "The Need for Closure Scale_(SNCCS)_1", "KAS": "Social Desirability Scale_KAS_1", "IE": "Emotional Intelligence Scale_(IE)_1", "SES": "The Rosenberg Self-Esteem Scale_SES_1"}
    cols = list(d.columns)
    for name, code, k, allowed in (("ccci", "CCCI", 63, range(1, 7)), ("empathy", "ESS", 28, range(1, 6)), ("closure", "SNCCS", 15, range(1, 7)), ("ipip20", "IPIP_20_BFM", 20, range(1, 6)), ("desirability", "KAS", 29, range(2)),
                                   ("emotional_intelligence", "IE", 25, range(1, 6)), ("self_esteem", "SES", 10, range(1, 5)), ("ipip50", "IPIP_50_BFM", 50, range(1, 6))):
        at = cols.index(first.get(code, code + ("_1x" if code == "CCCI" else "") + "_1"))
        items = {c: f"{code}_{i + 1}" for i, c in enumerate(cols[at:at + k])}
        assert all(c.endswith(f"_{i + 1}") for i, c in enumerate(items)), name
        write("barzykowski_2019_" + name, d, items, list(allowed), covs)
    cqs = [f"CQS_{i}" for i in range(1, 21)]
    parts = [d[["id"] + covs].assign(wave=w, **{c: d[c.replace("_", f"_{w}x_")] for c in cqs}) for w in (1, 2)]
    write("barzykowski_2019_cqs", pd.concat(parts, ignore_index=True), cqs, list(range(1, 8)), ["wave"] + covs)
    answer = lambda v: {"yes": 1, "no": 0}.get(str(v).strip().lower())
    for name, start in (("marriage", "Would you be willing to marry: "), ("refugees", "")):
        block = [c for c in cols if (c.startswith(start) if start else c.startswith(("Should refugees", "Granting free")))]
        items = {}
        for i, c in enumerate(block):
            d[c] = d[c].map(answer)
            items[c] = f"{name}_{i + 1}"
        write("barzykowski_2019_" + name, d, items, [0, 1], covs)


if __name__ == "__main__":
    main()
