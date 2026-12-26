#!/usr/bin/env python3
# Source: https://osf.io/7c2um/
# DOI: 
# Aka, S., Napias, A., Robert, C., & Mathey, S. (2023). Validation of a French online version of the Plymouth Sensory Imagery Questionnaire (PSI-Q F) [Data set]. OSF. https://osf.io/7c2um/
# Data: General_Population_PSIQF.xlsx, Students_PSIQF.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://osf.io/download/nxgvf/
# French adults, 121 from the general population and 380 students. id is the source number, plus 1000 for the students, whose numbers overlap.
# PSIQ, French version, 35 items on seven senses, 0-10; SUIS, 12 items, 1-5; VVIQ, 32 items (YO eyes open, YF eyes closed), 1-5.
# wave 1 is the first session, wave 2 the retest that part of the sample took (PSIQ and SUIS only).
# Health and mother-tongue answers are not carried over.
# Item text: not shipped -- the deposit's codebooks describe the columns without the full wording; the Psi-Q is held in the rights register.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "aka_2023_imagery")
FILES = {
    'General_Population_PSIQF.xlsx': ('https://osf.io/download/y95x3/',
        '8f03abdaf2784519a7caa58b75081237f52f6e8b6cb08eba7f8d88fc35df2173'),
    'Students_PSIQF.xlsx': ('https://osf.io/download/y4kwr/',
        'e1dbffceec84fa6a6eeb1b7fb9f6482f82b26c43dd7e9057e065799994a68cb9'),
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
    parts = []
    for name, study, add in (("General_Population_PSIQF.xlsx", "general population", 0), ("Students_PSIQF.xlsx", "students", 1000)):
        x = pd.read_excel(raw(name))
        assert x["ID"].is_unique and x["ID"].max() < 1000
        x["id"] = x["ID"] + add
        x["cov_study"] = study
        x["cov_gender"] = x["genre_1"].map({"F": "female", "M": "male", "Other": "other"})
        x["cov_age"] = x["age_1"]
        parts.append(x)
    d = pd.concat(parts, ignore_index=True)
    assert len(d) == 501 and d["id"].is_unique
    covs = ["cov_study", "cov_gender", "cov_age"]
    psiq = [f"PSIQ{m}_{i}" for m in "VSOGTCE" for i in range(1, 6)]
    suis = [f"SUIS_{i}" for i in range(1, 13)]
    long = []
    for wave in (1, 2):
        p = d[["id"] + covs + [f"{c}_T{wave}" for c in psiq + suis]].rename(columns={f"{c}_T{wave}": c for c in psiq + suis})
        p["wave"] = wave
        long.append(p)
    long = pd.concat(long, ignore_index=True)
    write("aka_2023_psiq", long, psiq, list(range(11)), ["wave"] + covs)
    write("aka_2023_suis", long, suis, [1, 2, 3, 4, 5], ["wave"] + covs)
    vviq = [c for c in d.columns if c.startswith(("VVIQYO", "VVIQYF"))]
    assert len(vviq) == 32
    write("aka_2023_vviq", d, vviq, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
