#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pclm.0001009.s009
# DOI: 10.1371/journal.pclm.0001009.s009
# Vujičić, M. D., Stankov, U., Dinić, B., Solarević, M., Pavluković, V., Lalić, D. Ć., Krejtz, K., Krejtz, I., Stasiak, I., Orero, P., Kranjac-Berisavljević, G., Mazaj, J., Impastato, C., Wilby, R. L., & Basarin, B. (2026). Climate anxiety at the intersection of vulnerability, exposure, and engagement. PLOS ONE, 5(12), e0001009. https://doi.org/10.1371/journal.pclm.0001009
# Data: pclm.0001009.s009.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Climate anxiety and GAD-7 answers run 0 (not at all) to 3 (nearly every day), experience 1 to 4, the others 1 to 5. The even items of the New Ecological Paradigm scale are worded against it; in the file they rise with the odd ones, so they had been turned, and they are returned to the answer given (6 - x). Mindfulness (18 items) is not built because it is not known which items had been turned; the nine true/false knowledge items are not built because the file does not say whether they are scored.
# Item text: not shipped -- published scales with no grant found; the file has item codes only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vujicic_2026_climate")
FILES = {
    'pclm.0001009.s009.xlsx': ('https://ndownloader.figshare.com/files/72500076',
        '219496f29b5a9da64bacf01be9af144124eb4319954797367a758eb3c137fcf6'),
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
    d = pd.read_excel(raw('pclm.0001009.s009.xlsx'))
    for i in range(2, 15, 2):
        d[f"PO{i}"] = 6 - d[f"PO{i}"]
    assert len(d) == 239
    d["id"] = range(1, 240)
    covs = []
    write("vujicic_2026_climate_hcas", d, [f"CCA{i}" for i in range(1, 14)], list(range(0, 4)), covs)
    write("vujicic_2026_climate_gad7", d, [f"GA{i}" for i in range(1, 8)], list(range(0, 4)), covs)
    write("vujicic_2026_climate_conspiracy", d, [f"CCCT{i}" for i in range(1, 8)], list(range(1, 6)), covs)
    write("vujicic_2026_climate_understanding", d, [f"SACU{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("vujicic_2026_climate_nep", d, [f"PO{i}" for i in range(1, 16)], list(range(1, 6)), covs)
    write("vujicic_2026_climate_behavior", d, [f"PEB{i}" for i in range(1, 14)], list(range(1, 6)), covs)
    write("vujicic_2026_climate_experience", d, [f"LCC{i}" for i in range(1, 6)], list(range(1, 5)), covs)
    write("vujicic_2026_climate_nature", d, [f"NR{i}" for i in range(1, 7)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
