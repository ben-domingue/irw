#!/usr/bin/env python3
# Source: https://zenodo.org/records/21702989
# DOI: 10.5281/zenodo.21702989
# Le, Q. V., Doan, T. A. T., Vo, N. N. U., & Nguyen, Q. B. (2026). Dataset for: Beyond Intelligence: An Integrated S-O-R and Self-Determination Theory Model of Generative AI's Psychological Pathways to Continuous Use [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21702989
# Data: Dataset.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/21702989/files/Codebook.pdf/content
# Answers run 1 to 5. The attention check between CI2 and CI3 is not an item.
# Item text: not shipped -- the questionnaire in the deposit has the Vietnamese and English wording and names the published sources of each scale; no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "le_2026_genai")
FILES = {
    'Dataset.csv': ('https://zenodo.org/api/records/21702989/files/Dataset.csv/content',
        'd50dfa55060272ac821136e1e529fc95680f2898295e160d93fa669fbc74728e'),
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
    d = pd.read_csv(raw('Dataset.csv'), sep=";")
    d.columns = [str(c).strip() for c in d.columns]
    assert len(d) == 355
    d["id"] = range(1, 356)
    d["cov_gender"] = d["Gender"]
    d["cov_education"] = d["Educational Level"]
    d["cov_genai_hours"] = d["Weekly time using GenAI"]
    covs = ['cov_gender', 'cov_education', 'cov_genai_hours']
    write("le_2026_genai_intelligence", d, [f"PI{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("le_2026_genai_interaction_quality", d, [f"PIQ{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("le_2026_genai_empathy", d, [f"PE{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("le_2026_genai_autonomy", d, [f"PA{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("le_2026_genai_competence", d, [f"PC{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("le_2026_genai_relatedness", d, [f"PR{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("le_2026_genai_experience", d, [f"LE{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("le_2026_genai_continuance", d, [f"CI{i}" for i in range(1, 5)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
