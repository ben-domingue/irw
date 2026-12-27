#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0242130
# DOI: 10.1371/journal.pone.0242130
# Jeong, S. J., Chung, W. S., Sohn, Y., Hyun, J. H., Baek, Y. J., Cho, Y., Kim, J. H., Ahn, J. Y., Choi, J. Y., & Yeom, J. S. (2020). Clinical characteristics and online mental health care of asymptomatic or mildly symptomatic patients with coronavirus disease 2019. PLOS ONE, 15(11), e0242130. https://doi.org/10.1371/journal.pone.0242130
# Data: journal.pone.0242130.s003.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 129 patients with COVID-19 and few or no symptoms, isolated in a centre in Korea; first survey. The second survey uses other numbers for the patients and cannot be joined, so it is not built. Answers are stored as score and text; the score is used (0-3, higher is worse).
# Item text: not shipped -- a published questionnaire (Hospital Anxiety and Depression Scale), owned by a publisher.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "jeong_2020_hads")
FILES = {
    'journal.pone.0242130.s003.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0242130.s003',
        '435319ae234f03a77e91671ed2de506dd317d68b3114fe4e6813920e6a9506b6'),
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
    d = pd.read_excel(raw('journal.pone.0242130.s003.xlsx'), sheet_name='1st')
    items = {c: "HADS_" + str(c).split(".")[0] for c in d.columns if str(c).split(".")[0].isdigit()}
    assert len(items) == 14 and len(d) == 129
    d["id"] = range(1, 130)
    for c in items:
        d[c] = pd.to_numeric(d[c].astype(str).str.strip().str[:1], errors="coerce")
    write("jeong_2020_hads", d, items, [0, 1, 2, 3], [])


if __name__ == "__main__":
    main()
