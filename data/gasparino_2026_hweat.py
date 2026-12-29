#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/NYA1DN
# DOI: 10.25824/redu/NYA1DN
# Silva, S. M. N., & Gasparino, R. C. (2026). Banco de dados utilizado para avaliar as propriedades de medida da versão brasileira da Healthy Work Environment Assessment Tool no contexto da Atenção Primária à Saúde [Data set]. https://doi.org/10.25824/redu/NYA1DN. Second sample: Minatogawa, L. B. B., & Gasparino, R. C. (2026). Banco de dados utilizado para avaliar a influência das características de um ambiente de trabalho saudável na qualidade de vida de profissionais da saúde [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/2QT7VL
# Data: nya1dn_Banco_dados.xlsx, 2qt7vl_Banco_dados_REDU.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Two samples from the same group with the same instrument, the Brazilian Healthy Work Environment Assessment Tool (18 items, 1-5): 129 primary care staff (cov_study primary_care) and 188 nursing staff of two hospitals (cov_study hospital, ids from 1001). The columns are HWEAT-1 to HWEAT-18 in the first file and I-1 to I-18 in the second.
# Also the Job Satisfaction Survey of the first sample (32 of its 36 items, numbered as in the file, 1-6) and the WHOQOL-BREF of the second (W1-W26, 1-5).
# The district, and codes without a key, are left out.
# Item text: not shipped -- the Portuguese versions of these published instruments are not in the deposit; codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gasparino_2026_hweat")
FILES = {
    'nya1dn_Banco_dados.xlsx': ('https://redu.unicamp.br/api/access/datafile/37304?format=original',
        '778c91a3733d0419acec2d161e0210084b758f8d6ca491c403cf8ce16023994c'),
    '2qt7vl_Banco_dados_REDU.xlsx': ('https://redu.unicamp.br/api/access/datafile/28799?format=original',
        '28fb37565c7e7971a71b5778ea4e2ad2ea211d27a31cb64cbf693fe417699bae'),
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
    a = pd.read_excel(raw('nya1dn_Banco_dados.xlsx'))
    b = pd.read_excel(raw('2qt7vl_Banco_dados_REDU.xlsx'))
    assert len(a) == 129 and len(b) == 188
    a["id"], b["id"] = range(1, 130), range(1001, 1189)
    a["cov_age"], b["cov_age"] = pd.to_numeric(a["Idade (anos)"], errors="coerce"), pd.to_numeric(b["Idade"], errors="coerce")
    a["cov_study"], b["cov_study"] = "primary_care", "hospital"
    hw = [f"HWEAT-{i}" for i in range(1, 19)]
    both = pd.concat([a, b.rename(columns={f"I-{i}": f"HWEAT-{i}" for i in range(1, 19)})], ignore_index=True)
    write("gasparino_2026_hweat", both, hw, [1, 2, 3, 4, 5], ["cov_study", "cov_age"])
    jss = [c for c in a.columns if str(c).startswith("JSS-")]
    assert len(jss) == 32
    write("silva_2026_jss", a, jss, [1, 2, 3, 4, 5, 6], ["cov_age"])
    write("minatogawa_2026_whoqol_bref", b, [f"W{i}" for i in range(1, 27)], [1, 2, 3, 4, 5], ["cov_age"])


if __name__ == "__main__":
    main()
