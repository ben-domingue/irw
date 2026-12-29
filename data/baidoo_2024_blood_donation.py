#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0295600.s002
# DOI: 10.1371/journal.pone.0295600.s002
# Baidoo, B., Ankomah, E., Alhassan, M., Benya, G., Obike, E., Benfo, A., Boachie, J., & Adu, P. (2024). Questionnaire data [Data set]. PLOS ONE. https://doi.org/10.1371/journal.pone.0295600.s002
# Data: S2.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the headings give the wording
# 382 university students in Ghana answered in words, given here as 1 (strongly disagree) to 5 (strongly agree). The second block, on the experience of the last donation, was answered by about half of the students. The item code is att_ or chal_ and the position in the block. Religion and free-typed answers are not used.
# Item text: shipped (the headings are the statements)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "baidoo_2024_blood_donation")
FILES = {
    'S2.xlsx': ('https://ndownloader.figshare.com/files/43928624',
        'cc13b1c27e32092c4e29c2f4992259cd3a9278350957d46ccacadff4632e0532'),
}

WORDS = {"": None, "strongly disagree": 1, "strongly disagre": 1, "disagree": 2, "neither disagree agree": 3, "neither agree disagree": 3, "neither disagree nor agree": 3, "neutral": 3, "agree": 4, "strongly agree": 5}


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
    d = pd.read_excel(raw("S2.xlsx"), header=None).iloc[3:].reset_index(drop=True)
    assert len(d) == 382
    d["id"] = range(1, 383)
    d["cov_age_group"] = d[1].map(lambda v: re.sub(r"[ ,]", "", str(v)))
    for i, name in ((2, "gender"), (3, "marital_status"), (4, "education"), (6, "college"), (8, "donated_before")):
        d["cov_" + name] = d[i].map(lambda v: str(v).strip().lower() if pd.notna(v) else None)
    d["cov_donated_before"] = d["cov_donated_before"].where(d["cov_donated_before"] != "none")
    covs = ["cov_age_group", "cov_gender", "cov_marital_status", "cov_education", "cov_college", "cov_donated_before"]
    clean = lambda v: re.sub(r"[^a-z ]", " ", str(v).lower()).split() if pd.notna(v) else None
    score = lambda w: None if not w else WORDS[" ".join(w)]
    for name, first in (("attitude", 16), ("challenges", 23)):
        items = {}
        for i in range(7):
            d[first + i] = d[first + i].map(lambda v: score(clean(v)))
            items[first + i] = f"{name[:3] if name == 'attitude' else 'chal'}_{i + 1}"
        write("baidoo_2024_blood_donation_" + name, d, items, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
