#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.28003694.v1
# DOI: 10.6084/m9.figshare.28003694.v1
# Pantigoso-Leython, N. (2024). Respuestas del cuestionario de autoestima en universitarios [Data set]. figshare. https://doi.org/10.6084/m9.figshare.28003694.v1
# Data: Estudio_sobre_autoestima_en_estudiantes_universitarios_respuestas_.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the figshare record)
# Codebook: none
# Students at the Universidad Nacional Enrique Guzman y Valle, Peru, 209 people, November 2024. Self-esteem questionnaire of 30 yes/no statements in four areas (academic, social, personal, physical); the instrument is not named.
# Item codes are the question numbers. resp is 1 no, 2 yes, as in the workbook's key ("2=Si, 1=No"). Area scores and the total are left out.
# Item text: not shipped -- item numbers only; no questionnaire in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "pantigosoleython_2024_self_esteem")
FILES = {
    'Estudio_sobre_autoestima_en_estudiantes_universitarios_respuestas_.xlsx': ('https://ndownloader.figshare.com/files/51089672',
        '1eb5d25cc9be0264bf2f982fae7383eaa08173c507267c2b4edd0df4a21287e6'),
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
    d = pd.read_excel(raw('Estudio_sobre_autoestima_en_estudiantes_universitarios_respuestas_.xlsx'), sheet_name=0)
    assert len(d) == 209
    d.columns = [str(c).strip() for c in d.columns]
    d["id"] = range(1, 210)
    d["cov_age"] = d["Edad"]
    d["cov_gender"] = d["Sexo"].map({1: "female", 2: "male"})
    d["cov_cycle"] = d["Ciclo"]
    write("pantigosoleython_2024_self_esteem", d, {str(i): f"q{i}" for i in range(1, 31)}, [1, 2], ["cov_age", "cov_gender", "cov_cycle"])


if __name__ == "__main__":
    main()
