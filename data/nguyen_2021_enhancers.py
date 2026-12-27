#!/usr/bin/env python3
# Source: https://kcl.figshare.com/articles/dataset/Safety_beliefs_and_knowledge_of_cognitive_enhancers_in_UK_university_students/16473939
# DOI: 10.18742/rdm01-690
# Nguyen, N. T., Rakow, T., Gardner, B., & Dommett, E. J. (2021). Understanding the relationship between safety beliefs and knowledge for cognitive enhancers in UK university students. PLOS ONE, 16(1), e0244865. https://doi.org/10.1371/journal.pone.0244865
# Data: Final_Dataset_for_Publications.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 148 students. Knowledge items are scored by the authors, 1 correct and 0 wrong. The answers given are used, not the reversed copies.
# Item text: not shipped -- the DOSPERT is a published scale; for the other blocks the headings are short names only.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "nguyen_2021_enhancers")
FILES = {
    'Final_Dataset_for_Publications.csv': ('https://ndownloader.figshare.com/files/30564084',
        '25b789f9a2da67140b7dd620f7f35f8894040225e533dc1690841219c6ab735f'),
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
    d = pd.read_csv(raw('Final_Dataset_for_Publications.csv'))
    d.columns = [c.lstrip("\ufeff") for c in d.columns]
    d = d.replace(" ", float("nan"))
    assert len(d) == 148
    d["id"] = range(1, 149)
    d["cov_gender_code"] = pd.to_numeric(d["gender"], errors="coerce")
    d["cov_age_band"] = d["age"]
    d["cov_level"] = d["level"]
    covs = ['cov_gender_code', 'cov_age_band', 'cov_level']
    write("nguyen_2021_enhancers_dospert", d, [c for c in d.columns if re.fullmatch(r"likely_\d+\..+", c)], list(range(1, 7)), covs)
    write("nguyen_2021_enhancers_dospert_risk", d, [c for c in d.columns if re.fullmatch(r"risk_\d+\..+", c)], list(range(1, 8)), covs)
    write("nguyen_2021_enhancers_knowledge", d, [c for c in d.columns if re.match(r"accuracy[123]_", c)], list(range(0, 2)), covs)
    write("nguyen_2021_enhancers_attitude", d, [c for c in d.columns if re.fullmatch(r"rating_\d\..+", c)], list(range(1, 8)), covs)
    write("nguyen_2021_enhancers_sources", d, ["reliability_" + s for s in ("personal.exp", "others.exp", "website", "soc.med", "NICE", "sci.res")], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
