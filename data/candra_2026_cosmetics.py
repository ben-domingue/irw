#!/usr/bin/env python3
# Source: https://zenodo.org/records/18928444
# DOI: 10.5281/zenodo.18928444
# Candra, C. F., & Rosidah, R. (2026). Kuisioner Survey The Digital Pathway: E-WOM Moderation on Brand Knowledge, Positioning and Repurchase Intention [Data set]. Zenodo. https://doi.org/10.5281/zenodo.18928444
# Data: Kuisioner_Survei_Survei_Pengaruh_E-WOM_Brand_Positioning_dan_Pengetahuan_Produk_terhadap_Minat_Beli_Kosmetik_Ramah_Lingkungan.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 183 people, 15 numbered questions. The title names the four constructs and the questions fall into them in order (1-4, 5-8, 9-11, 12-15). The codes are ours: BP, BK, EWOM, RI plus the position in the block.
# The brand, the platform, place and spending are not used.
# The deposit does not say which end of the scale is agreement.
# Item text: shipped (column headings in Indonesian; the English is ours).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "candra_2026_cosmetics")
FILES = {
    'Kuisioner_Survei_Survei_Pengaruh_E-WOM_Brand_Positioning_dan_Pengetahuan_Produk_terhadap_Minat_Beli_Kosmetik_Ramah_Lingkungan.xlsx': ('https://zenodo.org/api/records/18928444/files/Kuisioner%20Survei%20Survei%20Pengaruh%20E-WOM,%20Brand%20Positioning,%20dan%20Pengetahuan%20Produk%20terhadap%20Minat%20Beli%20Kosmetik%20Ramah%20Lingkungan.xlsx/content',
        '70d2effb9044ebf822cea72172df6c2a8b60dbf5407d98ab55b665043d1fc727'),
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
    d = pd.read_excel(raw('Kuisioner_Survei_Survei_Pengaruh_E-WOM_Brand_Positioning_dan_Pengetahuan_Produk_terhadap_Minat_Beli_Kosmetik_Ramah_Lingkungan.xlsx'))
    d.columns = [str(c).strip() for c in d.columns]
    heads = list(d.columns[8:23])
    assert [int(h.split(".")[0]) for h in heads] == list(range(1, 16))
    codes = [f"{p}{i}" for p, n in (("BP", 4), ("BK", 4), ("EWOM", 3), ("RI", 4)) for i in range(1, n + 1)]
    d = d.rename(columns=dict(zip(heads, codes)))
    assert len(d) == 183
    d["id"] = range(1, 184)
    d["cov_gender"] = d["Jenis Kelamin"].map({"Perempuan": "female", "Laki-laki": "male"})
    d["cov_age"] = d["Usia"].astype(str).str.replace("\u2013", "-")
    scales = {
        'brand_positioning': [f"BP{i}" for i in range(1, 5)],
        'brand_knowledge': [f"BK{i}" for i in range(1, 5)],
        'ewom': [f"EWOM{i}" for i in range(1, 4)],
        'repurchase': [f"RI{i}" for i in range(1, 5)],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_gender', 'cov_age']
    for name, items in scales.items():
        write("candra_2026_cosmetics_" + name, d, items, list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
