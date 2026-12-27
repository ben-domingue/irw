#!/usr/bin/env python3
# Source: https://zenodo.org/records/19243379
# DOI: 10.5281/zenodo.19243379
# Vázquez Lara de la Cruz, L. G., González Farías, J. P., Mendoza Torres, C. P., Hernández Soto, D., & Cano Ibarra, S. T. (2026). Cultura y clima organizacional como determinante de la satisfacción laboral en una empresa manufacturera [Data set]. Zenodo. https://doi.org/10.5281/zenodo.19243379
# Data: Datos_codificados.csv, Datos_sin_codificar.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/19243379/files/Codificaci%C3%B3n.csv/content
# Employees of a manufacturing company in Mexico, 152 people. Organisational culture (30 statements, codes LDO, REF, NOR, DEP, FIL, VAL, REN) and organisational climate (78 statements, codes PCT, PTR, PSS, SDR, CDT, INL, COM, DET), split as in the deposit's code list.
# resp: 1 Totalmente en desacuerdo, 2 En desacuerdo, 3 Neutral, 4 De acuerdo, 5 Totalmente de acuerdo; the coded file is checked against the uncoded one.
# The department is left out. The text of the deposit's description belongs to another study (mobile devices); the files are the ones the title names.
# Item text: not shipped -- the statements are in Codificación.csv, but which published culture and climate questionnaires they come from is not established.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vazquezlara_2026_organisation")
FILES = {
    'Datos_codificados.csv': ('https://zenodo.org/api/records/19243379/files/Datos%20codificados.csv/content',
        '5936121c053eeb0d80b3359d0d4aca8fddfadba9b973ecc97e585737deabc277'),
    'Datos_sin_codificar.csv': ('https://zenodo.org/api/records/19243379/files/Datos%20sin%20codificar.csv/content',
        '7c2df99f3c49b36335686ae11a0d3125a06ca33e5ecee499db4a18d33ce3dc04'),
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
    d = pd.read_csv(raw('Datos_codificados.csv'), encoding="latin1", sep=None, engine="python")
    t = pd.read_csv(raw("Datos_sin_codificar.csv"), encoding="latin1", sep=None, engine="python")
    assert len(d) == len(t) == 152
    items = list(d.columns[5:])
    lab = {"Totalmente en desacuerdo": 1, "En desacuerdo": 2, "Neutral": 3, "De acuerdo": 4, "Totalmente de acuerdo": 5}
    assert len(items) == 108 and t.shape[1] == 114
    agree = [(t.iloc[:, 6 + i].str.strip().map(lab) == d[q]).mean() for i, q in enumerate(items)]
    print("lowest share of answers equal in the coded and the uncoded file:", round(min(agree), 3))
    assert min(agree) > 0.95
    d["id"] = range(1, 153)
    c = list(d.columns)
    d["cov_level"] = d[c[0]].map({1: "management", 2: "middle management", 3: "operational"})
    d["cov_gender"] = d[c[2]].map({1: "female", 2: "male"})
    d["cov_tenure"] = d[c[4]].map({1: "1-3 years", 2: "4-6 years", 3: "7-9 years", 4: "10-15 years", 5: "16-20 years", 6: "over 21 years"})
    covs = ["cov_level", "cov_gender", "cov_tenure"]
    cul = [q for q in items if q[:3] in ("LDO", "REF", "NOR", "DEP", "FIL", "VAL", "REN")]
    assert len(cul) == 30
    write("vazquezlara_2026_org_culture", d, cul, [1, 2, 3, 4, 5], covs)
    write("vazquezlara_2026_org_climate", d, [q for q in items if q not in cul], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
