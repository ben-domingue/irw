#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/STWHMD
# DOI: 10.25824/redu/STWHMD
# Caramori, U., Bragança, J. F., & Cardoso Filho, C. (2025). Conjunto de dados do estudo de implementação da avaliação da prática clínica - Mini Clinical Evaluation Exercise (MiniCEX) [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/STWHMD
# Data: Dados_de_implementação_da_avaliação_da_prática_clínica_Mini_Clinical_Evaluation_Exercise_.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Medical students observed at work in Brazil, Mini Clinical Evaluation Exercise (Mini-CEX), 3,875 scores of 121 students by their teachers. id is the student (the file's own code, A or B and a number), rater the teacher's code, item the domain: ANM history taking, EXF physical examination, CMN communication, RCL clinical reasoning, PRF professionalism, ORG organisation, ACG overall judgement. resp is the score, 0-5.
# date is the time of the score in Unix seconds; trial_occasion numbers the scores of one student on one domain in time order, because a few scores share student, domain, teacher and time.
# The deposit's questionnaires (31 and 102 people) and its grade tables are not used.
# Item text: not shipped -- the domains are codes; the wording of the rating form is not in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "caramori_2025_minicex")
FILES = {
    'Dados_de_implementação_da_avaliação_da_prática_clínica_Mini_Clinical_Evaluation_Exercise_.xlsx': ('https://redu.unicamp.br/api/access/datafile/21986?format=original',
        '6b58e306dc5aa5e48811c49bd25531831d3fff91e6db7b9b88236cab2b6acfc1'),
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
    d = pd.read_excel(raw('Dados_de_implementação_da_avaliação_da_prática_clínica_Mini_Clinical_Evaluation_Exercise_.xlsx'), sheet_name="Banco Geral de Escores")
    assert d.shape == (3875, 10)
    d["id"] = d["Estudante"].str.strip()
    d["item"] = d["Domínio Avaliado"]
    d["resp"] = d["Escore"].astype(int)
    assert d["id"].nunique() >= 100 and d["item"].nunique() == 7 and d["resp"].between(0, 5).all()
    d["rater"] = d["Professor"].str.strip()
    t = pd.to_datetime(d["Data do Escore"])
    d["date"] = (t - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")
    d = d.sort_values(["id", "item", "date"], kind="stable")
    d["trial_occasion"] = d.groupby(["id", "item"]).cumcount() + 1
    d["cov_gender"] = d["Gênero Estudante"].map({"M": "female", "H": "male"})
    d["cov_rater_gender"] = d["Gênero Professor"].map({"M": "female", "H": "male"})
    d["cov_setting"] = d["Cenário de Avaliação"].map({"AMB": "outpatient clinic", "ENF": "ward", "CO": "obstetric centre", "PA": "emergency care"})
    long = d[["id", "item", "resp", "rater", "date", "trial_occasion", "cov_gender", "cov_rater_gender", "cov_setting"]]
    fails = [c for c in run_qc(long, permitted_values=[0, 1, 2, 3, 4, 5]) if c.status == "fail"]
    print("QC:", fails)
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, "caramori_2025_minicex.csv"), index=False)
    print(f"caramori_2025_minicex: {long['id'].nunique()} ids, 7 items, {len(long)} rows")


if __name__ == "__main__":
    main()
