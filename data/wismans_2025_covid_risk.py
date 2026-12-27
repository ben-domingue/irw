#!/usr/bin/env python3
# Source: https://doi.org/10.34894/YTLSCC
# DOI: 10.34894/YTLSCC
# Wismans, A. B., van der Zwan, P., Wennberg, K., Franken, I., Mukerjee, J., & Baptista, R. (2025). Face mask use during the COVID-19 pandemic: how risk perception, experience with COVID-19, and attitude towards government interact with country-wide policy stringency [Data set]. DataverseNL. https://doi.org/10.34894/YTLSCC
# Data: Data_EURICSS_Face_masks.csv
# License: CC BY 4.0 (CC BY 4.0 on the DataverseNL record)
# Codebook: none
# University students in ten countries, 7,403 rows, during the COVID-19 pandemic. Perceived risk of infection and of hospital treatment, for oneself and for others (4 items, 1-7).
# Item text: not shipped; the file has column names only.
# PII: the survey response code is replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wismans_2025_covid_risk")
FILES = {
    "Data_EURICSS_Face_masks.csv": ("https://dataverse.nl/api/access/datafile/512656?format=original",
        "b592a05a73d30d04ea3147d1448022a2a7db88666377d18c48e992c278edcfa3"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("Data_EURICSS_Face_masks.csv"), low_memory=False)
    assert len(d) == 7403 and d["ResponseId"].is_unique
    d["id"] = range(1, 7404)
    age = pd.to_numeric(d["Age"], errors="coerce")
    d["cov_age"] = age.where(age.between(15, 99))
    g = pd.to_numeric(d["Gender_binary"], errors="coerce")
    d["cov_gender_binary"], d["cov_country"], d["cov_language"] = g.where(g < 2), d["CountryCode"], d["UserLanguage"]
    write("wismans_2025_covid_risk", d, ["Perrisk_self_infection", "Perrisk_self_hospital", "Perrisk_others_infection", "Perrisk_others_hospital"], [1, 2, 3, 4, 5, 6, 7], ["cov_age", "cov_gender_binary", "cov_country", "cov_language"])


if __name__ == "__main__":
    main()
