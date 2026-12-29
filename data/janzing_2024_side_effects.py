#!/usr/bin/env python3
# Source: https://doi.org/10.17026/LS/SASAYB
# DOI: 10.17026/LS/SASAYB
# Janzing, J. (2024). Pharmacogenetics to improve personalized antidepressant dosing in patients with severe depression;a randomized controlled trial using Tricyclic Antidepressants [Data set]. DANS Data Station Life Sciences. https://doi.org/10.17026/LS/SASAYB
# Data: Effectiveness_PITA_study_DEF.sav
# License: CC BY-NC 4.0 (CC BY-NC 4.0 on the DANS Data Station Life Sciences record)
# Codebook: none (SPSS variable labels)
# Patients with severe depression in a Dutch trial of antidepressant dosing by genotype; 107 of the 111 rated side effects at least once. FIBSER, the three ratings of side effects (frequency, intensity, burden, 0-6), asked after 1 to 7 weeks of treatment. wave is the week.
# treat is 1 for dosing by genotype and 0 for usual dosing. The depression scores are totals and are left out.
# Item text: not shipped; the labels give item numbers only (FIBSER item 1-3), no wording.
# PII: none; the genotype columns are left out. id is the trial number in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "janzing_2024_side_effects")
FILES = {
    "Effectiveness_PITA_study_DEF.sav": ("https://lifesciences.datastations.nl/api/access/datafile/31148?format=original",
        "3051c826c63f90b6b5a9ef99ee92aa97c3a122191048de944fdfe79b7d43f69f"),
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
    d = pd.read_spss(raw("Effectiveness_PITA_study_DEF.sav"), convert_categoricals=False)
    assert len(d) == 111 and d["ID"].is_unique
    parts = []
    for week in range(1, 8):
        p = pd.DataFrame({"id": d["ID"].astype(int), "wave": week, "treat": (d["Treatment_condition"] == 1).astype(int), "cov_age": d["Age"], "cov_gender": d["Gender"]})
        for i in (1, 2, 3):
            name = f"FIBSER{i}_week_{week + 2}"
            p[f"FIBSER{i}"] = d[name if name in d else f"FIBSER_{i}_week_{week + 2}"]
        parts.append(p)
    write("janzing_2024_side_effects", pd.concat(parts, ignore_index=True), ["FIBSER1", "FIBSER2", "FIBSER3"], [0, 1, 2, 3, 4, 5, 6], ["wave", "treat", "cov_age", "cov_gender"])


if __name__ == "__main__":
    main()
