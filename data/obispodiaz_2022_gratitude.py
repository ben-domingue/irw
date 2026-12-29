#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.20806228
# DOI: 10.6084/m9.figshare.20806228
# Obispo Díaz, B., Tura, M. C. S., & Espinosa, V. F. (2022). Obispo-Díaz, et al. (2021). The emotion of gratitude as a mediator between subjective happiness, positive and negative affects and satisfaction with life in an adults Spanish sample. sav [Data set]. figshare. https://doi.org/10.6084/m9.figshare.20806228
# Data: Obispo-Díaz_et_al._Gratitud.sav
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Gratitude, life satisfaction and happiness answers run 1 to 7, GHQ-12 0 to 3 as scored in the file, affect 1 to 5. The negative gratitude items (3 and 6) and happiness item 4 are as given; the reversed copies are not used. An age of 0 is missing. The region is not used.
# Item text: not shipped -- published scales whose owners reserve rights or give no grant; the variable labels have the Spanish wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "obispodiaz_2022_gratitude")
FILES = {
    'Obispo-Díaz_et_al._Gratitud.sav': ('https://ndownloader.figshare.com/files/37062703',
        '82348836ea8503d479fab706442542987b9b9796f37dcbd329e7c3ffd71f1ba6'),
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
    d = pd.read_spss(raw('Obispo-Díaz_et_al._Gratitud.sav'), convert_categoricals=False)
    assert len(d) == 1537
    d["id"] = range(1, 1538)
    d["cov_gender"] = d["SEXO"].map({1.0: 'female', 2.0: 'male', 3.0: 'other'})
    d["cov_age"] = d["EDAD"].where(d["EDAD"] > 0)
    covs = ['cov_gender', 'cov_age']
    write("obispodiaz_2022_gratitude_gq6", d, [f"CQ6_{i}" for i in range(1, 7)], list(range(1, 8)), covs)
    write("obispodiaz_2022_gratitude_swls", d, [f"SWLS_{i}" for i in range(1, 6)], list(range(1, 8)), covs)
    write("obispodiaz_2022_gratitude_shs", d, [f"SHS_{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("obispodiaz_2022_gratitude_ghq12", d, [f"GHQ12_{i}" for i in range(1, 13)], list(range(0, 4)), covs)
    write("obispodiaz_2022_gratitude_panas", d, [c for c in d.columns if c.startswith("PANAS_") and c[-2:] in ("_p", "_n")], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
