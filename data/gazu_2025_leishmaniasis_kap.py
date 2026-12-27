#!/usr/bin/env python3
# Source: https://doi.org/10.1038/s41598-025-30623-z
# DOI: 10.1038/s41598-025-30623-z
# Gazu, L., Zethu Nkosi, Z., & Kebede, N. (2025). Knowledge, attitude and preventive practice of cutaneous leishmaniasis in Sodo district, Ethiopia [Data set]. Scientific Reports. https://doi.org/10.1038/s41598-025-30623-z
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: first line under the headings, which holds the labels; questionnaire in Supplementary Table S1 of the article
# 424 residents of Sodo district, Ethiopia. Checklists: 1 mentioned, 0 not mentioned (the file has 2). 3 is not applicable and missing. The boxes "I do not know" and "other", the villages and the summary scores are not used. The household numbers repeat, so id is the row.
# Item text: shipped (labels in the data file, spelling after the questionnaire)
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import io
import os
import sys
import urllib.request
import zipfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "gazu_2025_leishmaniasis_kap")
FILES = {
    'data.xlsx': ('https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12789511/supplementaryFiles#41598_2025_30623_MOESM2_ESM.xlsx',
        '96323a862b8223bc981735e90c5eb60a8e75c7671e06e8f18b4ff815afed2c0f'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        url, member = url.split("#")
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = zipfile.ZipFile(io.BytesIO(r.read())).read(member)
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
    d = pd.read_excel(raw("data.xlsx"), sheet_name="Rawdata").iloc[1:].reset_index(drop=True)
    d.columns = [str(c).strip() for c in d.columns]
    assert len(d) == 424
    d["id"] = range(1, 425)
    d["cov_sex"] = pd.to_numeric(d["D2"], errors="coerce").map({1: "male", 2: "female"})
    d["cov_age_group"] = pd.to_numeric(d["D1"], errors="coerce").map({1: "18.0-24.4", 2: "24.5-34.4", 3: "34.5-44.4", 4: "44.5-54.4", 5: "over 54.5"})
    covs = ["cov_sex", "cov_age_group"]
    for name, items in (("signs", [f"K16.{i}" for i in range(1, 6)]), ("body_parts", [f"K17.{i}" for i in range(1, 8)]), ("breeding_places", [f"K22.{i}" for i in range(1, 8)]), ("treatments", [f"P37.{i}" for i in range(1, 7)]), ("prevention", [f"P39.{i}" for i in (1, 2, 3, 4, 5, 6, 7, 8, 9, 12)])):
        d[items] = d[items].apply(pd.to_numeric, errors="coerce").replace({2: 0, 3: None})
        write("gazu_2025_leishmaniasis_" + name, d, items, [0, 1], covs)


if __name__ == "__main__":
    main()
