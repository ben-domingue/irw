#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/FreKAQAr_Data/28997486
# DOI: 10.6084/m9.figshare.28997486
# Madi, M., Hamzeh, H., Abujaber, S., & Altubasi, I. (2025). Translation, cross-cultural adaptation and psychometric properties of the Arabic version of the Fremantle Knee Awareness Questionnaire in people with knee osteoarthritis. PLOS ONE, 20(7), e0328228. https://doi.org/10.1371/journal.pone.0328228
# Data: FKAQAr-EnGData.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 197 people with knee osteoarthritis; 70 answered again (wave 2). Nine items, 0 to 4; they add up to the total in the file.
# The ID numbers of the second round do not agree with the rows of the first, so the people are matched by age, sex, weight and height, which together point to one person in the first round for 65 of the 70 (one of them has two, and the nearer ID number is taken). The second answers of the other five are not used.
# Item text: not shipped -- a published questionnaire (Fremantle Knee Awareness Questionnaire); the columns are numbered only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "madi_2025_frekaq")
FILES = {
    'FKAQAr-EnGData.xlsx': ('https://ndownloader.figshare.com/files/54773348',
        '067af6b20c076dabea0014d9ed88a826ff50a604ae6e7fc238a0db6e33805ac6'),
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
    d = pd.read_excel(raw('FKAQAr-EnGData.xlsx'), sheet_name='FKAQArSTAGE2')
    assert len(d) == 267
    total = d.columns.get_loc("FKPQtotal")
    items = {c: f"FreKAQ_{i}" for i, c in enumerate(d.columns[total - 9:total], 1)}
    assert (d[list(items)].sum(axis=1) == d["FKPQtotal"]).all()
    first = d[d["Timestamp"] == 1].reset_index(drop=True)
    again = d[d["Timestamp"] == 2].reset_index(drop=True)
    first["id"] = range(1, 198)
    same = ["A", "B", "W", "H"]
    pairs = again.reset_index().merge(first[same + ["id"]].dropna(), on=same)
    pairs = pairs.assign(gap=(pairs["id"] - pairs["ID"]).abs()).sort_values("gap").drop_duplicates("index")
    assert len(pairs) == 65 and pairs["id"].is_unique
    again = again.loc[pairs["index"]].assign(id=pairs["id"].to_numpy())
    first["wave"], again["wave"] = 1, 2
    d = pd.concat([first, again], ignore_index=True)
    d["cov_age"] = d["A"]
    d["cov_sex_code"] = d["B"]
    write("madi_2025_frekaq", d, items, [0, 1, 2, 3, 4], ["wave", "cov_age", "cov_sex_code"])


if __name__ == "__main__":
    main()
