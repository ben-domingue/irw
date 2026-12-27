#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Residents_Burnout_Full_data_edited_xlsx/27287361
# DOI: 10.6084/m9.figshare.27287361
# Mobarak, H., Haddad, C., Salameh, P., Towair, E., El Khoury-Malhame, M., & Chatila, R. (2024). The relationship between self-determination and burnout: Mental health outcomes in medical residents. PLOS ONE, 19(12), e0308897. https://doi.org/10.1371/journal.pone.0308897
# Data: Residents_Burnout_Full_data_edited.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 110 residents. The column headings are run-together sentences, so items are named by block and position in the block. In the needs and lifestyle blocks 0 is a blank. Year of birth is not used.
# Item text: not shipped -- published questionnaires with no grant found (MBI is sold; BPNSFS); the PHQ-4 wording is in the headings, without its answer options.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "mobarak_2024_residents")
FILES = {
    'Residents_Burnout_Full_data_edited.xlsx': ('https://ndownloader.figshare.com/files/49948995',
        'f1bff03fd0fcfed0526ece1b6f8bcfb3a11e30fb2a5a5516d7a08145e66b942d'),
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
    d = pd.read_excel(raw('Residents_Burnout_Full_data_edited.xlsx'))
    d = d[d["@2Gender"].notna()].reset_index(drop=True)
    start = {"stressor": ("@1HowoftendoyouinteractwithpatientswhoareCOVIDpositive", 15), "mbi": ("@1Ifeelemotionallydrainedtodomywork", 22),
             "phq4": ("Feelingnervousanxiousoronedge", 4), "motivation": ("Togettheapprovalofothers", 9),
             "needs": ("@1.IfeelasenseofchoiceandfreedominthethingsIundertake", 24), "lifestyle": ("@1.sleptenoughhourseverynight", 11)}
    names = {}
    for block, (first, n) in start.items():
        k = d.columns.get_loc(first)
        names.update({c: f"{block}_{i}" for i, c in enumerate(d.columns[k:k + n], 1)})
    assert len(names) == 85
    d = d.rename(columns=names)
    assert len(d) == 110
    d["id"] = range(1, 111)
    d["cov_gender"] = d["@2Gender"].str.lower()
    d["cov_age"] = d["Age"]
    covs = ['cov_gender', 'cov_age']
    write("mobarak_2024_residents_burnout", d, [f"mbi_{i}" for i in range(1, 23)], list(range(0, 7)), covs)
    write("mobarak_2024_residents_phq4", d, [f"phq4_{i}" for i in range(1, 5)], list(range(0, 4)), covs)
    write("mobarak_2024_residents_motivation", d, [f"motivation_{i}" for i in range(1, 10)], list(range(1, 8)), covs)
    write("mobarak_2024_residents_needs", d, [f"needs_{i}" for i in range(1, 25)], list(range(1, 6)), covs)
    write("mobarak_2024_residents_lifestyle", d, [f"lifestyle_{i}" for i in range(1, 12)], list(range(1, 8)), covs)
    write("mobarak_2024_residents_stressors", d, [f"stressor_{i}" for i in range(1, 16)], list(range(0, 11)), covs)


if __name__ == "__main__":
    main()
