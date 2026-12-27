#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/6BM5K
# DOI: 10.17605/OSF.IO/6BM5K (paper 10.1371/journal.pone.0259928)
# Frank, D.-A., Elbaek, C. T., Børsting, C. K., Mitkidis, P., Otterbring, T., & Borau, S. (2020). Drivers and Social Implications of Artificial Intelligence Adoption in Healthcare during the COVID-19 Pandemic [Data set]. OSF. https://doi.org/10.17605/OSF.IO/6BM5K
# Data: denmark.csv, france.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# The same survey in Denmark and France (cov_country). physical_contact is not used: its scale differs between the two files. The four ratings of AI and human doctors are not used: the French file stores them with other codes.
# Item text: not shipped -- the files have item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "frank_2020_covid_ai")
FILES = {
    'denmark.csv': ('https://osf.io/download/jd283/',
        'bf9c9436df1a6566d266c8cda6c1080481b6031600bb2dbe8fc76fa87a754da8'),
    'france.csv': ('https://osf.io/download/wap82/',
        '70d89019b49ecbde560d569bd94ee1af3c564fea5675c3bc791f5fca4d33b1e5'),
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
    a, b = pd.read_csv(raw("denmark.csv")), pd.read_csv(raw("france.csv"))
    a["cov_country"], b["cov_country"] = "Denmark", "France"
    d = pd.concat([a, b], ignore_index=True)
    d["id"] = range(1, len(d) + 1)
    d["cov_sex_code"], d["cov_age"] = d["sex"], d["age"]
    covs = ["cov_country", "cov_sex_code", "cov_age"]
    r = list(range(11))
    for table, p, n in (("physical_hygiene", "physical_hygiene", 5), ("policy_support", "policy_support", 5), ("collective_narcissism", "collective_narcis", 3), ("conspiracy_beliefs", "conspiracy_theories", 4), ("open_mindedness", "open_mindness", 6), ("morality_as_cooperation", "morality_as_cooperat", 7),
                        ("social_belonging", "social_belonging", 4), ("self_control", "trait_self_control", 4), ("narcissism", "narcissism", 6), ("moral_identity", "moral_identity", 10)):
        write("frank_2020_" + table, d, [f"{p}_{i}" for i in range(1, n + 1)], r, covs)
    write("frank_2020_green_behavior", d, [f"green_behavior_{i}" for i in (1, 2, 3)], [1, 2, 3, 4, 5, 6, 7], covs)


if __name__ == "__main__":
    main()
