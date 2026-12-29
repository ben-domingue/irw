#!/usr/bin/env python3
# Source: https://zenodo.org/records/22218050
# DOI: 10.5281/zenodo.22218050
# Qin, S., Hou, J., Yao, S., He, Z., & Gao, Y. (2026). Dataset for "Professional Knowledge as a Human Factor in AI Acceptance: Integrating AI-TPACK with UTAUT among Fashion Design Educators" [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22218050
# Data: QA_509.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/22218050/files/Codebook.xlsx/content
# Answers run 1 to 5 (codebook). The construct names are those of the codebook.
# Item text: not shipped -- the codebook in the deposit has the Chinese wording with English labels, adapted from published TPACK and UTAUT scales; no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "qin_2026_aitpack")
FILES = {
    'QA_509.xlsx': ('https://zenodo.org/api/records/22218050/files/QA%20509.xlsx/content',
        '4f14a8edf1942532027cbbee4e171075ecea57cea1783c61b6cbdef7712061f9'),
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
    d = pd.read_excel(raw('QA_509.xlsx'))
    assert len(d) == 509
    d["id"] = range(1, 510)
    d["cov_gender"] = d["Gender"]
    d["cov_age_band"] = d["Age_Group"]
    d["cov_teaching_experience"] = d["Teaching_Experience"]
    d["cov_rank"] = d["Academic_Rank"]
    d["cov_institution_type"] = d["Institution_Type"]
    d["cov_ai_use"] = d["AI_Use_Status"]
    d["cov_ai_use_frequency"] = d["AI_Use_Frequency"]
    covs = ['cov_gender', 'cov_age_band', 'cov_teaching_experience', 'cov_rank', 'cov_institution_type', 'cov_ai_use', 'cov_ai_use_frequency']
    write("qin_2026_aitpack_tk", d, [f"TK{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_ck", d, [f"CK{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_pk", d, [f"PK{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_tck", d, [f"TCK{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_tpk", d, [f"TPK{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_pck", d, [f"PCK{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_tpack", d, [f"AI-TPACK{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_pe", d, [f"PE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_ee", d, [f"EE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_si", d, [f"SI{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_fc", d, [f"FC{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("qin_2026_aitpack_intention", d, [f"BI{i}" for i in range(1, 4)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
