#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0354807
# DOI: 10.1371/journal.pone.0354807
# Itani, R., Al Rawass, R., Tlayss, D., Al Zarif, F., Domiati, S., Alaeddine, C., Abdallah, M., & Hayouk, R. (2026). Prevalence, risk factors, and management practices of premenstrual syndrome among female university students in Lebanon: An observational cross-sectional study. PLOS ONE, 21(7), e0354807. https://doi.org/10.1371/journal.pone.0354807
# Data: journal.pone.0354807.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 1,338 women at universities in Lebanon; the survey was in English.
# Item text: not shipped -- published questionnaires (PSST, Bergen Social Media Addiction Scale, PSS-4); their wording is in the column headings of the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "itani_2026_pms")
FILES = {
    'journal.pone.0354807.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0354807.s002',
        'c99270d85855aee7bc020a38f780a86bdabd458a2ee83b57cb266a0c2a71d07b'),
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
    d = pd.read_excel(raw('journal.pone.0354807.s002.xlsx'))
    assert len(d) == 1338
    d["id"] = range(1, 1339)
    d["cov_age"] = d["Age (years)"]
    sev = {"Not all all": 0, "Not at all": 0, "Mild": 1, "Moderate": 2, "Severe": 3}
    col = lambda s: [c for c in d.columns if s in str(c)]
    for name, key, n, m, allowed in (("psst_symptoms", "Do you experience any of the following symptoms before your period", 14, sev, [0, 1, 2, 3]),
                                     ("psst_impairment", "Interference with life", 5, sev, [0, 1, 2, 3]),
                                     ("bsmas", "Social Media Addiction Scale", 6, {"Very rarely": 1, "Rarely": 2, "Sometimes": 3, "Often": 4, "Very often": 5}, [1, 2, 3, 4, 5]),
                                     ("pss4", "Stress scale", 4, {"Never": 0, "Almost Never": 1, "Sometimes": 2, "Fairly Often": 3, "Very Often": 4}, [0, 1, 2, 3, 4])):
        c = col(key)
        assert len(c) == n, (key, len(c))
        x = pd.DataFrame({f"{name.split('_')[-1]}_{i}": d[k].map(m) for i, k in enumerate(c, 1)})
        assert x.notna().sum().sum() == d[c].notna().sum().sum(), key
        items = list(x.columns)
        write("itani_2026_pms_" + name, x.assign(id=d["id"], cov_age=d["cov_age"]), items, allowed, ["cov_age"])


if __name__ == "__main__":
    main()
