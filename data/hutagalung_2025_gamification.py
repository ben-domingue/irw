#!/usr/bin/env python3
# Source: https://zenodo.org/records/17113429
# DOI: 10.5281/zenodo.17113429
# Hutagalung, Y. P., & Mohammad, F. (2025). THE EFFECT OF GAMIFICATION FEATURES IN INCREASING USER INTERACTION ON ONLINE SHOPPING APPLICATIONS [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17113429
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the headings give the wording in Indonesian and English
# 204 users of online shopping applications in Indonesia. The item code is q and the number at the start of the heading. The blocks of five are named after what their statements ask; the file has no names for them.
# Item text: shipped (the headings are the statements, Indonesian and English)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hutagalung_2025_gamification")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/17113429/files/Copy%20of%20Kuesioner%20(Jawaban).xlsx/content',
        '401def9bc4afb0e295d83731bc489d18ce0173da4ef575c4fb0d4856872f5edc'),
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
    d = pd.read_excel(raw("data.xlsx"))
    assert len(d) == 204
    d["id"] = range(1, 205)
    q = {int(re.match(r"\s*(\d+)\.", str(c))[1]): c for c in d.columns if re.match(r"\s*\d+\.", str(c))}
    assert sorted(q) == list(range(1, 36))
    low = {str(c).strip().lower(): c for c in d.columns}
    for name, key in (("gender", "kelamin"), ("age_group", "umur"), ("occupation", "pekerjaan")):
        col = [c for k, c in low.items() if key in k and c not in q.values()]
        assert len(col) == 1, (name, col)
        d["cov_" + name] = d[col[0]].astype(str).str.strip()
    covs = ["cov_gender", "cov_age_group", "cov_occupation"]
    for b, name in enumerate(("features", "flow", "ease_of_use", "enjoyment", "usefulness", "attitude", "intention")):
        write("hutagalung_2025_gamification_" + name, d, {q[i]: f"q{i}" for i in range(5 * b + 1, 5 * b + 6)}, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
