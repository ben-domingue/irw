#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0316190
# DOI: 10.1371/journal.pone.0316190
# Geiger, G., Opladen, V., Vivell, M. B., Vocks, S., & Hartmann, A. S. (2024). Longer-term consequences of increased body checking in women at risk for eating disorders–a naturalistic experimental online study. PLOS ONE, 19(12), e0316190. https://doi.org/10.1371/journal.pone.0316190
# Data: journal.pone.0316190.s006.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 179 women who checked their body at their usual rate and at three times that rate, three days each, in random order.
# Waves 1 to 6 are the file's time points t0 to t5. cov_group and cov_sequence are the file's codes (body concern group; order of the two conditions).
# The depression items are stored 1 to 4. The affect questionnaire offered a sixth option by mistake to the first cohort; the article joins it to 5 and so does the script. The other answers are as given, not reversed.
# The participant's self-made code is replaced by the row position; the free text on illness and medicine is dropped.
# Item text: not shipped -- codes only; the scales are published instruments with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "geiger_2024_bodychecking")
FILES = {
    'journal.pone.0316190.s006.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0316190.s006',
        'c2ffccc5ab30b29fbdb3693b398f4f3e4eea9dd16e391e2bdd108e38cce353e1'),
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
    d = pd.read_csv(raw('journal.pone.0316190.s006.csv'), sep=None, engine="python", encoding_errors="replace")
    assert len(d) == 179
    d["id"] = range(1, 180)
    d["cov_age"] = d["Age"]
    d["cov_group"] = d["Group"]
    d["cov_sequence"] = d["Sequence"]
    covs = ["cov_age", "cov_group", "cov_sequence"]
    write("geiger_2024_bodychecking_edeq", d, [f"EDEQ_{i:02d}" for i in range(1, 23)], list(range(1, 8)), covs)
    write("geiger_2024_bodychecking_uncertainty", d, [f"UGTS_{i:02d}" for i in range(1, 9)], list(range(1, 7)), covs)
    panas = [c for c in d.columns if "_PANAS_" in c]
    d[panas] = d[panas].replace(6, 5)  # 6 was a wrongly offered sixth option, joined to 5 as in the article
    parts = []
    for t in range(6):
        e = d[["id"] + covs + [c for c in d.columns if c.startswith(f"t{t}_") and "_BC_" not in c]].copy()
        e.columns = [c[3:] if c.startswith(f"t{t}_") else c for c in e.columns]
        e["wave"] = t + 1
        parts.append(e)
    long = pd.concat(parts, ignore_index=True)
    covs = ["wave"] + covs
    write("geiger_2024_bodychecking_eating", long, [f"EDI_{i:02d}" for i in range(1, 15)], list(range(1, 7)), covs)
    write("geiger_2024_bodychecking_body_image", long, [f"BISS_{i:02d}" for i in range(1, 7)], list(range(1, 10)), covs)
    write("geiger_2024_bodychecking_depression", long, [f"PHQ_{i:02d}" for i in range(1, 10)], list(range(1, 5)), covs)
    write("geiger_2024_bodychecking_affect", long, [f"PANAS_{i:02d}" for i in range(1, 21)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
