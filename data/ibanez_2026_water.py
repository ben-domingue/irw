#!/usr/bin/env python3
# Source: https://zenodo.org/records/21871636
# DOI: 10.5281/zenodo.21871636
# Ibañez Zapata, J. A., Viedma-del-Jesus, M. I., Sánchez Fernández, J., Martínez-Fiestas, M., & Casado-Aranda, L. A. (2026). Data, R code, and reproducibility outputs for "Why some hotel water-saving messages are perceived as more effective—and why this advantage fades: Parallel evaluative-cognitive and affective response pathways" [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21871636
# Data: hotel_water_saving_pathways_data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/records/21871636/files/variable_dictionary.csv
# 814 guests, assigned at random to one of four message appeals and to one or several posters (cov_appeal, cov_display). The answers are stored as given; the dictionary marks the items the authors reverse later.
# The other message ratings are single questions and are not used.
# Item text: shipped for the two behavior lists, emotions and effectiveness (English labels of variable_dictionary.csv; the survey was in Spanish). Not shipped for sacrifice and reactance (published scales).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ibanez_2026_water")
FILES = {
    'hotel_water_saving_pathways_data.csv': ('https://zenodo.org/api/records/21871636/files/hotel_water_saving_pathways_data.csv/content',
        'a108762cc5f0b55705a45dae08722ed784bca52f5083cd287f733f3fd8236792'),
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
    d = pd.read_csv(raw('hotel_water_saving_pathways_data.csv'))
    assert len(d) == 814
    d["id"] = range(1, 815)
    d["cov_appeal"] = d["appeal"]
    d["cov_display"] = d["display_format"]
    d["cov_age"] = d["age"]
    d["cov_sex"] = d["sex"]
    scales = {
        'hotel_behavior': ['hotel_behavior_01', 'hotel_behavior_02', 'hotel_behavior_03', 'hotel_behavior_04', 'hotel_behavior_05', 'hotel_behavior_06', 'hotel_behavior_07', 'hotel_behavior_08'],
        'intended_behavior': ['hypothetical_behavior_01', 'hypothetical_behavior_02', 'hypothetical_behavior_03', 'hypothetical_behavior_04', 'hypothetical_behavior_05', 'hypothetical_behavior_06', 'hypothetical_behavior_07', 'hypothetical_behavior_08'],
        'emotions': ['emotion_hope', 'emotion_anger', 'emotion_sadness', 'emotion_surprise', 'emotion_fear', 'emotion_happiness', 'emotion_guilt', 'emotion_pleasure'],
        'effectiveness': ['pme_01', 'pme_02', 'pme_03', 'pme_04'],
        'sacrifice': ['personal_sacrifice_01', 'personal_sacrifice_02', 'personal_sacrifice_03', 'personal_sacrifice_04', 'personal_sacrifice_05', 'personal_sacrifice_06'],
        'reactance': ['dispositional_reactance_01', 'dispositional_reactance_02', 'dispositional_reactance_03', 'dispositional_reactance_04', 'dispositional_reactance_05', 'dispositional_reactance_06', 'dispositional_reactance_07', 'dispositional_reactance_08', 'dispositional_reactance_09', 'dispositional_reactance_10', 'dispositional_reactance_11'],
    }
    every = [c for v in scales.values() for c in v]
    d["cov_repeated_row"] = repeated(d, every)
    covs = ['cov_appeal', 'cov_display', 'cov_age', 'cov_sex', 'cov_repeated_row']
    for name, items in scales.items():
        write("ibanez_2026_water_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
