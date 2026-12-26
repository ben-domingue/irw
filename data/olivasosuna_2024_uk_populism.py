#!/usr/bin/env python3
# Source: https://zenodo.org/records/12721095
# DOI: 10.5281/zenodo.12721095
# Olivas Osuna, J. J., Barrada, J. R., Martín, M., & Moyano, M. (2024). Populist attitudes and other socio-political views and psychological traits of the UK population [Data set]. Zenodo. https://doi.org/10.5281/zenodo.12721095
# Data: pop.raw_data_filtered_of_attention_checks.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/12721095/files/Survey%20form.pdf/content
# UK residents recruited through Prolific, November-December 2020, 748 people who passed the attention checks.
# Agreement items 1 strongly disagree to 5 strongly agree. populist_attitudes pop1-37 (authors' new items); akkerman pop_akkerman1-14 (populism, pluralism and elitism); eurosceptic bexit1-16 (views on Brexit, democracy and society); bordering bor1-6; alienation sa1-6; violence vio1-6; radicalised_network rad1-3; meaning meaning1-4.
# conspiracy consp1-5, 1 very unlikely to 7 very likely. conspiracy_events consp.pw1-3, 1 definitely not true to 5 definitely true. media_trust, trust in six sources, 1 strongly distrust to 5 strongly trust.
# Prolific's own profile fields, session numbers, comments, nationality and party are not carried over.
# Item text: from the column headings of the deposit's response workbook. Shipped for populist_attitudes, bordering, conspiracy, conspiracy_events and items 1-11 of eurosceptic (12-16 come from the European Social Survey). Not shipped for akkerman, alienation, violence, radicalised_network and media_trust (no terms found) or meaning (the MLQ terms bar it).
# PII: none; the Prolific session number is replaced by the row number.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "olivasosuna_2024_uk_populism")
FILES = {
    'pop.raw_data_filtered_of_attention_checks.csv': ('https://zenodo.org/api/records/12721095/files/pop.raw_data%20filtered%20of%20attention%20checks.csv/content',
        '49b14bd300be87849c6524c247075af9a48ee93a088c2005e4473830412ee324'),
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
    d = pd.read_csv(raw('pop.raw_data_filtered_of_attention_checks.csv'), sep=";")
    assert len(d) == 748
    d["id"] = range(1, 749)
    d["cov_gender"] = d["gender"].str.strip().str.lower().replace({"non-binary": "non binary"})
    d["cov_age"] = pd.to_numeric(d["age.x"], errors="coerce")
    covs = ["cov_gender", "cov_age"]
    agree = ["Strongly disagree", "Somewhat disagree", "Neither agree nor disagree", "Somewhat agree", "Strongly agree"]
    likely = ["Very unlikely", "Unlikely", "Somewhat unlikely", "Undecided", "Somewhat likely", "Likely", "Very likely"]
    true = ["Definitely not true", "Probably not true", "Not sure/cannot decide", "Probably true", "Definitely true"]
    trust = ["Strongly distrust them", "Somewhat distrust them", "Neither distrust nor trust them", "Somewhat trust them", "Strongly trust them"]


    def scale(table, items, labels):
        x = d[["id"] + covs].copy()
        for c in items:
            s = d[c].astype("string").str.strip()
            assert set(s.dropna()) <= set(labels), set(s.dropna()) - set(labels)
            x[c] = s.map({v: k for k, v in enumerate(labels, 1)})
        write("olivasosuna_2024_" + table, x, items, list(range(1, len(labels) + 1)), covs)


    for table, p, n in (("populist_attitudes", "pop", 37), ("akkerman", "pop_akkerman", 14), ("eurosceptic", "bexit", 16), ("bordering", "bor", 6),
                        ("alienation", "sa", 6), ("violence", "vio", 6), ("radicalised_network", "rad", 3), ("meaning", "meaning", 4)):
        scale(table, [f"{p}{i}" for i in range(1, n + 1)], agree)
    scale("conspiracy", [f"consp{i}" for i in range(1, 6)], likely)
    scale("conspiracy_events", [f"consp.pw{i}" for i in range(1, 4)], true)
    scale("media_trust", ["tv", "radio", "newspapers", "online", "socialmedia", "pplknow"], trust)


if __name__ == "__main__":
    main()
