#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.280gb5mv2
# DOI: 10.5061/dryad.280gb5mv2
# Triplette, M. (2023). Commonly asked questions for lung cancer screening [Data set]. Dryad. https://doi.org/10.5061/dryad.280gb5mv2
# Data: data.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: README and the first line under the headings, which holds the questions
# People screened for lung cancer in Seattle who returned a survey; treat is 1 for those sent a sheet with commonly asked questions, 0 for usual care. Tick boxes per answer are put together to one answer, 1 strongly disagree to 4 strongly agree; two ticks for one statement are left out. The 14 statements on intrusion and avoidance are coded 0 not at all, 1 rarely, 2 sometimes, 3 often. Item codes are the position of the statement in its block. The questions on the sheet itself were answered by fewer than 100 people and are not used.
# Item text: shipped for the statements on the scan and the wishes for information (headings); not shipped for the Impact of Event Scale, no grant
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "triplette_2023_lung_screening")
FILES = {
    'data.csv': ('https://zenodo.org/api/records/10070265/files/CAQInterventionInUnd-PLOSOne_DATA_LABELS_2023-05-29_2118_2.csv/content',
        'cfadaa697a09d672770b8dd6c26800a60079ba1c5eb024aeb32d93d341f3f631'),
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
    d = pd.read_csv(raw("data.csv"), header=None, dtype=str)
    names = [" ".join(str(x).split()) for x in d.iloc[1]]
    d = d.iloc[2:].dropna(subset=[0]).reset_index(drop=True)
    assert len(d) == 410 and names[7].startswith("I understand the results") and names[95].startswith("I thought about it")
    out = pd.DataFrame({"id": range(1, len(d) + 1), "treat": d[1].map({"Treatment (CAQ)": 1, "Control": 0})})
    scale = ["Strongly Disagree", "Somewhat Disagree", "Somewhat Agree", "Strongly Agree"]
    def ticks(first, n, lead):
        for i in range(n):
            cols = range(first + 4 * i, first + 4 * i + 4)
            assert [names[c].split("(choice=")[1].rstrip(")") for c in cols] == scale and len({names[c].split(" (choice=")[0] for c in cols}) == 1
            on = d[list(cols)].eq("Checked")
            out[f"{lead}{i + 1}"] = (on * [1, 2, 3, 4]).sum(axis=1).where(on.sum(axis=1) == 1)
        return [f"{lead}{i + 1}" for i in range(n)]
    a, b = ticks(7, 11, "scan"), ticks(62, 8, "info")
    c = [f"event{i}" for i in range(1, 15)]
    for i, name in enumerate(c):
        out[name] = d[95 + i].str.strip().map({"Not At All": 0, "Rarely": 1, "Sometimes": 2, "Often": 3})
    write("triplette_2023_scan_understanding", out, a, [1, 2, 3, 4], ["treat"])
    write("triplette_2023_information_wishes", out, b, [1, 2, 3, 4], ["treat"])
    write("triplette_2023_impact_of_event", out, c, [0, 1, 2, 3], ["treat"])


if __name__ == "__main__":
    main()
