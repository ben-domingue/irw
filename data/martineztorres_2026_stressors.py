#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.31445362.v1
# DOI: 10.6084/m9.figshare.31445362.v1
# Martínez Torres, J. L., Andrade, M. C., & Torralbas Oslé, J. E. (2026). Impacto de los estresores académicos sobre la ansiedad y depresión en estudiantes universitarios de Cuba y Ecuador [Data set]. figshare. https://doi.org/10.6084/m9.figshare.31445362.v1
# Data: BD_estresores_ansiedad_depresion.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the figshare record)
# Codebook: none
# University students in Cuba and Ecuador, 687 people. GAD-7 and PHQ-9 (0-3), Perceived Stress Scale (PSS-10, 0-4), the 54-item academic stressors scale (ESA, 1-5) and 17 kinds of support software rated 1-5.
# The file has PSS items 4, 5, 7 and 8 twice, as answered and reversed (4 - x); the columns without the _PSS_10 ending are kept. PSS item 10 is left out: its codes run 0, 2, 3, 4, 5.
# Scale scores, factor scores and classes are left out. Gender is left out: five codes with no key. Country is left out as a label (codes 1 and 2, no key) and kept as cov_country_code.
# Item codes are the column names; app1-app17 are the software columns in file order.
# Item text: shipped for PHQ-9 and GAD-7 in the official English (the deposit has item numbers only and does not name the Spanish version); PSS-10 not shipped (terms bar it); the academic stressors have item numbers only and the software columns name the kind of software, not the question asked.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "martineztorres_2026_stressors")
FILES = {
    'BD_estresores_ansiedad_depresion.xlsx': ('https://ndownloader.figshare.com/files/62335198',
        '6ad238542f2b0a1620733988c1177d992d7624867d9d84bd916090cdf662351e'),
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
    d = pd.read_excel(raw('BD_estresores_ansiedad_depresion.xlsx'))
    assert len(d) == 687
    d["id"] = range(1, 688)
    d["cov_age"] = d["Edad"]
    d["cov_country_code"] = d["Pais"]
    covs = ["cov_age", "cov_country_code"]
    for i in (4, 5, 7, 8):
        assert (d[f"PSS_10_p{i}"] + d[f"PSS_10_p{i}_PSS_10"] == 4).all()
    write("martineztorres_2026_gad7", d, [f"GAD_7_p{i}" for i in range(1, 8)], [0, 1, 2, 3], covs)
    write("martineztorres_2026_phq9", d, [f"PHQ_9_p{i}" for i in range(1, 10)], [0, 1, 2, 3], covs)
    write("martineztorres_2026_pss", d, [f"PSS_10_p{i}" for i in range(1, 10)], [0, 1, 2, 3, 4], covs)
    write("martineztorres_2026_acad_stressors", d, [f"ESA_p{i}" for i in range(1, 55)], [1, 2, 3, 4, 5], covs)
    c = list(d.columns)
    apps = c[c.index("Dificultades_participacion") + 1:c.index("TICS")]
    assert len(apps) == 17
    write("martineztorres_2026_support_apps", d, {a: f"app{i}" for i, a in enumerate(apps, 1)}, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
