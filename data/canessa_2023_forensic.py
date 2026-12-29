#!/usr/bin/env python3
# Source: https://zenodo.org/records/4442372
# DOI: 10.5281/zenodo.4442372
# Canessa, N., Iozzino, L., Andreose, S., Castelletti, L., Conte, G., Dvorak, A., Ferrari, C., Heitzman, J., Macis, A., Markiewicz, I., Mattavelli, G., Nicolò, G., Picchioni, M., Restuccia, G., Rivellini, G., Teti, F., & de Girolamo, G. (2023). RISK aversion in Italian forensic and non-forensic patients with schizophrenia spectrum disorders. PLOS ONE, 18(7), e0289152. https://doi.org/10.1371/journal.pone.0289152
# Data: EUV_DB_all.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 398 patients. MISS is a blank. PANSS is a rating by a clinician and is coded from 0 in this file. The file has patient codes with a centre number, dates of forms and details of offences; none of these is kept, and the other scales of the file are not used.
# Item text: not shipped -- published instruments (the PANSS is sold); the headings are short names.
# PII: no names, dates of birth or addresses; the patient codes are replaced by the row position.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "canessa_2023_forensic")
FILES = {
    'EUV_DB_all.csv': ('https://zenodo.org/api/records/4442372/files/EUV_DB_all.csv/content',
        'f940797080a0783d47d6d921faf68d40e4fda5c0cfd4085e8e24b3cfabe4230c'),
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
    d = pd.read_csv(raw('EUV_DB_all.csv'), encoding="latin-1", sep=None, engine="python")
    assert len(d) == 398
    d["id"] = range(1, 399)
    d["cov_forensic"] = d["PIF_01_Type_of_subject"]
    d["cov_gender_code"] = d["PIF_02_Gender"]
    d["cov_age"] = d["PIF_03_Age"]
    covs = ['cov_forensic', 'cov_gender_code', 'cov_age']
    write("canessa_2023_forensic_panss", d, [c for c in d.columns if c.startswith("PANSS")], list(range(0, 7)), covs)
    write("canessa_2023_forensic_whodas", d, [c for c in d.columns if c.startswith("WHODAS_S")], list(range(0, 5)), covs)


if __name__ == "__main__":
    main()
