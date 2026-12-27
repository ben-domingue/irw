#!/usr/bin/env python3
# Source: https://zenodo.org/records/17938265
# DOI: 10.5281/zenodo.17938265
# Leon-Rubio, J. M., Leon-Perez, J. M., & De Souza Carvalheira, G. A. (2025). Portuguese Nurses' Working Conditions, Self-Efficacy and Prosocial Motivation Dataset (ANACT-based) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17938265
# Data: data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Codebook_CAMPro.pdf and readme_CAMPro.pdf
# 285 nurses of a hospital in Portugal. ANACT working conditions: 1 yes and 0 no; do not know (3) and not relevant to my work (4) are missing, as are two typing errors (44 and 22). Yes is the good state in some questions and the bad one in others. Symptoms: 1 many times, 2 sometimes, 3 never.
# Item text: not shipped -- named scales (ANACT questionnaire, General Self-Efficacy Scale, prosocial motivation questionnaire). The variable labels have Spanish wording; the nurses answered in Portugal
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "leon_rubio_2025_campro")
FILES = {
    'data.sav': ('https://zenodo.org/api/records/17938265/files/Dataset_CAMPro.sav/content',
        'db8bcf7f900b3223cd12268f8df2b02275d87cf3242558e5f66db76028628594'),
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
    assert len(d) == 285
    d["id"] = range(1, 286)
    d["cov_age"] = d["Edad"]
    d["cov_sex"] = d["Sexo"].map({1: "male", 2: "female"})
    d["cov_years_experience"] = d["ExperienciaProf"]
    d["cov_shift"] = d["Horario"].map({1: "fixed", 2: "rotating"})
    covs = ["cov_age", "cov_sex", "cov_years_experience", "cov_shift"]
    anact = [c for c in d.columns if re.fullmatch(r"ANACT_[\d._]+", c)]
    assert len(anact) == 194
    d[anact] = d[anact].apply(lambda s: s.map({1: 1, 2: 0}))
    write("leon_rubio_2025_anact_conditions", d, anact, [0, 1], covs)
    write("leon_rubio_2025_anact_symptoms", d, [f"ANAC7_27.{i}" for i in range(1, 8)], [1, 2, 3], covs)
    write("leon_rubio_2025_nurse_gse", d, [f"AEgral{i}" for i in range(1, 11)], [1, 2, 3, 4], covs)
    write("leon_rubio_2025_prosocial_motives", d, [f"Prosocial{i}" for i in range(1, 22)], [1, 2, 3, 4, 5, 6, 7], covs)


if __name__ == "__main__":
    main()
