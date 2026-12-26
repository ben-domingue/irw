#!/usr/bin/env python3
# Source: https://doi.org/10.1098/rsos.160991
# DOI: 10.6084/m9.figshare.4810993.v2
# Foulkes, L., Neumann, C. S., Roberts, R., McCrory, E., & Viding, E. (2017). Social Reward Questionnaire—Adolescent Version and its association with callous–unemotional traits. Royal Society Open Science, 4(4). https://doi.org/10.1098/rsos.160991
# Data: rsos160991_si_002.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 568 pupils aged 11 to 16 in two UK schools. Three scales as answered: Social Reward Questionnaire, Adolescent Version (20 items, 1-7),
# Ten Item Personality Inventory (1-7), callous-unemotional subscale of the Antisocial Process Screening Device (6 items, 1-3).
# The file's reversed copies (_R) and subscale means are left out.
# Item text: TIPI shipped, the originator's free form by item number. SRQ-A not shipped -- labels are item numbers and the article prints a few examples
# only. CU items not shipped -- item numbers only; from the APSD, a commercial test.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "foulkes_2017_adolescents_battery")
FILES = {
    'rsos160991_si_002.sav': ('https://ndownloader.figshare.com/files/7959505',
        'd4c91e30d5be4b689c75bcf88895caf54d776a71830516de61310203316baece'),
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
    import pyreadstat
    d, _ = pyreadstat.read_sav(raw("rsos160991_si_002.sav"))
    assert len(d) == 568 and d["ID"].is_unique
    d = d.copy()
    d["id"] = range(1, 569)
    d["cov_age"] = d["Age"]
    d["cov_gender"] = d["Gender"].astype(str).str[0].map({"0": "male", "1": "female"})
    d["cluster_id"] = d["School"].astype(int)
    covs = ["cluster_id", "cov_age", "cov_gender"]
    write("foulkes_2017_srqa", d, [f"SRQA{i}" for i in range(1, 21)], list(range(1, 8)), covs)
    write("foulkes_2017_tipi", d, [f"TIPI{i}" for i in range(1, 11)], list(range(1, 8)), covs)
    write("foulkes_2017_apsd_cu", d, [f"CU{i}" for i in range(1, 7)], [1, 2, 3], covs)


if __name__ == "__main__":
    main()
