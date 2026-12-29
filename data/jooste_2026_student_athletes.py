#!/usr/bin/env python3
# Source: https://zenodo.org/records/21476694
# DOI: 10.5281/zenodo.21476694
# Jooste, J., & Kruger, A. (2026). Buffering Psychological Distress in Student-Athletes [Data set]. Zenodo.
# Data: Coping skills as buffer_Data.sav
# License: CC BY 4.0 (Zenodo record)
# Codebook: none; the .sav value labels document the codes
# Student-athletes, 200 people.
#   dass21      DASS_1-21, Depression Anxiety Stress Scales, 0 never to 3 almost always
#   rumination  WWRUM_1-15, Work-Related Rumination Questionnaire adapted to sport, 1 very seldom/never to 5
# Left out: the coping skills (ACSI-28) and neuroticism (NEO) items, which were reverse-coded before deposit without saying which;
#   the short sleep, alcohol and eating blocks; the sport played.
# Item text: not shipped -- no item wording in the file.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "jooste_2026_student_athletes")
FILES = {
    "coping_skills_buffer.sav": ("https://zenodo.org/api/records/21476694/files/Coping%20skills%20as%20buffer_Data.sav/content",
        "bd24a967fc6f5879022e115bb75d2212eb3438c64591d5cc14935f695db80596"),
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
    d, _ = pyreadstat.read_sav(raw("coping_skills_buffer.sav"))
    assert len(d) == 200, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"].astype("Int64")
    d["cov_gender"] = d["Gender"].map({1: "male", 2: "female"})
    d["cov_sport_type"] = d["Team_Individual"].map({1: "individual", 2: "team"})
    covs = ["cov_age", "cov_gender", "cov_sport_type"]
    dass, wwr = [f"DASS_{i}" for i in range(1, 22)], [f"WWRUM_{i}" for i in range(1, 16)]
    assert not repeated(d, dass + wwr).any()
    write("jooste_2026_dass21", d, dass, [0, 1, 2, 3], covs)
    write("jooste_2026_rumination", d, wwr, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
