#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.33295899
# DOI: 10.6084/m9.figshare.33295899
# Mamcarz, P., & Kolanska-Stronka, M. (2026). Self-congruence, AI self-efficacy and students' attitudes toward artificial intelligence. figshare.
# Data: Study1_data.sav, Study2_data.sav
# License: CC BY 4.0 (figshare's DataCite record for the DOI)
# Codebook: Codebook.xlsx in the deposit
# Polish university students, 478 people; wave 2 is the three-month follow-up of those the deposit links to Study 1.
#   ai_self_efficacy   aise_01-22, AI Self-Efficacy Scale, 1-7
#   self_congruence    sc_actual_1-3 and sc_ideal_1-3, actual and ideal self-congruence with AI, 1-5
#   ai_attitude        attitude_1-4, AI Attitude Scale (AIAS-4), 1-5
# Follow-up records without a link to Study 1 are left out, because they cannot be told apart from people already in wave 1.
# Item text: not shipped -- labels are positional ("AISES item 1"); published third-party scales.
# PII: none; participant identifiers are the deposit's anonymous codes and are replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mamcarz_2026_ai_self_efficacy")
FILES = {
    "Study1_data.sav": ("https://ndownloader.figshare.com/files/67695786",
        "8ca7c8bb859041a20c7caa141012ef2c1c6190f9cd4c143e03d12d560888e40d"),
    "Study2_data.sav": ("https://ndownloader.figshare.com/files/67695789",
        "bc9c696d8ec872fbf49fa0eae359bc4741ca63b52ae4dad86dd14a15fedee080"),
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
    a, _ = pyreadstat.read_sav(raw("Study1_data.sav"))
    b, _ = pyreadstat.read_sav(raw("Study2_data.sav"))
    assert len(a) == 478 and a["participant_id"].is_unique
    blocks = [("ai_self_efficacy", [f"aise_{i:02d}" for i in range(1, 23)], 7),
              ("self_congruence", [f"sc_{s}_{i}" for s in ("actual", "ideal") for i in range(1, 4)], 5),
              ("ai_attitude", [f"attitude_{i}" for i in range(1, 5)], 5)]
    cols = [c for _, block, _ in blocks for c in block]
    a["id"] = range(1, len(a) + 1)
    a["cov_age"] = a["age"].astype("Int64")
    a["cov_gender"] = a["gender"].map({1: "woman", 2: "man"})
    a["cov_study_year"] = a["study_year"].astype("Int64")
    a["wave"] = 1
    assert not repeated(a, cols).any()
    b = b[b["study1_id"].isin(a["participant_id"])]
    assert b["study1_id"].is_unique
    who = a[["participant_id", "id", "cov_age", "cov_gender", "cov_study_year"]]
    b = b[["study1_id"] + [c + "_t2" for c in cols]].rename(columns={c + "_t2": c for c in cols})
    b = b.merge(who, left_on="study1_id", right_on="participant_id")
    b["wave"] = 2
    print("follow-up linked", len(b))
    keep = ["id", "wave", "cov_age", "cov_gender", "cov_study_year"] + cols
    d = pd.concat([a[keep], b[keep]], ignore_index=True)
    for table, block, top in blocks:
        write("mamcarz_2026_" + table, d, block, list(range(1, top + 1)), ["wave", "cov_age", "cov_gender", "cov_study_year"])


if __name__ == "__main__":
    main()
