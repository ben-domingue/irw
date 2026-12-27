#!/usr/bin/env python3
# Source: https://zenodo.org/records/15238839
# DOI: 10.5281/zenodo.15238838
# Ul Haq, M. S., Jawed, D. N., Patel, N., Khan, W., Alamgir, A., Yamin, S., Anwar, R., Zaidi, T. H., & Khursheed, M. (2025). Exploring anxiety symptoms, coping strategies, and socio-demographic influences among myocardial infarction patients in a tertiary care setting. PLOS ONE, 20(5), e0323904. https://doi.org/10.1371/journal.pone.0323904
# Data: MI_responses_RAW.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Interviews with 203 patients. Coping items are named by their number, because the headings are whole sentences.
# Item text: not shipped -- published questionnaires (HAM-A, Brief COPE); the Brief COPE is held.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ulhaq_2025_mi")
FILES = {
    'MI_responses_RAW.xlsx': ('https://zenodo.org/api/records/15238839/files/MI%20responses%20RAW.xlsx/content',
        '7c8ffb2afd7839321ef544b53095440be44f6039bbe5dfcdec98f6bae3ce2fc5'),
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
    d = pd.read_excel(raw('MI_responses_RAW.xlsx'))
    k = d.columns.get_loc("Anxious mood")
    ham = list(d.columns[k:k + 14])
    assert ham[-1] == "Somatic (muscular)"
    cope = [c for c in d.columns if c.split(".")[0].isdigit()]
    assert len(cope) == 28
    d = d.rename(columns={c: "cope_" + c.split(".")[0] for c in cope})
    assert len(d) == 203
    d["id"] = range(1, 204)
    d["cov_gender"] = d["Gender"].str.lower()
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce")
    covs = ['cov_gender', 'cov_age']
    write("ulhaq_2025_mi_hama", d, ham, list(range(0, 5)), covs)
    write("ulhaq_2025_mi_cope", d, [f"cope_{i}" for i in range(1, 29)], list(range(1, 5)), covs)


if __name__ == "__main__":
    main()
