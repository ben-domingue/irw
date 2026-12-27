#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0152744
# DOI: 10.1371/journal.pone.0152744
# Gideon, N., Hawkes, N., Mond, J., Saunders, R., Tchanturia, K., & Serpell, L. (2016). Development and Psychometric Validation of the EDE-QS, a 12 Item Short Form of the Eating Disorder Examination Questionnaire (EDE-Q) [Data set]. PLOS ONE. https://doi.org/10.1371/journal.pone.0152744
# Data: S3.xlsx, S4.xls
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Study 1 (S3, 489 people with an eating disorder, EDE-Q only) and study 2 (S4, 559 people from the community and from an eating disorder charity). ids run on across the studies. Questions 13 to 18 of the EDE-Q ask for counts and are not in the item set. Items 3, 4 and 26 of the WHOQOL-BREF were already reversed in the file (they rise with overall quality of life) and are returned to the answer given. The 12-item short form was answered again by part of study 2 (wave 2).
# Item text: not shipped -- published scales; S1 and S2 of the article print the EDE-QS itself, for which no grant beyond the article was found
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gideon_2016_edeqs")
FILES = {
    'S3.xlsx': ('https://ndownloader.figshare.com/files/13359932',
        '42453615348d2de281dbb482f6168d3698dcc2cc5c7d0ebed9df750361104d57'),
    'S4.xls': ('https://ndownloader.figshare.com/files/13359938',
        'cca8f09bb880f8f894f11c97886187fe03de01abe5fbf25f1478969a42d0569b'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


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
    a, d = pd.read_excel(raw("S3.xlsx")), pd.read_excel(raw("S4.xls"))
    assert (len(a), len(d)) == (489, 559)
    a, d = a.where(a != 999), d.where(d != 999)
    a["id"], d["id"] = range(1, 490), range(490, 490 + 559)
    nums = list(range(1, 13)) + list(range(19, 29))
    a = a.rename(columns={f"Item_{i}": f"EDE_Q_{i}" for i in nums})
    a["cov_study"], d["cov_study"] = "study 1", "study 2"
    d["cov_current_eating_disorder"] = d["current_ED"]
    items = [f"EDE_Q_{i}" for i in nums]
    write("gideon_2016_edeqs_edeq", pd.concat([a[["id", "cov_study"] + items], d[["id", "cov_study"] + items]], ignore_index=True), items, list(range(7)), ["cov_study"])
    covs = ["cov_current_eating_disorder"]
    names = [f"EDEQS_{i}" for i in range(1, 13)]
    first, again = d.assign(wave=1), d.assign(wave=2)
    for c in names:
        again[c] = d[c + "retest"]
    write("gideon_2016_edeqs_short", pd.concat([first, again], ignore_index=True), names, [0, 1, 2, 3], ["wave"] + covs)
    write("gideon_2016_edeqs_cia", d, [f"CIA_{i}" for i in range(1, 17)], [0, 1, 2, 3], covs)
    write("gideon_2016_edeqs_gad7", d, [f"GAD7_{i}" for i in range(1, 8)], [0, 1, 2, 3], covs)
    write("gideon_2016_edeqs_phq9", d, [f"PHQ9_{i}" for i in range(1, 10)], [0, 1, 2, 3], covs)
    write("gideon_2016_edeqs_scoff", d, [f"SCOFF_{i}" for i in range(1, 6)], [0, 1], covs)
    q = [f"WHOQ_{i}" for i in range(1, 27)]
    write("gideon_2016_edeqs_whoqol", d, q, [1, 2, 3, 4, 5], covs, undo=["WHOQ_3", "WHOQ_4", "WHOQ_26"], top=6)


if __name__ == "__main__":
    main()
