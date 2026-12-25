#!/usr/bin/env python3
# Source: https://zenodo.org/records/24476548
# DOI: 10.5281/zenodo.24476548
# Leblond, L., Wang, Y., Malcos, J. L., & Sperling, R. A. (2026). Using Digital Prompts to Support Physics Students Self-Regulated Learning [Data set]. Zenodo.
# Data: StSRL_Physics.csv
# License: CC BY 4.0 (Zenodo record)
# Codebook: README.md in the deposit
# US undergraduates in a physics course, spring 2023 (usual course, columns ending .x) and spring 2024 (with digital prompts,
#   columns ending .y); each student is in one semester. wave 1 is the survey before the course, wave 2 after it.
#   self_efficacy   PHYS_SE_1-13, self-efficacy for strategic learning, 1-11
#   metacognition   Short_MAI_1-19, shortened Metacognitive Awareness Inventory, 1-5
# treat is 1 for the 2024 semester. The semesters are not randomized groups.
# Item text: not shipped -- no item wording in the deposit.
# PII: none; the student code is replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "leblond_2026_physics_learning")
FILES = {
    "StSRL_Physics.csv": ("https://zenodo.org/api/records/24476548/files/StSRL_Physics.csv/content",
        "611542565143790b6653f4cf8ed989d8137dbdf3b2aad904ec9ab3d73a22ddea"),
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
    d = pd.read_csv(raw("StSRL_Physics.csv"))
    assert len(d) == 952, d.shape
    d["id"] = range(1, len(d) + 1)
    se, mai = [f"PHYS_SE_{i}" for i in range(1, 14)], [f"Short_MAI_{i}" for i in range(1, 20)]
    parts = []
    for code, sem, year, treat in ((".x", "SP23", 2023, 0), (".y", "SP24", 2024, 1)):
        who = d[d["Student_id"].str.startswith(sem)]
        for wave, mid in ((1, ""), (2, "_post")):
            p = who[[c + mid + code for c in se + mai]].copy()
            p.columns = se + mai
            p["id"], p["wave"], p["treat"] = who["id"], wave, treat
            p["cov_semester"] = f"spring {year}"
            p["cov_gender"] = who["Gender" + code].fillna(who["Gender_post" + code])
            p["cov_age_group"] = who["Age" + code].fillna(who["Age_post" + code])
            parts.append(p)
        other = ".y" if code == ".x" else ".x"
        assert who[[c + other for c in se + mai]].isna().all().all()
    x = pd.concat(parts, ignore_index=True)
    covs = ["wave", "treat", "cov_semester", "cov_gender", "cov_age_group"]
    x["cov_repeated_row"] = repeated(x, se + mai)
    if x["cov_repeated_row"].any():
        print("repeated rows", int(x["cov_repeated_row"].sum()))
        covs.append("cov_repeated_row")
    write("leblond_2026_self_efficacy", x, se, list(range(1, 12)), covs)
    write("leblond_2026_metacognition", x, mai, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
