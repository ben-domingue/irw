#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.0cfxpnw4c
# DOI: 10.5061/dryad.0cfxpnw4c
# Ridenhour, B., Sarathchandra, D., Seamon, E., Brown, H., Leung, F.-Y., Johnson-Leon, M., Megheib, M., Miller, C., & Johnson-Leung, J. (2022). Survey of risk perception, trust, and behavioral intention during the COVID-19 pandemic [Data set]. Dryad. https://doi.org/10.5061/dryad.0cfxpnw4c
# Data: data.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: README.txt of the deposit (the whole questionnaire)
# 1,034 residents of Idaho, Texas and Vermont. Yes/no questions: 1 yes, 0 no (the file has 2 for no). Social influence: 1 would act even if nobody else does, up to 5 only if everybody does, 6 would not even then. Each person got one of the three scenarios (QSI1, QSI2, QSI3). Counties, case counts and single questions are not used.
# Item text: shipped (questionnaire in the README)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ridenhour_2022_covid_rural_states")
FILES = {
    'data.csv': ('https://datadryad.org/api/v2/files/1535124/download',
        '0a30dc134dab6808ec9257890db8d68ae239b31be6203d83e7a0e92834384fa7'),
}


def raw(name):
    """Download once (Dryad needs an API token in DRYAD_TOKEN), check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0", "Authorization": "Bearer " + os.environ["DRYAD_TOKEN"]})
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
    d = pd.read_csv(raw("data.csv"), encoding="latin1")
    assert len(d) == 1034
    d["id"] = range(1, 1035)
    d["cov_state"] = d["RegionAbbr"]
    d["cov_area"] = d["Urb_Rur"].map({"U": "urban", "R": "rural"})
    d["cov_age65plus"] = d["age65plusbool"].astype("Int64")
    d["cov_female"] = d["femalebool"].astype("Int64")
    d["cov_political_view"] = d["polVec"]
    covs = ["cov_state", "cov_area", "cov_age65plus", "cov_female", "cov_political_view"]
    q = lambda k, n: [f"Q{k}_{i}" for i in range(1, n + 1)]
    yes = q(5, 8) + q(6, 8) + q(7, 8) + q(8, 8) + q(19, 5)
    d[yes] = d[yes].replace({2: 0})
    P = "ridenhour_2022_covid_"
    write(P + "worry", d, q(2, 3), [1, 2, 3, 4], covs)
    write(P + "threat", d, q(3, 7), [1, 2, 3], covs)
    write(P + "activities_before", d, q(4, 7), [1, 2, 3, 4], covs)
    write(P + "activities_now", d, q(5, 8), [0, 1], covs)
    write(P + "activities_comfort", d, q(6, 8) + q(7, 8) + q(8, 8), [0, 1], covs)
    write(P + "social_influence", d, [f"QSI{s}__{i}" for s in (1, 2, 3) for i in (9, 10, 11)], [1, 2, 3, 4, 5, 6], covs)
    write(P + "symptom_response", d, q(19, 5), [0, 1], covs)
    write(P + "contact_tracing", d, q(21, 4), [1, 2, 3, 4], covs)
    write(P + "informed", d, q(24, 4), [1, 2, 3], covs)
    write(P + "trust_sources", d, q(26, 9), [1, 2, 3, 4], covs)
    write(P + "media_use", d, q(27, 7), [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
