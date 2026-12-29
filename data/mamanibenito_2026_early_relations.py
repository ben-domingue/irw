#!/usr/bin/env python3
# Source: https://zenodo.org/records/19872801
# DOI: 10.5281/zenodo.19872801
# Mamani Benito, O. J. (2026). Análisis psicométrico de la escala de actitudes hacia las relaciones sexuales tempranas en adolescentes peruanos [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19872801
# Data: Data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Young adults in Peru; the 30 people who answered no to taking part are left out. 1 totally disagree to 5 totally agree.
# The 20 headings all repeat the same instruction with no wording, so the item code is the position of the question.
# Item text: not shipped -- the headings hold only the instruction.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mamanibenito_2026_early_relations")
FILES = {
    'Data.xlsx': ('https://zenodo.org/api/records/19872801/files/Data.xlsx/content',
        '3580d1a7a98def45a10a608971a21717f7b9587b55b44ba13b1558f94572deb2'),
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
    d = pd.read_excel(raw('Data.xlsx'))
    d = d[d["Acepto participar en este estudio:"].str.strip().str.lower().str.startswith("s")].reset_index(drop=True)
    items = [c for c in d.columns if c.startswith("Esta sección evalúa")]
    assert len(items) == 20
    d = d.rename(columns={c: f"item{i}" for i, c in enumerate(items, 1)})
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Edad [mayores de 18 años]:"].astype(str).str.extract(r"(\d+)", expand=False)
    d["cov_sex"] = d["Sexo"].map({"Masculino": "male", "Femenino": "female"})
    for i in range(1, 21):
        d[f"item{i}"] = d[f"item{i}"].str.extract(r"^(\d)", expand=False).astype(float)
    write("mamanibenito_2026_early_relations", d, [f"item{i}" for i in range(1, 21)], [1, 2, 3, 4, 5], ["cov_age", "cov_sex"])


if __name__ == "__main__":
    main()
