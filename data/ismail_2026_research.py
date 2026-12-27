#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35286649
# DOI: 10.6084/m9.figshare.35286649
# Ismail, M., Iqbal, Z., & Shah, A. A. (2026). Attitude Is Not Enough Critical Processing as the Central Pathway to Perceived Research Competence Among Postgraduate Students [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35286649
# Data: ng_as_the_Central_Pathway_to_Perceived_Research_Competence_Among_Postgraduate_Students.sav
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Answers run 1 to 5. The authors leave out 35 people who gave the same answer to every item; they are kept here and marked in cov_same_answer.
# Item text: not shipped -- the scales are published ones or adapted from them, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ismail_2026_research")
FILES = {
    'ng_as_the_Central_Pathway_to_Perceived_Research_Competence_Among_Postgraduate_Students.sav': ('https://ndownloader.figshare.com/files/72471274',
        '1a9c1aaaeeb8373f494e3c845fc4a35b4746e2cb12207bcecf79e21e286114d4'),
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
    d = pd.read_spss(raw('ng_as_the_Central_Pathway_to_Perceived_Research_Competence_Among_Postgraduate_Students.sav'), convert_categoricals=False)
    assert len(d) == 337
    d["id"] = range(1, 338)
    d["cov_gender"] = d["Gender"]
    d["cov_degree"] = d["DegreeLevel"]
    d["cov_discipline"] = d["AcademicDiscipline"]
    d["cov_publications"] = d["NumberofResearchPublications"]
    d["cov_same_answer"] = d["Careless"]
    covs = ['cov_gender', 'cov_degree', 'cov_discipline', 'cov_publications', 'cov_same_answer']
    write("ismail_2026_research_attitude", d, [f"ATR{i}" for i in range(1, 7)], list(range(1, 6)), covs)
    write("ismail_2026_research_critical", d, [f"CP{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("ismail_2026_research_self_regulation", d, [f"SRL{i}" for i in range(1, 7)], list(range(1, 6)), covs)
    write("ismail_2026_research_competence", d, [f"RC{i}" for i in range(1, 7)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
