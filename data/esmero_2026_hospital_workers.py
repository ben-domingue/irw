#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.32569221.v1
# DOI: 10.6084/m9.figshare.32569221.v1
# Esmero, I. B. (2026). Depressão, ansiedade, estresse e clima de segurança entre trabalhadores de saúde [Data set]. figshare. https://doi.org/10.6084/m9.figshare.32569221.v1
# Data: Banco_Matricial_Analises_Ismael.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the figshare record)
# Codebook: none
# Workers at a public hospital in southern Brazil, 330 people. Safety Attitudes Questionnaire (SAQ, 1-5), DASS-21 (0-3) and the four CAGE alcohol questions (0/1).
# SAQ: 0 is outside the 1-5 scale (it is used on every item) and is dropped, as is one 7. Item 2 is left out: it takes only the values 1 to 3 where every other item runs 1 to 5. Items 24 to 28 were asked twice, about two levels of management; the second column carries _1.
# Item codes are the column names. Work sector and job codes are left out (no key).
# Item text: shipped for DASS-21 and SAQ in the official English (the deposit has item numbers only); CAGE not shipped, terms not established.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "esmero_2026_hospital_workers")
FILES = {
    'Banco_Matricial_Analises_Ismael.xlsx': ('https://ndownloader.figshare.com/files/65258466',
        'c299db385cc47719d86ab8182c3eb663e9cc6e0d893bfb47f52c860ce40c9f72'),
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
    d = pd.read_excel(raw('Banco_Matricial_Analises_Ismael.xlsx'))
    assert len(d) == 330 and d["Numero"].is_unique
    d["id"] = d["Numero"]
    d["cov_age"] = d["B1_Idade_anos"]
    covs = ["cov_age"]
    saq = [c for c in d.columns if "_SAQ_" in c and c != "F2_SAQ_2"]
    dass = [c for c in d.columns if "_DASS_" in c]
    cage = [c for c in d.columns if "_CAGE_" in c]
    assert (len(saq), len(dass), len(cage)) == (40, 21, 4)
    write("esmero_2026_saq", d, {c: c.split("_", 1)[1] for c in saq}, [1, 2, 3, 4, 5], covs)
    write("esmero_2026_dass21", d, {c: c.split("_", 1)[1] for c in dass}, [0, 1, 2, 3], covs)
    write("esmero_2026_cage", d, {c: "CAGE_" + c.split("_CAGE_")[1][0] for c in cage}, [0, 1], covs)


if __name__ == "__main__":
    main()
