#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0146117
# DOI: 10.1371/journal.pone.0146117
# Rienstra, W., Blikman, T., Mensink, F. B., van Raay, J. J. A. M., Dijkstra, B., Bulstra, S. K., Stevens, M., & van den Akker-Scheek, I. (2015). The Modified painDETECT Questionnaire for Patients with Hip or Knee Osteoarthritis: Translation into Dutch, Cross-Cultural Adaptation and Reliability Assessment. PLOS ONE, 10(12), e0146117. https://doi.org/10.1371/journal.pone.0146117
# Data: journal.pone.0146117.s001.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 278 patients waiting for hip or knee replacement; 123 answered again (wave 2). The pain pattern and radiation questions are not used.
# mPDQ answers are 0 (never) to 5 (very strongly); pain intensity is 0 to 10. SF-36, KOOS or other scales are not in the file.
# Item text: not shipped -- a published questionnaire (painDETECT, modified for hip and knee); the variable labels are short names only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "rienstra_2015_mpdq")
FILES = {
    'journal.pone.0146117.s001.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0146117.s001',
        '7437f7087c264b07f6caa5fa8443c03ca25547b84c7b0f116b02723d2ed0bad3'),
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
    d = pd.read_spss(raw('journal.pone.0146117.s001.sav'), convert_categoricals=False)
    assert len(d) == 278
    d["id"] = range(1, 279)
    d["cov_age"] = d["age"]
    d["cov_gender"] = d["gender"].map({0: "male", 1: "female"})
    d["cov_bmi"] = d["BMI"]
    d["cov_joint"] = d["hip_or_knee"].map({0: "hip", 1: "knee"})
    covs = ["cov_age", "cov_gender", "cov_bmi", "cov_joint"]
    q = ["burning", "tingling", "lighttouch", "shooting", "coldwarm", "numbness", "lightpressure"]
    n = ["NRSnow", "NRShigh", "NRSaverage"]
    two = []
    for w, p in ((1, ""), (2, "repeat_")):
        x = d[["id"] + covs + [p + c for c in q + n]].rename(columns={p + c: c for c in q + n})
        x["wave"] = w
        two.append(x)
    x = pd.concat(two, ignore_index=True)
    write("rienstra_2015_mpdq", x, q, list(range(6)), ["wave"] + covs)
    write("rienstra_2015_mpdq_pain", x, n, list(range(11)), ["wave"] + covs)


if __name__ == "__main__":
    main()
