#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/The_efficacy_of_Life_Review_Therapy_combined_with_Memory_Specificity_Training_LRT-MST_targeting_cancer_patients_in_palliative_Care_a_Randomized_Controlled_Trial/5632201
# DOI: 10.6084/m9.figshare.5632201
# Kleijn, G., Lissenberg-Witte, B. I., Bohlmeijer, E. T., Steunenberg, B., Knipscheer-Kuijpers, K., Willemsen, V., Becker, A., Smit, E. F., Eeltink, C. M., Bruynzeel, A. M. E., van der Vorst, M., de Bree, R., Leemans, C. R., van den Brekel, M. W. M., Cuijpers, P., & Verdonck-de Leeuw, I. M. (2018). The efficacy of Life Review Therapy combined with Memory Specificity Training (LRT-MST) targeting cancer patients in palliative care: A randomized controlled trial. PLOS ONE, 13(5), e0197277. https://doi.org/10.1371/journal.pone.0197277
# Data: data_public_RCT_LRT-MST.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 107 patients with incurable cancer in the Netherlands, in a trial of life review therapy. wave is 1 before, 2 after and 3 at follow-up. treat is 1 for the therapy and 0 for the control group.
# NEIS is 1 (strongly disagree) to 6 (strongly agree); HADS items are stored 1 to 4 in the order of the options.
# Item text: not shipped -- published questionnaires with no grant found (NEIS, HADS); the file has item numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kleijn_2018_neis")
FILES = {
    'data_public_RCT_LRT-MST.sav': ('https://ndownloader.figshare.com/files/9861046',
        '6cb5b17f62771d266c07bc142eb4e91aa2733f29c2e53f4e109366f78e36843a'),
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
    d = pd.read_spss(raw('data_public_RCT_LRT-MST.sav'), convert_categoricals=False)
    assert len(d) == 275
    d["id"] = d["PIN"].astype(int)
    d["wave"] = d["assessment"].astype(int)
    d["treat"] = d["group"].map({1: 1, 2: 0})
    base = d.sort_values("wave").groupby("id")[["age", "gender"]].first()
    d["cov_age"] = d["id"].map(base["age"])
    d["cov_gender"] = d["id"].map(base["gender"]).map({1: "male", 2: "female"})
    covs = ["wave", "treat", "cov_age", "cov_gender"]
    write("kleijn_2018_neis", d, [f"NEIS{i}" for i in range(1, 16)], [1, 2, 3, 4, 5, 6], covs)
    write("kleijn_2018_hads", d, [f"HADS{i}" for i in range(1, 15)], [1, 2, 3, 4], covs)


if __name__ == "__main__":
    main()
