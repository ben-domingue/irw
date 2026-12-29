#!/usr/bin/env python3
# Source: https://doi.org/10.5683/SP4/RGBMZ9
# DOI: 10.5683/SP4/RGBMZ9
# Bourbonnais, M., Thibes, S., Buhle, S., & Buckels, E. E. (2026). Data and code for: Scrolling for Vulnerability: Predicting Accuracy in Judging Cybervictimization with the Dark Tetrad of Personality [Data set]. Borealis. https://doi.org/10.5683/SP4/RGBMZ9
# Data: 03_Cybervic1_Wide_Final.sav
# License: CC BY 4.0 (CC BY 4.0 on the Borealis record)
# Codebook: 01_data_dictionary.csv
# University participants and Prolific workers in North America, 811 people. Short Dark Tetrad (28 items), CAST cyber-aggression short form (12), ACME empathy (36), Instagram intensity (6), passive and active Instagram use (10), all 1-5; ratings of eight Instagram profiles on attractiveness, willingness to message and to follow (1-5); and whether each judgement of the profile owner as a victim was correct (0/1).
# Reversed copies (names ending in r), z scores, scale scores and the coded open answers are left out.
# Item text: ACME shipped (SPSS variable and value labels). Not shipped for the rest: the labels carry the wording of the SD4, CAST, Instagram intensity and PAUM scales, whose terms do not allow or do not mention copying; the profile questions repeat for eight profiles that the file does not describe.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bourbonnais_2026_cybervictim")
FILES = {
    "03_Cybervic1_Wide_Final.sav": ("https://borealisdata.ca/api/access/datafile/1256737?format=original",
        "6fe81f3b70a3a5f2260722f20386babd335dc9805dafd6feff65aa4a173daad9"),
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
    d = pd.read_spss(raw("03_Cybervic1_Wide_Final.sav"), convert_categoricals=False)
    assert len(d) == 811 and d["participant"].is_unique
    d["id"] = range(1, 812)
    d["cov_age"], d["cov_gender"], d["cov_country"], d["cov_sample"] = d["age2"], d["gender"], d["Country"], d["Sample"]
    covs = ["cov_age", "cov_gender", "cov_country", "cov_sample"]
    five = [1, 2, 3, 4, 5]
    write("bourbonnais_2026_sd4", d, [f"SD4_{i}" for i in range(1, 29)], five, covs)
    write("bourbonnais_2026_cast12", d, [f"CAST12_{i}" for i in range(1, 13)], five, covs)
    write("bourbonnais_2026_acme", d, [f"ACME_{i}" for i in range(1, 37)], five, covs)
    write("bourbonnais_2026_instagram_intensity", d, [f"Instagram_Intensity_{i}" for i in range(1, 7)], five, covs)
    write("bourbonnais_2026_paum", d, [f"PAUM_{i}" for i in range(1, 11)], five, covs)
    write("bourbonnais_2026_profile_ratings", d, [f"{k}_{i}" for i in range(1, 9) for k in ("Attractiveness", "Private_message", "Follow")], five, covs)
    write("bourbonnais_2026_victim_accuracy", d, [f"Victimacc{i}" for i in range(1, 9)], [0, 1], covs)


if __name__ == "__main__":
    main()
