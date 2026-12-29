#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/WLAOE0
# DOI: 10.25824/redu/WLAOE0
# Silva, M. L. B., & Oliveira, S. R. (2026). Dados de percepções discentes sobre Tecnologias Digitais da Informação e Comunicação (TDIC) e autoeficácia no ensino de Cálculo I da EsPCEx [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/WLAOE0
# Data: Respostas_ao_questionário_aplicado_na_pesquisa.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Cadets of the Preparatory School of Army Cadets (EsPCEx), Brazil, 428 rows; those who did not consent are left out. Digital technologies (TDIC): 6 general statements and "I know", "I can use" and "I often use" for 11 technologies (39 items); and learning Calculus I: self-efficacy, motivation and use of technology (8 items).
# Items are the prefix and the position in the file. resp: 1 Discordo totalmente, 2 Discordo, 3 Não concordo, nem discordo, 4 Concordo, 5 Concordo totalmente.
# State of origin, skin colour and free text are left out.
# Item text: shipped (column headings).
# Files are the deposit's originals (format=original); the site's download address moves to a storage server that is not always reachable.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "silva_2026_cadets")
FILES = {
    'Respostas_ao_questionário_aplicado_na_pesquisa.xlsx': ('https://redu.unicamp.br/api/access/datafile/24479',
        '628bfc954a0d19d166ff76ea086117197e7b005c7debce1c6459cf11934fa2d2'),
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
    d = pd.read_excel(raw('Respostas_ao_questionário_aplicado_na_pesquisa.xlsx'))
    assert len(d) == 428
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["id"] = range(1, 429)
    d = d[d[cols[1]] == "Sim"].copy()
    print("consented:", len(d))
    d["cov_gender"] = d["Sexo"].map({"Feminino": "female", "Masculino": "male"})
    d["cov_age_group"] = d["Idade"].str.replace(" anos", "").str.replace("Mais de", "over")
    assert head[9].startswith("Conheço e sei o que são") and head[47].startswith("Utilizo com frequência") and head[48].startswith("De forma geral acredito") and head[55].startswith("Acredito que as Tecnologias")
    for i in range(9, 56):
        d[cols[i]] = pd.to_numeric(d[cols[i]].str.extract(r"^(\d) - ")[0])
    write("silva_2026_digital_technology", d, {cols[i]: f"tdic{i - 8}" for i in range(9, 48)}, [1, 2, 3, 4, 5], ["cov_gender", "cov_age_group"])
    write("silva_2026_calculus_efficacy", d, {cols[i]: f"calc{i - 47}" for i in range(48, 56)}, [1, 2, 3, 4, 5], ["cov_gender", "cov_age_group"])


if __name__ == "__main__":
    main()
