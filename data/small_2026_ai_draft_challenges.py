#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.1vhhmgr9q
# DOI: 10.5061/dryad.1vhhmgr9q
# Small, W. R., You, J. G., Kim, E., Pope, Z., Wiesenfeld, B., Subramanian, C. R., Alsentzer, E., Kahl, N., Frieden, M., Patel, M., Chang, A., Rosen, E. L., Palakurty, S. H., Pfeffer, M. A., Sharp, C., Mishuris, R. G., Testa, P., Mann, D., Garcia, P., & Ma, S. P. (2026). Anonymized data for health system experiences with using artificial intelligence-generated draft replies to patient messages [Data set]. Dryad. https://doi.org/10.5061/dryad.1vhhmgr9q
# Data: data.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: README of the deposit
# 105 leaders and staff of health systems, almost all in the United States, that use drafts written by artificial intelligence to answer patient messages. The ratings of outcomes are left out: most were marked not measured.
# Item text: shipped (README)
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "small_2026_ai_draft_challenges")
FILES = {
    'data.csv': ('https://datadryad.org/api/v2/files/5091141/download',
        '5ef804243e244864e3525ce7f48a0ce95c057363c52dfdd8705261de72334c16'),
}


def raw(name):
    """Download once (Dryad needs an API token in DRYAD_TOKEN), check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0", "Authorization": "Bearer " + os.environ["DRYAD_TOKEN"]})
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
    d = pd.read_csv(raw("data.csv"))
    assert len(d) == 105
    d["id"] = range(1, 106)
    d["cov_role"] = d["Role_Revised"]
    items = {c: c.replace("Imp_challenge_", "") for c in d.columns if c.startswith("Imp_challenge_")}
    assert len(items) == 10
    write("small_2026_ai_draft_challenges", d, items, [1, 2, 3, 4, 5, 6, 7], ["cov_role"])


if __name__ == "__main__":
    main()
