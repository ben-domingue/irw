#!/usr/bin/env python3
# Source: https://doi.org/10.34810/DATA3552
# DOI: 10.34810/DATA3552
# Albás Bollit, M. C., Blanch-Ricart, C., Manassero-Mas, M.-A., & Almajano, M. (2026). Replication Data for: Instructional engineering for STEM agency and identity: the evidence-based design of mission future grounded in RoseS-C and PISA 2025 [Data set]. CORA. Repositori de Dades de Recerca. https://doi.org/10.34810/DATA3552
# Data: EscalasLikert.xlsx
# License: CC0 1.0 (CC0 1.0 on the CORA. Repositori de Dades de Recerca record)
# Codebook: Readme.txt
# Secondary students in Catalonia and Andorra, 2,215 people. Four sections of the Catalan and Spanish version of the Relevance of Science Education questionnaire (RoseS-C), answered 1-4: B future job (23), F science classes (12), G science and technology (13), I (14).
# The depositors name F_01 as negatively worded; its correlations with the other F items are negative, so it is as answered. Cells holding a blank are missing.
# Item text: not shipped; the deposit has item codes only (the questionnaire is ROSES, whose codebook is published separately).
# PII: the school name, the class number and the open answers are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "albasbollit_2026_roses")
FILES = {
    "EscalasLikert.xlsx": ("https://dataverse.csuc.cat/api/access/datafile/510718?format=original",
        "42394f02a427711a0053d11215f50f9b5440d9dc25e55ccfcfad5558e4eeffed"),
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
    d = pd.read_excel(raw("EscalasLikert.xlsx"))
    assert len(d) == 2215
    d["id"] = range(1, 2216)
    d["cov_gender"], d["cov_age_group"], d["cov_school_type"] = d["Yo soy..."], d["EDAD"], d["Tipología de centro"]
    covs = ["cov_gender", "cov_age_group", "cov_school_type"]
    for sec, n, name in (("B", 23, "future_job"), ("F", 12, "science_classes"), ("G", 13, "science_society"), ("I", 14, "out_of_school")):
        write(f"albasbollit_2026_{name}", d, [f"{sec}_{i:02d}" for i in range(1, n + 1)], [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
