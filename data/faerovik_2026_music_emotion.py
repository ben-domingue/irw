#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30052507
# DOI: 10.6084/m9.figshare.30052507
# Færøvik, U., & Specht, K. (2026). Raw Survey Data Ulvhild Færøvik for Emotional Perception of Mode and Tempo [Data set]. figshare. https://doi.org/10.6084/m9.figshare.30052507
# Data: Raw_data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://doi.org/10.6084/m9.figshare.30052507
# 1,280 people rate short pieces of music and control sounds on three emotion scales (GEMS factors), 1-7. One table per scale; an item is a stimulus.
# Item codes: comp<composition>_<major|minor>_<beats per minute>; the source writes M for major and m for minor.
# NB, PN and WN are the source's names for three control sounds, V1-V3 the voices (sound_*, voice*).
# The source order is always sublimity, vitality, unease for each stimulus. One unease column is named UN_4m_120 twice; the first follows the
# 4m_100 ratings and is comp4_minor_100. The third male voice stimulus is left out: its column names do not say which scale is which.
# Item text: not shipped -- the stimuli are sounds, and the rating question is not in the deposit.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "faerovik_2026_music_emotion")
FILES = {
    'Raw_data.xlsx': ('https://ndownloader.figshare.com/files/63836628',
        'b8b426dd69ea1b692a3a40f7bcdffaa52f8ca9663810850b7f9155d24c334cc9'),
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
    d = pd.read_excel(raw("Raw_data.xlsx"))
    assert len(d) == 1280
    d["id"] = range(1, 1281)
    d["cov_age"] = d["age"]
    d["cov_gender"] = d["gender 2 = male"].map({1: "female", 2: "male"})
    d["cov_education"] = d["Education"].map({1: "none", 2: "basic (10 years)", 3: "high school (13 years)", 4: "higher education, bachelor or similar",
                                              5: "higher education, master or doctorate"})
    d["cov_musician"] = d["Musician"].map({0: "no", 1: "yes"})
    cols = list(d.columns[7:163])
    assert len(cols) == 156 and cols[0] == "Sublime_S" and cols[-1] == "UN_1M_60"
    sounds = {"n_b": "sound_nb", "pn": "sound_pn", "wn": "sound_wn", "v1_female": "voice1_f", "v1_male": "voice1_m",
              "v2_female": "voice2_f", "v2_male": "voice2_m", "v3_female": "voice3_f"}
    out = {"sublimity": {}, "vitality": {}, "unease": {}}
    for k in range(0, 156, 3):
        trio = cols[k:k + 3]
        if trio[2] == "UN_V3_male":
            continue
        if trio[0].endswith("_S"):
            code = {"Sublime": "test_sublime", "Uroende": "test_unease", "Vital": "test_vital"}[trio[0][:-2]]
        else:
            assert trio[0].lower().startswith("sub_") and trio[1].lower().startswith("vit") and trio[2].lower().startswith("un_"), trio
            code = trio[0][4:]
            if code[1] in "Mm" and code[0].isdigit():
                assert trio[1].split("_", 1)[1] == code, trio
                code = f"comp{code[0]}_{'major' if code[1] == 'M' else 'minor'}_{code[3:]}"
            else:
                code = sounds[code.lower()]
        for scale, col in zip(out, trio):
            out[scale][col] = code
    covs = ["cov_age", "cov_gender", "cov_education", "cov_musician"]
    for scale, items in out.items():
        assert len(items) == 51 and len(set(items.values())) == 51
        write("faerovik_2026_music_" + scale, d, items, [1, 2, 3, 4, 5, 6, 7], covs)


if __name__ == "__main__":
    main()
