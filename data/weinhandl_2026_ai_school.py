#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35011312
# DOI: 10.6084/m9.figshare.35011312
# Weinhandl, R. (2026). UTAUT and CAP [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35011312
# Data: 23092025SuS_KI.sav
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Answers run 1 (does not apply at all) to 5 (fully applies). The item codes are the variable names; one item of the enjoyment and some of the pressure and school strain items are worded the other way round and are as given. School grades are not built. The federal state and the dates are not used. People who stopped before the first scale are left out.
# Item text: not shipped -- the variable labels have the German wording, adapted from published scales (UTAUT2, intrinsic motivation, ICAP); no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "weinhandl_2026_ai_school")
FILES = {
    '23092025SuS_KI.sav': ('https://ndownloader.figshare.com/files/71452600',
        '920b4f19bb765d416d4a13352d9f8628985960c08bd758c30de6e118897b179f'),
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
    d = pd.read_spss(raw('23092025SuS_KI.sav'), convert_categoricals=False)
    d = d[d["ENJ1"].notna() & (d["ENJ1"].astype(str) != "")].reset_index(drop=True)
    assert len(d) == 1560
    d["id"] = range(1, 1561)
    d["cov_age"] = pd.to_numeric(d["ALTER"], errors="coerce")
    d["cov_gender"] = d["GENDER"].map({'1': 'male', '2': 'female', '3': 'diverse'})
    d["cov_school_type"] = d["SCHULTYP"].replace({"": None, "NA": None})
    d["cov_parent_education"] = pd.to_numeric(d["AUSBILDUNGELTERN"], errors="coerce")
    d["cov_university_plan"] = pd.to_numeric(d["ASPIRATION"], errors="coerce")
    covs = ['cov_age', 'cov_gender', 'cov_school_type', 'cov_parent_education', 'cov_university_plan']
    write("weinhandl_2026_ai_school_enj", d, [f"ENJ{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_pres", d, [f"PRES{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_choi", d, [f"CHOI{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_comp", d, [f"COMP{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_valu", d, [f"VALU{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_pass", d, [f"PASS{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_act", d, [f"ACT{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_cons", d, [f"CONS{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_inte", d, [f"INTE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_pr", d, [f"PR{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_pe", d, [f"PE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_ee", d, [f"EE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_si", d, [f"SI{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_fc", d, [f"FC{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_hm", d, [f"HM{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_hb", d, [f"HB{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_bi", d, [f"BI{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_ub", d, [f"UB{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_zyn", d, [f"ZYN{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_ang", d, [f"ANG{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("weinhandl_2026_ai_school_coge", d, [f"COGE{i}" for i in range(1, 6)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
