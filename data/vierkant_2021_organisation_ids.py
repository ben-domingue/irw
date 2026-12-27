#!/usr/bin/env python3
# Source: https://zenodo.org/records/5467980
# DOI: 10.5281/zenodo.5467980
# Vierkant, P. (2021). Forschungsdaten und Fragebogen zur "Umfrage zum Bedarf und Nutzung von Organisations-IDs an Hochschulen und außeruniversitären Forschungseinrichtungen in Deutschland" [Data set]. Zenodo. https://doi.org/10.5281/zenodo.5467980
# Data: data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the headings give question, code and option
# 183 staff members of universities and research institutes in Germany, one per answer, most from libraries. Answers of yes and no are 1 and 0; the option none of these is left out. In the block on use, people saw the identifiers they know; 1 not used and no plans, 2 planned, 3 in use; not sure is missing. Free-typed answers are not used.
# Item text: shipped (headings; German, English by IRW)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vierkant_2021_organisation_ids")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/5467980/files/final_results_2021-09-06-2.csv/content',
        'de3c28326a1d58e8ceddcff22beddd604b7e80688d5b1d5e0c135c8cec561e68'),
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
    d = pd.read_csv(raw("data.csv"), sep=None, engine="python")
    assert len(d) == 183
    d["id"] = range(1, 184)
    code = {c: re.match(r"([A-Za-z]+)\[(SQ\d+)\]", c) for c in d.columns}
    d["cov_institution"] = d[[c for c in d.columns if c.startswith("Institution.")][0]]
    d["cov_role"] = d[[c for c in d.columns if c.startswith("Funktion.")][0]]
    covs = ["cov_institution", "cov_role"]
    use = {"nutzen wir nicht, und planen wir nicht zu nutzen": 1, "nutzen wir nicht, aber planen wir zu nutzen": 2, "nutzen wir bereits": 3}
    for name, stem, words in (("perceived", "Wahrnehmung", {"Ja": 1, "Nein": 0}), ("known", "Kenntnis", {"Ja": 1, "Nein": 0}), ("used", "BisherigeNutzung", use)):
        items = {c: f"{stem}_{m[2]}" for c, m in code.items() if m and m[1] == stem and not c.rstrip().endswith("[Keine]")}
        for c in items:
            d[c] = d[c].map(words)
        write("vierkant_2021_org_ids_" + name, d, items, sorted(words.values()), covs)


if __name__ == "__main__":
    main()
