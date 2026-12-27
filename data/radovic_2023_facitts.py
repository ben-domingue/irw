#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0294339
# DOI: 10.1371/journal.pone.0294339
# Radovic, I., Krdzic, I., Jovanovic, A., Vukasinovic, D., Soldatovic, I., Petrovic, M., Tomic, A., Jesic-Petrovic, T., Matejic, A., Salovic, B., & Jelena, I. Z. (2023). Transcultural adaptation and validation of the Serbian version of Functional Assessment of Chronic Illness Therapy—Treatment Satisfaction—Patient Satisfaction (FACIT-TS-PS) questionnaire. PLOS ONE, 18(11), e0294339. https://doi.org/10.1371/journal.pone.0294339
# Data: journal.pone.0294339.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 154 patients with cancer of the digestive organs, 30 of them asked again (wave 2). The 26 items with the same four answers are used, 0 (no, not at all) to 3 (yes, and as much as I wanted); the last three have other answers.
# Item text: not shipped -- a published questionnaire (FACIT-TS-PS); the file has item codes only.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "radovic_2023_facitts")
FILES = {
    'journal.pone.0294339.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0294339.s001',
        '4e48a65380ee7544ba7cb968fc6943f21cc0a292ec91e50174bf4f73059cb68d'),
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


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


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
    d = pd.read_excel(raw('journal.pone.0294339.s001.xlsx'))
    assert len(d) == 184
    d["id"] = d["Patient_No"].astype(int)
    d["wave"] = d["test"].map({"test": 1, "retest": 2})
    assert d["id"].nunique() == 154
    d["cov_sex"] = d["Gender"]
    d["cov_age"] = d["Age"]
    m = {"no, not at all": 0, "yes, but not as much as i wanted": 1, "yes, almost as much as i wanted": 2, "yes, and as much as i wanted": 3}
    items = [c for c in d.columns if re.fullmatch(r"TS\d+", c) and c not in ("TS38", "TS39", "TS40")]
    assert len(items) == 26
    for c in items:
        x = d[c].str.strip().str.lower().map(m)
        assert x.notna().sum() == d[c].notna().sum(), c
        d[c] = x
    write("radovic_2023_facitts", d, items, [0, 1, 2, 3], ["wave", "cov_sex", "cov_age"])


if __name__ == "__main__":
    main()
