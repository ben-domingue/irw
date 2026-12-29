#!/usr/bin/env python3
# Source: https://zenodo.org/records/22252372
# DOI: 10.5281/zenodo.22252372
# Paper: Pan (2026), Awareness of Narrative Identity Questionnaire, Zenodo.
# Data: CFA563.sav, EFA498.sav
# License: CC BY 4.0
# Codebook: none
# Chinese students. Awareness of Narrative Identity Questionnaire (20 items, 1-11) in two samples
# (498 and 563 people), and in the second sample also UCLA loneliness (20 items, 1-4), Rosenberg
# self-esteem (10, 1-4), CES-D depression (20, 1-4) and Satisfaction With Life (5, 1-7).
# Direction: items whose code ends in R are already reverse-scored in the file. The suffix marks
# the items whose wording runs the other way, and every item correlates positively with the rest
# of its scale.
# The 131-person retest file is not built: it has no key back to the other samples.
# Item text: not shipped -- the Chinese items are the variable labels of CFA563.sav; rights to the wording were not checked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "pan_2026_narrative_identity")
FILES = {
    "CFA563.sav": ("https://zenodo.org/api/records/22252372/files/CFA563.sav/content",
        "d9057385f731f91afc2070756e131c048d62d6d65c3cad86bd8c96916aeda58c"),
    "EFA498.sav": ("https://zenodo.org/api/records/22252372/files/EFA498.sav/content",
        "83cf67c43d9f5ec727b5f163547d055f9bea7b98939771b8f844a7e06ccda5ce"),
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
    main_s, m = pyreadstat.read_sav(raw("CFA563.sav"))
    first, _ = pyreadstat.read_sav(raw("EFA498.sav"))
    assert main_s.shape == (563, 79) and first.shape == (498, 24)
    main_s["id"] = [f"B{i}" for i in range(1, len(main_s) + 1)]
    first["id"] = [f"A{i}" for i in range(1, len(first) + 1)]
    main_s["cov_study"], first["cov_study"] = "CFA sample", "EFA sample"
    both = pd.concat([first, main_s], ignore_index=True)
    for d in (both, main_s):
        d["cov_age"] = d["Age"]
        d["cov_gender"] = d["Gender"].map({1: "male", 2: "female"})
    aniq = [c for c in first.columns if re.fullmatch(r"(Aw|TC|ThC|CC)\d", c)]
    assert len(aniq) == 20
    write("pan_2026_aniq", both, {c: c for c in aniq}, list(range(1, 12)), ["cov_study", "cov_age", "cov_gender"])
    covs = ["cov_age", "cov_gender"]
    for table, p, n, top in [("ucla_loneliness", "Lo", 20, 4), ("rses", "SE", 10, 4), ("cesd", "De", 20, 4), ("swls", "LS", 5, 7)]:
        items = {c: c for c in main_s.columns if re.fullmatch(p + r"\d+R?", c)}
        assert len(items) == n
        write("pan_2026_" + table, main_s, items, list(range(1, top + 1)), covs)


if __name__ == "__main__":
    main()
