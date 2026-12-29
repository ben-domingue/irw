#!/usr/bin/env python3
# Source: https://doi.org/10.60895/REDATA/ONQLWS
# DOI: 10.60895/REDATA/ONQLWS
# Questa Torterolo, M. E., Cabrera Borges, C., Saldombide, L., & Belletti, C. (2026). Competencias digitales docentes y uso de Inteligencia Artificial para la evaluación: Diagnóstico y co-diseño en Centros de educación media de contextos vulnerables de Uruguay (2025-2026) [Data set]. REDATA. https://doi.org/10.60895/REDATA/ONQLWS
# Data: Dataset_Encuesta_CDD.csv
# License: CC BY-NC-SA 4.0 (CC BY-NC-SA 4.0 on the REDATA record)
# Codebook: Instrumento_Cuestionario_CDD-IA.pdf
# Teachers in teacher-training centres in Uruguay, 187 people. DigCompEdu self-assessment of digital teaching competence, 22 questions whose five ordered answers score 0-4.
# The scored columns (Puntos A1.1 to Puntos A6.5) are used; the answers in words are left out.
# Item text: not shipped; the questionnaire is the European Commission's DigCompEdu Check-In in Spanish and is in the deposit as a PDF.
# PII: centre is left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "questa_2026_digital_competence")
FILES = {
    "Dataset_Encuesta_CDD.csv": ("https://redata.anii.org.uy/api/access/datafile/18044?format=original",
        "95e7a0d32ed085002b062ed3c8ea66e24b361bb2fc84def2827908afa768e2de"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("Dataset_Encuesta_CDD.csv"), sep=";", encoding="latin1")
    assert len(d) == 187
    d["id"] = range(1, 188)
    d["cov_gender_code"], d["cov_age_group"], d["cov_experience_group"] = d["Codif F.1"], d["Codif F.2"], d["Codif F.3"]
    items = {c: c.replace("Puntos ", "") for c in d.columns if c.startswith("Puntos A")}
    assert len(items) == 22
    write("questa_2026_digital_competence", d, items, [0, 1, 2, 3, 4], ["cov_gender_code", "cov_age_group", "cov_experience_group"])


if __name__ == "__main__":
    main()
