#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30811731
# DOI: 10.6084/m9.figshare.30811731
# Zhao, X., Liu, W., Yue, S., Chen, J., Xia, D., Bing, K., Xia, X., & Wang, K. (2025). Factors influencing medical students’ adoption of AI educational agents: an extended UTAUT model. PLOS ONE, 25(1), 1678. https://doi.org/10.1186/s12909-025-08234-z
# Data: 12909_2025_8234_MOESM3_ESM.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Answers run 1 to 5. Enjoyment (items 19 and 20) and trialability (27 and 28) have two items each and are not built. The total is not used.
# The file has the wording as column headings; the item codes are ours: a prefix for the construct and the position in the block of the questionnaire.
# Item text: not shipped -- the Chinese wording in the column headings is adapted from published technology acceptance scales, with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "zhao_2025_medical_agent")
FILES = {
    '12909_2025_8234_MOESM3_ESM.xlsx': ('https://ndownloader.figshare.com/files/60154335',
        'aacc260ca2ffac2634d7651824e465ef781ee2065f8cea99ce0fc53f51607d53'),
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
    d = pd.read_excel(raw('12909_2025_8234_MOESM3_ESM.xlsx'))
    new = {start + i: f"{p}{i + 1}" for p, start, n in [('PE', 2, 3), ('EE', 5, 5), ('SI', 10, 3), ('FC', 13, 4), ('PR', 17, 3), ('TR', 22, 3), ('BI', 25, 3)] for i in range(n)}
    d.columns = [new.get(i, str(c).strip()) for i, c in enumerate(d.columns)]
    assert len(d) == 155
    d["id"] = range(1, 156)
    covs = []
    write("zhao_2025_medical_agent_pe", d, [f"PE{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("zhao_2025_medical_agent_ee", d, [f"EE{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("zhao_2025_medical_agent_si", d, [f"SI{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("zhao_2025_medical_agent_fc", d, [f"FC{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("zhao_2025_medical_agent_risk", d, [f"PR{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("zhao_2025_medical_agent_trust", d, [f"TR{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("zhao_2025_medical_agent_intention", d, [f"BI{i}" for i in range(1, 4)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
