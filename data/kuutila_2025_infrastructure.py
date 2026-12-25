#!/usr/bin/env python3
# Source: https://zenodo.org/records/15962431
# DOI: 10.5281/zenodo.15962431
# Paper: Kuutila et al. (2025), Replication package for the Software Infrastructure Attitude Scale, Zenodo.
# Data: data_scale.csv
# License: CC BY 4.0
# Codebook: https://zenodo.org/api/records/15962431/files/Readme.txt/content
# Software professionals answering in several languages, 182 people who agreed to share their
# data. Software Infrastructure Attitude Scale (technical and sociotechnical, 10 items each, 1-5),
# job autonomy (3, 1-7), job feedback (3, 1-7) and job satisfaction (5, 1-7).
# Direction is as answered. The deposit's analysis script reverses jobsatisfaction3 and 5,
# techinfrastructure1, 2, 3, 6 and 10, and sociotechinfrastructure1, 3, 4, 8 and 10.
# Item text: not shipped -- the deposit lists the candidate items by pool number, with no key to the final item numbers.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kuutila_2025_infrastructure")
FILES = {
    "data_scale.csv": ("https://zenodo.org/api/records/15962431/files/data_scale.csv/content",
        "76826c775a18378bdd15cfe745ad4fcb104b6b423c14e498d6b753724dc2607e"),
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
    d = pd.read_csv(raw("data_scale.csv"))
    assert d.shape == (182, 36), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_language"] = d["LanguageCode"]
    d["cov_gender"] = d["genderidentified"]
    d["cov_age_group"] = d["age_group"]
    covs = ["cov_language", "cov_gender", "cov_age_group"]
    for table, p, n, top in [("technical_infrastructure", "techinfrastructure", 10, 5), ("sociotech_infrastructure", "sociotechinfrastructure", 10, 5), ("job_autonomy", "autonomy", 3, 7), ("job_feedback", "feedback", 3, 7), ("job_satisfaction", "jobsatisfaction", 5, 7)]:
        write("kuutila_2025_" + table, d, {f"{p}{i}": f"{p}{i}" for i in range(1, n + 1)}, list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
