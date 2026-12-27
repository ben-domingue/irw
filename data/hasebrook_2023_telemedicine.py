#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0280956
# DOI: 10.1371/journal.pone.0280956
# Hasebrook, J. P., Michalak, L., Kohnen, D., Metelmann, B., Metelmann, C., Brinkrolf, P., Flessa, S., & Hahnenkamp, K. (2023). Digital transition in rural emergency medicine: Impact of job satisfaction and workload on communication and technology acceptance. PLOS ONE, 18(1), e0280956. https://doi.org/10.1371/journal.pone.0280956
# Data: journal.pone.0280956.s006.sav
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 335 questionnaires from staff of hospitals and emergency services in rural Germany, 212 before and 123 after the project (wave 1, 2). The file does not say reliably who answered twice, so id is the questionnaire.
# Item text: not shipped -- the scales are adapted from published ones, with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "hasebrook_2023_telemedicine")
FILES = {
    'journal.pone.0280956.s006.sav': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0280956.s006',
        '8a8a418e90f8fe30b2e0f38938c69a68ac337ffcc345d3410b2bf6c0860d2c39'),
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
    d = pd.read_spss(raw('journal.pone.0280956.s006.sav'), convert_categoricals=False)
    assert len(d) == 335
    d["id"] = range(1, 336)
    d["wave"] = d["time"].astype(int)
    assert d["wave"].value_counts().to_dict() == {1: 212, 2: 123}
    N = "hasebrook_2023_telemedicine_"
    write(N + "acceptance", d, [f"TAM3.{i}" for i in list(range(1, 19)) + [22]], [1, 2, 3, 4], ["wave"])
    write(N + "knowledge", d, ["F_E_I", "F_E_O", "S_E_O", "M_E_O", "M_E_I", "S_I_I", "S_I_O", "M_I_O", "F_I_I", "M_I_I", "F_I_O", "S_E_I"], list(range(1, 7)), ["wave"])
    write(N + "sources", d, [c for c in d.columns if c.startswith("WQ_")], list(range(1, 7)), ["wave"])
    write(N + "satisfaction", d, [f"Zufr_{i:03d}" for i in range(1, 15)], list(range(1, 11)), ["wave"])
    write(N + "passive", d, [c for c in d.columns if c.startswith("WI_P_")], [1, 2, 3, 4, 5], ["wave"])


if __name__ == "__main__":
    main()
