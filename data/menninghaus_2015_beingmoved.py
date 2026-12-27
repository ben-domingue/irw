#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0128451
# DOI: 10.1371/journal.pone.0128451
# Menninghaus, W., Wagner, V., Hanich, J., Wassiliwizky, E., Kuehnast, M., & Jacobsen, T. (2015). Towards a Psychological Construct of Being Moved. PLOS ONE, 10(6), e0128451. https://doi.org/10.1371/journal.pone.0128451
# Data: journal.pone.0128451.s003.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 901 students in Germany. Each person judged one word for a feeling, for example being moved, joy or fear, on 40 pairs of opposite words; cov_concept is that word in English. 1 is the first word of the pair, 7 the second. Six people whom the authors mark as not included are left out.
# Item text: shipped (the word pairs are the column names; English from Table 4 of the article).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "menninghaus_2015_beingmoved")
FILES = {
    'journal.pone.0128451.s003.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0128451.s003',
        '9f3221353ad851942d172f186b1ef2c10e45291d602bc34060f8c2cd06547e1f'),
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
    d = pd.read_csv(raw('journal.pone.0128451.s003.csv'), sep=';', encoding='latin1')
    assert len(d) == 901 and d["participant_nr"].is_unique
    d["id"] = range(1, 902)
    d = d[d["included"] == 0].reset_index(drop=True)
    assert len(d) == 895
    d["cov_concept"] = d["concept.eng"]
    d["cov_language"] = d["language"]
    d["cov_age"] = d["age"]
    pairs = [c for c in d.columns if "_" in c and not c.startswith("cov_") and c != "participant_nr"]
    assert len(pairs) == 40
    flat = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
    write("menninghaus_2015_beingmoved", d, {c: c.translate(flat) for c in pairs}, list(range(1, 8)), ["cov_concept", "cov_language", "cov_age"])


if __name__ == "__main__":
    main()
