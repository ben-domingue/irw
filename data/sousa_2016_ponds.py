#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0154440
# DOI: 10.1371/journal.pone.0154440
# Sousa, E., Quintino, V., Palhas, J., Rodrigues, A. M., & Teixeira, J. (2016). Can Environmental Education Actions Change Public Attitudes? An Example Using the Pond Habitat and Associated Biodiversity. PLOS ONE, 11(5), e0154440. https://doi.org/10.1371/journal.pone.0154440
# Data: journal.pone.0154440.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# Pupils in six secondary schools in Portugal, before and after a project on ponds. The two surveys are not linked, so each answer sheet is its own id; cov_time gives the survey.
# The file stores each answer as five 0/1 columns; a question is used where exactly one of the five is 1. Sheets of the file are joined by the code of the answer sheet.
# Q3 is the revised New Environmental Paradigm (15 statements, as given, not turned round). Q5 is opinions of ponds and of groups of animals shown in pictures. Q7.1-Q7.9 are on amphibians, Q7.10-Q7.18 on ponds.
# The amphibian block is identified by its item means, which follow the order of Table 1 of the article; the pond block does not follow that order. The knowledge questions (Q6) have no key and are not built.
# Item text: not shipped -- S1 Appendix has the authors' English wording for Q7 without question numbers, and the order of the pond statements differs from the file. Q3 is a published scale (NEP).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "sousa_2016_ponds")
FILES = {
    'journal.pone.0154440.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0154440.s002',
        'd89cca6263cfd765ff3924616eea0cc9d365fcd69972308f30065f4ba52b0686'),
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
    d = pd.read_excel(raw('journal.pone.0154440.s002.xlsx'), sheet_name='H05')
    assert len(d) == 342
    d = d.rename(columns={d.columns[0]: "sheet"})
    assert d["sheet"].is_unique
    d["id"] = range(1, 343)
    d["cov_time"] = d["Tempo"].map({"Antes": "before", "Depois": "after"})
    assert d["cov_time"].notna().all()
    d["cov_age"] = pd.to_numeric(d["Idade"], errors="coerce")
    d["cov_school"] = d["Escola"]
    covs = ["cov_time", "cov_age", "cov_school"]


    def decode(x, stems):
        """Turn five 0/1 columns per question into 1-5; blank unless exactly one is 1."""
        out = {}
        for s in stems:
            q = x[[f"{s}.{k}" for k in range(1, 6)]].apply(pd.to_numeric, errors="coerce").fillna(0)
            one = (q.sum(axis=1) == 1) & q.isin([0, 1]).all(axis=1)
            out[s] = sum(q[f"{s}.{k}"] * k for k in range(1, 6)).where(one)
        return pd.DataFrame(out)


    f = raw(list(FILES)[0])
    q3 = [f"Q3.{i}" for i in range(1, 16)]
    write("sousa_2016_ponds_nep", pd.concat([d[["id"] + covs], decode(d, q3)], axis=1), q3, [1, 2, 3, 4, 5], covs)
    for name, sheet, stems in (("pictures", "H02", [f"Q5.{i}" for i in range(1, 8)]),
                               ("ponds", "H03", [f"Q7.{i}" for i in range(10, 19)]),
                               ("amphibians", "H04", [f"Q7.{i}" for i in range(1, 10)])):
        t = pd.read_excel(f, sheet_name=sheet, index_col=0).T
        t.columns = [str(c).replace("Q.7", "Q7") for c in t.columns]  # two headings are misspelt
        assert set(t.index) <= set(d["sheet"]), sheet
        y = decode(t, stems)
        y["sheet"] = y.index
        write("sousa_2016_ponds_" + name, d[["id", "sheet"] + covs].merge(y, on="sheet"), stems, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
