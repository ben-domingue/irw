#!/usr/bin/env python3
# Source: https://doi.org/10.82358/PLKGEK
# DOI: 10.82358/PLKGEK
# Mariño Neira, C. M., Bermúdez Moreno, F. P., Gómez Rodas, A., Portocarrero Castro, A., Rojas Torres, C. G. V., & Aguilera Rojas, S. E. (2026). Percepciones de estudiantes de ciencias de la salud sobre las competencias docentes en inteligencia artificial [Data set]. papyrus-datos.co. https://doi.org/10.82358/PLKGEK
# Data: Respuestas_al_cuestionario.xlsx
# License: CC BY-NC 4.0 (CC BY-NC 4.0 on the papyrus-datos.co record)
# Codebook: none
# Health sciences students at five universities in Colombia and Mexico, 1,422 people. Views of how their teachers use artificial intelligence, 1 totally disagree to 5 totally agree, and six questions on difficulty in seeing, hearing and other functions, 1 none to 4 cannot do it.
# People who did not agree to take part are left out. The answers carry their number in the text, which is used. Items are named P1, P2, ... after the number in the question, and D1-D6 in file order.
# Item text: shipped for the teaching items (column headings). Not shipped for the difficulty questions, which follow the Washington Group short set.
# PII: ethnic group, university and free text are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "marino_2026_ai_teaching")
FILES = {
    "Respuestas_al_cuestionario.xlsx": ("https://papyrus-datos.co/api/access/datafile/5687?format=original",
        "f54603be9dfe8e73dd9c48cac2b06a2024fd6a1be76e365b695b52ae61883480"),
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
    d = pd.read_excel(raw("Respuestas_al_cuestionario.xlsx"))
    assert len(d) == 1422
    d["id"] = range(1, 1423)
    col = [str(c) for c in d.columns]
    agree = d[next(c for c in d.columns if str(c).startswith("He leído"))].astype(str)
    d = d[~agree.str.startswith("No")].copy()
    d["cov_sex"], d["cov_semester"], d["cov_age_group"] = d["Sexo:"], d["Semestre"], d["¿Cuál es su edad?"]
    covs = ["cov_sex", "cov_semester", "cov_age_group"]
    teach = {c: "P" + c.split(".")[0].strip() for c in col if c.split(".")[0].strip().isdigit() and "docente" in c}
    diff = [c for c in col if c.startswith("En su vida universitaria") and d[c].notna().any()]
    assert len(diff) == 6
    diff = {c: f"D{i}" for i, c in enumerate(diff, 1)}
    for c in list(teach) + list(diff):
        d[c] = d[c].astype(str).str.strip().str.extract(r"^(\d)\.", expand=False)
    write("marino_2026_ai_teaching", d, teach, [1, 2, 3, 4, 5], covs)
    write("marino_2026_functional_difficulty", d, diff, [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
