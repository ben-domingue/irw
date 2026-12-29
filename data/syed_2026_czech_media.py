#!/usr/bin/env python3
# Source: https://zenodo.org/records/23529264
# DOI: 10.5281/zenodo.23529264
# Syed, A., Preiss, M., Grygarová, D., Podaná, Z., & Horáček, J. (2026). Digital media engagement and its relationship with depression severity. Frontiers in Psychology, 17, 1926446. https://doi.org/10.3389/fpsyg.2026.1926446
# Data: digital_media_depression_panel_data.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/23529264/files/README.md/content
# 3,097 members of the Czech National Panel, five waves: 2020, 2021, 2022, 2023 and 2025 (column endings n1, n2, n3, n4, n6). wave is 1 to 5; most people miss some waves, and the item set changes between waves.
# PHQ: the eight items of the depression questionnaire, 1-4 as stored (1 is the most frequent answer, not at all). Only five of them were asked in waves 3 and 4.
# Media effect: DOME items, 1-4. Media use: MEDI (channels) and MTYP (types of outlet), 1-6. Topics: RUB, interest in news topics, 1-4.
# The README says what each block asks but not what the ends of the media scales mean; the authors' reversed copies (_rev) show that the stored numbers of MEDI and DOME run from much to little. They are kept as stored.
# Columns ending in w are from other surveys of the panel and are not described; they are not used.
# Item text: not shipped -- the README describes the blocks, not the items; the PHQ wording is not in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "syed_2026_czech_media")
FILES = {
    'digital_media_depression_panel_data.csv': ('https://zenodo.org/api/records/23529264/files/digital_media_depression_panel_data.csv/content',
        '6d11d3646dc8982b026b764450eacef75d44217aa6df87daaec50d36e1bbb0e8'),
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
    d = pd.read_csv(raw("digital_media_depression_panel_data.csv"), dtype=str, encoding="utf-8-sig")
    assert len(d) == 3097 and d["respondentId"].is_unique
    d["id"] = range(1, 3098)
    endings = {1: "n1", 2: "n2", 3: "n3", 4: "n4", 5: "n6"}
    blocks = {"phq8": ("phq", range(1, 5)), "media_effect": ("dome", range(1, 5)), "media_use": ("medi|mtyp", range(1, 7)), "news_topics": ("rub", range(1, 5))}
    for name, (stem, values) in blocks.items():
        parts = []
        for wave, end in endings.items():
            found = {c: c[: -len(end) - 1] for c in d.columns if re.fullmatch(f"(?:{stem})\\d+_{end}", c)}
            x = d[["id"] + list(found)].rename(columns=found)
            x["wave"] = wave
            parts.append(x)
        wide = pd.concat(parts, ignore_index=True)
        items = [c for c in wide.columns if c not in ("id", "wave")]
        write("syed_2026_" + name, wide, items, list(values), ["wave"])


if __name__ == "__main__":
    main()
