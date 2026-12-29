#!/usr/bin/env python3
# Source: https://zenodo.org/records/11046476
# DOI: 10.5281/zenodo.11046476
# Rodríguez Illera, J. L., Rubio Hurtado, M. J., Quintana Albalat, J., Martínez-Olmo, F., Barberà, E., & Londoño Monroy, G. (2024). Respuestas al cuestionario sobre contenidos personales publicados en Internet [Data set]. Zenodo. https://doi.org/10.5281/zenodo.11046476
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: variable and value labels of the data file
# 835 people. Checklists: 1 chosen, 0 not chosen. Free-typed answers, dates and the internal case codes are not used.
# Item text: shipped (variable and value labels; Spanish, English by IRW)
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "rodriguezillera_2024_online_posting")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/11046476/files/MATRIZ-Resultados-TODO-Anonimizado-EDU2016-76726P.sav/content',
        'e37eb73e4d20953a554efa1c3d02d2da906f94c11174b1848772bda72be6e7bd'),
}

def sav(path):
    x, m = pyreadstat.read_sav(path)
    return x, m.variable_value_labels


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
    d, lab = sav(raw("data.sav"))
    assert len(d) == 835
    d["id"] = range(1, 836)
    d["cov_age"] = pd.to_numeric(d["Edad"], errors="coerce").astype("Int64")
    d["cov_sex"] = d["Sexo_AutoRecod"].map(lab["Sexo_AutoRecod"])
    d["cov_country"] = d["P04_pais_recod"].map(lab["P04_pais_recod"])
    covs = ["cov_age", "cov_sex", "cov_country"]
    pick = lambda p: [c for c in d.columns if re.fullmatch(p, c)]
    P = "rodriguezillera_2024_"
    write(P + "posting_content", d, pick(r"P18\.[a-l]\.Rec"), [1, 2, 3, 4], covs)
    write(P + "posting_elements", d, pick(r"P19\.\d\.r"), [1, 2, 3, 4, 5], covs)
    write(P + "posting_topics", d, pick(r"Tematica_SQ\d+"), [0, 1], covs)
    write(P + "posting_times", d, pick(r"FrecTiempo2?_SQ\d+"), [0, 1], covs)
    write(P + "posting_places", d, pick(r"Espacio_SQ\d+"), [0, 1], covs)
    write(P + "posting_devices", d, pick(r"P34\.\d\.r"), [0, 1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
