#!/usr/bin/env python3
# Source: https://zenodo.org/records/24196755
# DOI: 10.5281/zenodo.24196755
# O'Donoghue, E. (2026). Curiosity Consortium Data [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24196755
# Data: data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: sheet Variables of the data file
# 326 adults did several curiosity tasks and answered questionnaires in one online session. In the headline task each person saw one of six pairings of headline and news type, so an item is a headline within a news type and version. Animal ratings are the five feelings for each of 16 pictures. The lottery task is not split further. Totals, the game string, dates, Qualtrics ids and comments are not used. One age over 100 is left out.
# Item text: shipped for the headline, image and trivia tables (sheet Variables). Not shipped for the animal, magic and lottery tables, whose descriptions do not name the picture, trick or lottery, nor for the published 5DCR, openness and Need for Cognition scales
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "odonoghue_2026_curiosity")
FILES = {
    'data.xlsx': ('https://zenodo.org/api/records/24196755/files/Curiosity%20Consortium%20Data%20FINAL.xlsx/content',
        'f91237d6e0f1744e326fd197721816b5e4ed3f711a70d8c9dfefe127c2ca2a14'),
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
    d = pd.read_excel(raw("data.xlsx"), sheet_name=0).replace(" ", None)
    assert len(d) == 326
    d["id"] = range(1, 327)
    d["cov_gender"] = d["Gender"]
    d["cov_age"] = d["Age"].where(d["Age"].between(18, 100))
    covs = ["cov_gender", "cov_age"]
    t, slider = "odonoghue_2026_", list(range(101))
    write(t + "headline_curiosity", d, [f"{a}{i}_c{c}" for c in range(1, 7) for a in ("break", "long") for i in (1, 2)], slider, covs)
    pics = [f"{a}{i}" for a in ("neg", "pos") for i in range(1, 11)]
    write(t + "image_curiosity", d, [p + "_curio" for p in pics], slider, covs)
    write(t + "image_choice", d, [p + "_choice" for p in pics], [0, 1], covs)
    write(t + "trivia_curiosity", d, [f"Curio_trivia{i}" for i in range(1, 31)], slider, covs)
    write(t + "trivia_confidence", d, [f"Conf_trivia{i}" for i in range(1, 31)], slider, covs)
    write(t + "animal_feelings", d, [c for c in d.columns if re.fullmatch(r"A\d_emotions_[a-z]+_[1-5]", c)], slider, covs)
    write(t + "magic_curiosity", d, [f"CurioMT_{i}_1" for i in range(1, 13)], slider, covs)
    write(t + "lottery_curiosity", d, [c for c in d.columns if c.startswith("Cur_")], slider, covs)
    write(t + "curiosity_5dcr", d, [f"Q_5DCS_{i}" for i in range(1, 25)], list(range(1, 8)), covs)
    write(t + "openness", d, [f"Openness_{i}" for i in range(1, 13)], list(range(1, 6)), covs)
    write(t + "need_for_cognition", d, [f"NCS_{i}" for i in range(1, 19)], list(range(1, 10)), covs)


if __name__ == "__main__":
    main()
