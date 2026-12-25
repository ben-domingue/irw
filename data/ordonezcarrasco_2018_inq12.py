#!/usr/bin/env python3
# Source: https://zenodo.org/records/14634429
# DOI: 10.6018/analesps.34.2.293101
# Paper: Ordoñez-Carrasco, Salgueiro, Sayans-Jiménez, Blanc-Molina, García-Leiva, Calandre & Rojas (2018), Anales de Psicología 34(2), 274-282.
# Data: INQ12.sav
# License: CC BY 4.0
# Codebook: none
# Spanish 12-item Interpersonal Needs Questionnaire, 1 (not true for me) to 7 (very true for me),
# 359 fibromyalgia patients and 99 controls. A items: perceived burdensomeness; B items: thwarted
# belongingness.
# Direction: items whose code ends in i are already reverse-scored in the file; each correlates
# positively with the rest of its subscale.
# cov_repeated_row marks 4 rows that equal an earlier row in every column.
# Item text: not shipped -- item labels are positional ("Item 1 INQ A"); value labels hold the seven answer options.
# PII: no names, contact details, dates or locations in the file.
# id is the row position in the source file; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ordonezcarrasco_2018_inq12")
FILES = {
    "INQ12.sav": ("https://zenodo.org/api/records/14634429/files/Psychometric%20properties%20of%20the%20Spanish%20version%20of%20the%2012-item%20Interpersonal%20Needs%20Questionnaire%20in%20fibromyalgia%20syndrome%20patients.sav/content",
        "cfd187480aec15ad0645802b442e8965ced123d241a032011bea5ce671a91b7e"),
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
    d, m = pyreadstat.read_sav(raw("INQ12.sav"))
    assert d.shape == (458, 25), d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Edad"]
    d["cov_gender"] = d["Sexo"].map({1: "female", 2: "male"})
    d["cov_group"] = d["Grupo"].map({1: "fibromyalgia", 3: "control"})
    d["cov_repeated_row"] = d[list(m.column_names)].duplicated().astype(int)      # every column equal, background included
    assert d["cov_repeated_row"].sum() == 4
    items = {c: c for c in d.columns if re.fullmatch(r"[AB]\di?", c)}
    assert len(items) == 12
    write("ordonezcarrasco_2018_inq12", d, items, list(range(1, 8)), ["cov_age", "cov_gender", "cov_group", "cov_repeated_row"])


if __name__ == "__main__":
    main()
