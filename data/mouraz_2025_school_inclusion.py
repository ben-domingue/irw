#!/usr/bin/env python3
# Source: https://zenodo.org/records/17701075
# DOI: 10.5281/zenodo.17701075
# Mouraz, A., Borges, I., & Almeida, A. P. (2025). AquiMeEncontro questionário: As perceções das Direções de 122 Agrupamentos de Escolas Portugueses sobre políticas e práticas de inclusão de estudantes internacionais [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17701075
# Data: AquiMeEncontro_dataset.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# School leaders in Portugal, 122 people, one per school cluster (Agrupamento de Escolas). Thirty statements on the inclusion of international students (Q10.1-Q10.30).
# resp is -2 Discordo totalmente, -1 Discordo parcialmente, 0 Neutro, 1 Concordo parcialmente, 2 Concordo totalmente, as in the file.
# The region, the percentile band and the exact numbers of students are left out because they could identify a school.
# Item text: shipped (SPSS variable labels and value labels).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mouraz_2025_school_inclusion")
FILES = {
    'AquiMeEncontro_dataset.sav': ('https://zenodo.org/api/records/17701075/files/AquiMeEncontro_dataset.sav/content',
        '97cc9c511f47ae6de3b748f7ed00c3fb8efb62f451abac553416411ecc353b08'),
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
    import pyreadstat
    d, meta = pyreadstat.read_sav(raw('AquiMeEncontro_dataset.sav'))
    assert len(d) == 122
    d["id"] = range(1, 123)
    lab = meta.variable_value_labels
    d["cov_role"] = d["Q1_Respondentes"].map(lab["Q1_Respondentes"])
    d["cov_area"] = d["Q4_Zona"].map({1: "urban", 2: "rural"})
    d["cov_cluster_size"] = d["Q8_Tamanho_AE"].map({1: "up to 1000 students", 2: "over 1000 students"})
    items = [f"Q10.{i}" for i in range(1, 31)]
    assert all(meta.column_names_to_labels[q].strip().startswith(q[4:] + ".") for q in items)
    write("mouraz_2025_school_inclusion", d, items, [-2, -1, 0, 1, 2], ["cov_role", "cov_area", "cov_cluster_size"])


if __name__ == "__main__":
    main()
