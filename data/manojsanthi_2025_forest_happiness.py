#!/usr/bin/env python3
# Source: https://zenodo.org/records/17157949
# DOI: 10.5281/zenodo.17157949
# Manoj Santhi, S., & Tuittila, E.-S. (2025). Questionnaire survey response (close-ended responses) on human-forest relationship and perceived happiness in Finland [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17157949
# Data: Forest_happiness_survey_data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# People in Finland, 941 respondents to a survey on forests and happiness.
# wellbeing: 9 statements, 1 never, 2 rarely, 3 some of the time, 4 often, 5 all of the time.
# happy: how strongly 17 forest characteristics make the person happy, 1 not at all to 4 very strongly.
# unfavourable: how much 15 characteristics bother the person, 1 not at all to 4 very strongly; "I do not know" is left out as missing.
# visits: how often the person visits Finnish forests (F) and one chosen forest (C) in each season, 1 very rarely, if ever to 5 almost daily.
# Item codes are the block letter and the position in the block; the file's own column headings, which are the full statements, are in the item text table.
# Item text: shipped for happy, unfavourable and visits (column headings); wellbeing held -- its statements come from published scales (WHO-5 among them).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "manojsanthi_2025_forest_happiness")
FILES = {
    'Forest_happiness_survey_data.xlsx': ('https://zenodo.org/api/records/17157949/files/Forest%20happiness%20survey%20data.xlsx/content',
        '5e125b504bbd9edea2740bce94d488fe7acda728c4363c2462eba6326ace3b93'),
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
    d = pd.read_excel(raw("Forest_happiness_survey_data.xlsx"), header=None)
    head = d.iloc[1]
    d = d.iloc[2:].reset_index(drop=True)
    d = d[pd.to_numeric(d[0], errors="coerce").notna()].reset_index(drop=True)
    assert len(d) == 941
    d["id"] = range(1, len(d) + 1)
    d["cov_gender"] = d[139].astype(str).str.strip().str.lower().where(d[139].notna())
    often = {"never": 1, "rarely": 2, "some of the time": 3, "often": 4, "all of the time": 5}
    strong = {"not at all": 1, "to some extent": 2, "strongly": 3, "very strongly": 4, "i do not know": None}
    visit = {"very rarely, if ever": 1, "a few times during the season": 2, "once a week": 3, "a few times a week": 4, "almost daily": 5}


    def block(table, cols, first, last, codes, scale, allowed):
        assert head[cols[0]].strip() == first and head[cols[-1]].strip() == last, (head[cols[0]], head[cols[-1]])
        x = d[["id", "cov_gender"]].copy()
        for c, code in zip(cols, codes):
            s = d[c].astype("string").str.strip().str.lower()
            unknown = set(s.dropna()) - set(scale)
            assert not unknown, unknown
            x[code] = s.map(scale)
        write(table, x, list(codes), allowed, ["cov_gender"])


    block("manojsanthi_2025_wellbeing", range(97, 106), "I am satisfied with my life",
          "My life is centred around a set of core values and/or beliefs that give meaning to my life",
          [f"W{i}" for i in range(1, 10)], often, [1, 2, 3, 4, 5])
    block("manojsanthi_2025_forest_happy", range(106, 123), "Beautiful landscape", "Nearness to home or summer cottage",
          [f"H{i}" for i in range(1, 18)], strong, [1, 2, 3, 4])
    block("manojsanthi_2025_forest_unfavourable", range(124, 139), "The forest can be unaesthetic",
          "Moving inside the forest can be difficult", [f"U{i}" for i in range(1, 16)], strong, [1, 2, 3, 4])
    block("manojsanthi_2025_forest_visits", list(range(3, 7)) + list(range(64, 68)), "Summer", "Spring",
          [p + s for p in "FC" for s in ("_summer", "_autumn", "_winter", "_spring")], visit, [1, 2, 3, 4, 5])


if __name__ == "__main__":
    main()
