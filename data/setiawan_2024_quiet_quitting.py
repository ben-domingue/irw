#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.28103255
# DOI: 10.6084/m9.figshare.28103255
# Setiawan, T., Riasnugrahani, M., & Theresia, E. (2024). Dataset quiet quitting intention and the questionnaire [Data set]. figshare. https://doi.org/10.6084/m9.figshare.28103255
# Data: RDataQQ_20241227_Figshare_.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://ndownloader.figshare.com/files/51395531
# 256 employees in six Indonesian cities, about half of them lecturers.
# The deposit holds some items already reversed, without saying so. Turned back to the answer given: tie3, tie4, cen4, aff2, aff3 (7 - x) and
# Lackini_qq3, Lackmot_qq1, Lackmot_qq2 (6 - x). Evidence: the file's totals add tie3, tie4, cen4, aff2 and both Lackmot items without reversing them;
# aff3 and Lackini_qq3 correlate positively with items worded the other way. cen2 is worded negatively too, but nothing shows how it is stored; it is left out.
# Turnover items are worded as staying and are as answered. The questionnaire prints 1-5 for sustainability, but the file holds 1-4 only.
# Quiet quitting intention (9 items, 1-5), turnover intention (4, 1-5), organizational sustainability (21, 1-4), relational well-being (25, 1-6),
# work engagement (UWES-9, 0-6), citizenship behaviour (4, 1-7), organizational identification (15, 1-6; two answers of 7 are left out). Totals and the two "quit" items are left out.
# Item Lackini_qq3 is answered never to always; the other two of its block are agreement. Ethnicity, religion and income are left out.
# cov_repeated_row marks later rows that repeat an earlier row's answers to all items of the tables below.
# Item text: quiet quitting shipped (Indonesian from the deposit's questionnaire; the original scale is CC BY). The other six not shipped -- wording is in
# the questionnaire and variable labels, but UWES is blocked and no grant was located for the others.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "setiawan_2024_quiet_quitting")
FILES = {
    'RDataQQ_20241227_Figshare_.sav': ('https://ndownloader.figshare.com/files/51395528',
        '3bc5a2bf46630df8c1a8b8f6442fa328ee4580116f78b44195f65acc8078fd4b'),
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
    import pyreadstat
    d, _ = pyreadstat.read_sav(raw("RDataQQ_20241227_Figshare_.sav"))
    assert len(d) == 256
    d = d.copy()
    d["id"] = range(1, 257)
    d["cov_age"] = d["Age"]
    d["cov_job"] = d["Job"].map({0: "lecturer", 1: "other"})
    d["cov_city"] = d["City"].map({1: "Bandung", 2: "Bekasi", 3: "Tangerang", 4: "Jakarta", 5: "Surabaya", 6: "Semarang"})
    pick = lambda *stems: [c for c in d.columns if c.startswith(stems)]
    sets = {"quiet_quitting": (pick("Lackini_", "Sep_", "Lackmot_"), 9, range(1, 6)), "turnover_intention": (pick("Turn"), 4, range(1, 6)),
            "org_sustainability": (pick("Pos_"), 21, range(1, 5)), "relational_wellbeing": (pick("Rwb_"), 25, range(1, 7)),
            "uwes9": (pick("we"), 9, range(7)), "ocb": (pick("ocb"), 4, range(1, 8)), "org_identification": ([c for c in pick("tie", "cen", "aff") if c != "cen2"], 15, range(1, 7))}
    undo = {"quiet_quitting": (["Lackini_qq3", "Lackmot_qq1", "Lackmot_qq2"], 6), "org_identification": (["tie3", "tie4", "cen4", "aff2", "aff3"], 7)}
    ALL = [c for cols, _, _ in sets.values() for c in cols]
    d["cov_repeated_row"] = repeated(d, ALL)
    for name, (cols, n, allowed) in sets.items():
        assert len(cols) == n, (name, cols)
        write(f"setiawan_2024_{name}", d, cols, list(allowed), ["cov_age", "cov_job", "cov_city", "cov_repeated_row"],
              *undo.get(name, ((), None)))


if __name__ == "__main__":
    main()
