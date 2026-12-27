#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35235940
# DOI: 10.6084/m9.figshare.35235940
# Chang, D. Y. (2026). Linking Values and Attitude to Plastic Avoidance Behavior: Tourists' Responses to Jeju Island's Disposable Cup Policy [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35235940
# Data: revised_raw_data_300_1106.xlsx
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Answers run 1 to 5. The file has 300 of the 400 answers the description mentions. The item codes are the Korean column names. The four group fit items (그룹적합성) do not hang together and are not built. The codes of gender, marriage, education and income are not explained and are not used.
# Item text: not shipped -- the scales are adapted from published ones, with no grant found; the file has item names only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "chang_2026_jeju")
FILES = {
    'revised_raw_data_300_1106.xlsx': ('https://ndownloader.figshare.com/files/72300688',
        'f079a55da915ddf0b86ba1bf9eec41c9ec14a6cd56209a2ef7cb536b60b10ad2'),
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
    d = pd.read_excel(raw('revised_raw_data_300_1106.xlsx'))
    assert len(d) == 300
    d["id"] = range(1, 301)
    d["cov_age"] = pd.to_numeric(d["나이"], errors="coerce")
    covs = ['cov_age']
    write("chang_2026_jeju_risk", d, [f"환경위험인식{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("chang_2026_jeju_problems", d, [f"환경문제{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("chang_2026_jeju_government", d, [f"정부실행{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("chang_2026_jeju_attitude", d, [f"태도{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("chang_2026_jeju_norm", d, [f"주관적규범{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("chang_2026_jeju_control", d, [f"지각된 행동통제{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("chang_2026_jeju_biospheric", d, [f"생물권 가치{i}" for i in range(1, 5)], list(range(1, 6)), covs)
    write("chang_2026_jeju_altruistic", d, [f"이타적 가치{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("chang_2026_jeju_hedonic", d, [f"쾌락적 가치{i}" for i in range(1, 4)], list(range(1, 6)), covs)
    write("chang_2026_jeju_egoistic", d, [f"이기적 가치{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("chang_2026_jeju_sustainable_intelligence", d, [f"지속가능성 지능{i}" for i in range(1, 6)], list(range(1, 6)), covs)
    write("chang_2026_jeju_avoidance", d, [f"회피행동{i}" for i in range(1, 5)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
