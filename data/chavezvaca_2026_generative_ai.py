#!/usr/bin/env python3
# Source: https://zenodo.org/records/24067369
# DOI: 10.5281/zenodo.24067369
# Chavez Vaca, V. A., Jimenez-Lopez, A. D., & Moran Chilan, J. H. (2026). Dataset and analysis code: Generative AI and critical thinking in university students [Data set]. Zenodo.
# Data: datos_anonimizados.csv
# License: CC BY 4.0 (Zenodo record)
# Codebook: LEEME_README.md in the deposit
# University students in Ecuador, Mexico, Argentina and elsewhere, 260 people; 1 totally disagree to 5 totally agree.
#   ai_interaction        PT1-5 transactional and PI1-7 iterative patterns of use
#   cognitive_dependence  DC1-6
#   self_regulation       AR1-5, self-regulated learning with AI
#   critical_thinking     PC1-7, critical thinking about AI
#   ai_literacy           AL1-4
# Item text: not shipped -- the README says the wording is in the article's appendix, not in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "chavezvaca_2026_generative_ai")
FILES = {
    "datos_anonimizados.csv": ("https://zenodo.org/api/records/24067369/files/datos_anonimizados.csv/content",
        "596fd600c2faa17cd29e1392b35f2209a1ac478cf15b8efb0643c086468c101e"),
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
    d = pd.read_csv(raw("datos_anonimizados.csv"))
    assert len(d) == 260 and d["id"].is_unique
    d["cov_age_group"] = d["edad"].map(lambda s: "under 20" if s == "Menos de 20" else s.replace("\u2013", "-"))
    d["cov_gender"] = d["genero"].map({"Femenino": "female", "Masculino": "male"})
    d["cov_country"] = d["pais"].replace({"Otro": "other"})
    covs = ["cov_age_group", "cov_gender", "cov_country"]
    blocks = [("ai_interaction", [f"PT{i}" for i in range(1, 6)] + [f"PI{i}" for i in range(1, 8)]),
              ("cognitive_dependence", [f"DC{i}" for i in range(1, 7)]), ("self_regulation", [f"AR{i}" for i in range(1, 6)]),
              ("critical_thinking", [f"PC{i}" for i in range(1, 8)]), ("ai_literacy", [f"AL{i}" for i in range(1, 5)])]
    d["cov_repeated_row"] = repeated(d, [c for _, cols in blocks for c in cols])
    if d["cov_repeated_row"].any():
        print("repeated rows", int(d["cov_repeated_row"].sum()))
        covs.append("cov_repeated_row")
    for table, cols in blocks:
        write("chavezvaca_2026_" + table, d, cols, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
