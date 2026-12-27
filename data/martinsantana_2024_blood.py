#!/usr/bin/env python3
# Source: https://zenodo.org/records/14281018
# DOI: 10.5281/zenodo.14281018
# Martín-Santana, J. D., Beerli-Palacio, A., Cabrera-Suárez, M. K., Déniz-Déniz, M. C., Reinares Lara, E., Romero-Domínguez, L., Sánchez Rodríguez, C. D., & Robaina-Calderín, L. (2024). Cuestionarios y bases de datos del proyecto "La orientación de los centros de transfusión de sangre españoles hacia sus principales stakeholders desde una perspectiva de capital social y su influencia en la performance" (ORCETRASA-ECO2015-64875-R) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14281018
# Data: donors.csv, staff.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: the two questionnaires (PDF) of the deposit
# Donor survey (35,982 people: 30,621 current donors, 2,978 former donors, 2,383 who never donated) and staff survey (147) of the blood transfusion centres in Spain. The file ends before the sociodemographic questions. Service quality, trust and most intentions were asked of donors only. A barrier or motive that no one in the never-donated group chose was not offered to them and is left out for that group. In the emotion blocks items 4 to 6 are of the opposite tone to 1 to 3 and are as answered. NS (does not know) in the staff survey is missing.
# Item text: shipped for the donor tables and the staff tables on orientation, job facets and resources (questionnaires of the deposit; Spanish, English by IRW). Not shipped for the other staff scales, which look adapted from published ones; the wording is in the staff questionnaire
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "martinsantana_2024_blood")
FILES = {
    'donors.csv': ('https://zenodo.org/api/records/14281018/files/BASE%20DONANTES%20PROYECTO%20ORCETRASA.csv/content',
        'c4fd3f779e80467e72bd551a0e3366a0db7a26f5743d77ca7f62f1220958380f'),
    'staff.csv': ('https://zenodo.org/api/records/14281018/files/BASE%20CENTROS%20PROYECTO%20ORCETRASA.csv/content',
        'b50c3fc3344b34398f7eebd2ee730d1c286f9c487d895beb8c2f0248b9897693'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    d = pd.read_csv(raw("donors.csv"), encoding="utf-8-sig", dtype=str, sep=None, engine="python")
    d.columns = [c.strip().lstrip("\ufeff") for c in d.columns]
    assert len(d) == 35982
    d = d.apply(lambda s: pd.to_numeric(s, errors="coerce"))
    d["id"] = range(1, 35983)
    d["cov_donor_status"] = d["P2"].map({1: "current donor", 2: "former donor"}).fillna("never donated")
    covs = ["cov_donor_status"]
    never = d["cov_donor_status"] == "never donated"
    for c in [f"P8_{i}" for i in range(1, 27)] + [f"P9_{i}" for i in range(1, 26)]:
        if d.loc[never, c].sum() == 0:
            d.loc[never, c] = None
    t, seven = "martinsantana_2024_", list(range(1, 8))
    for name, q, k, allowed in (("barriers", "P8", 26, [0, 1]), ("motives", "P9", 25, [0, 1]), ("attitude", "P10", 5, seven), ("service_quality", "P11", 19, seven), ("trust", "P12", 5, seven),
                                ("intention", "P14", 4, seven), ("emotions_not_donating", "P15", 6, seven), ("emotions_donating", "P16", 6, seven)):
        write(t + name, d, [f"{q}_{i}" for i in range(1, k + 1)], allowed, covs)
    s = pd.read_csv(raw("staff.csv"), encoding="utf-8-sig", dtype=str, sep=None, engine="python")
    s.columns = [c.strip().lstrip("\ufeff") for c in s.columns]
    assert len(s) == 147
    s["id"] = range(1, 148)
    for name, q, k in (("orientation", "P1", 41), ("identification", "P2", 14), ("job_facets", "P3", 5), ("satisfaction", "P4", 5), ("team_trust", "P5", 11), ("connectivity", "P6", 5),
                       ("conflict", "P7", 7), ("innovation", "P8", 5), ("resources", "P9", 5), ("participation", "P10", 4)):
        write(t + "staff_" + name, s, [f"{q}_{i}" for i in range(1, k + 1)], seven, [])


if __name__ == "__main__":
    main()
