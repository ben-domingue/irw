#!/usr/bin/env python3
# Source: https://aura.american.edu/articles/dataset/30167998
# DOI: 10.57912/30167998
# Paper: Klein, Cohen, Herr, Covington & Gunthert (2025), Sleep and affect in individuals with borderline personality disorder features: A daily diary study, American University.
# Data: SleepBPDPaper_2025.csv
# License: CC BY 4.0
# Codebook: none
# Both members of 83 cohabiting couples, 166 people, with a baseline survey and 21 daily reports
# (wave is the day). Baseline: PAI Borderline Features (24 items, 0-3), CES-D (0-3) and a 12-item
# neuroticism scale (1-5). Daily: 15 mood words, 1-5.
# Direction is as answered; the reversed copies in the file (PAIBOR_7R, NEON_1R and so on) are not
# used.
# CES-D items 4, 8, 12 and 16, the positively worded ones, are recorded on a different 1-5 coding
# that the deposit does not explain; they are not carried.
# Cells holding -9 or 1.5 are dropped. The sex codes have no labels and are not carried.
# Item text: not shipped -- the deposit has item numbers and short column names only.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "klein_2025_bpd_features")
FILES = {
    "SleepBPDPaper_2025.csv": ("https://api.figshare.com/v2/file/download/58101685",
        "c20dbba56c41e5b579686c55706ae5f5193e72eaae1ae619c6c8dd3d6fac9330"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as fh:
            fh.write(r.read())
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs):
    """Melt `items` ({source column: item code}) and write one IRW table."""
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
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("SleepBPDPaper_2025.csv"))
    assert d.shape == (3486, 148) and d["ID"].nunique() == 166
    d["id"] = d["ID"].rank(method="dense").astype(int)
    d["cov_age"] = d["Age"]
    base = d.drop_duplicates("id").copy()
    pai = [f"PAIBOR_{i}" for i in range(1, 25)]
    cesd = [f"CESD_{i}" for i in range(1, 21) if i not in (4, 8, 12, 16)]
    neo = [f"NEON_{i}" for i in range(1, 13)]
    assert (d.groupby("id")[pai + cesd + neo].nunique() <= 1).all().all()
    write("klein_2025_bpd_features", base, {c: c for c in pai}, [0, 1, 2, 3], ["cov_age"])
    write("klein_2025_cesd", base, {c: c for c in cesd}, [0, 1, 2, 3], ["cov_age"])
    write("klein_2025_neuroticism", base, {c: c for c in neo}, [1, 2, 3, 4, 5], ["cov_age"])
    mood = ["Sonedge", "Suneasy", "Snervous", "Sanxious", "Ssad", "Shopeles", "Sdiscrgd", "Swrthles", "Sangry", "Speeved", "Sannoyed", "Sresent", "Sfatigue", "Swornout", "Sexhaust"]
    d["wave"] = d["StudyDay"]
    write("klein_2025_daily_mood", d, {m + ".1": m for m in mood}, [1, 2, 3, 4, 5], ["wave", "cov_age"])


if __name__ == "__main__":
    main()
