#!/usr/bin/env python3
# Source: https://www.frontiersin.org/articles/10.3389/fpsyg.2021.745323/full
# DOI: 10.3389/fpsyg.2021.745323
# Ramolale, M., Malete, L., & Ju, U. (2021). Mediational Role of Mental Toughness on the Relationship Between Self-Efficacy and Prosocial/Antisocial Behavior in Elite Youth Sport. Frontiers in Psychology, 12, 745323. https://doi.org/10.3389/fpsyg.2021.745323
# Data: n_the_Relationship_Between_Self-Efficacy_and_Prosocial_Antisocial_Behavior_in_Elite_Youth_Sport.XLSX
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Young athletes at Centers for Sport Excellence in Botswana, 158 people, aged 14 to 20.
# General Self-Efficacy Scale, 10 items, 1-4; Sports Mental Toughness Questionnaire, 14 items, 1-5; prosocial and antisocial behaviour in sport, 20 items, 1-5.
# One value of 11 in the behaviour items is dropped. Sport and training covariates are codes without labels and are left out, as is the school.
# Item text: not shipped -- item numbers only; needs the published scales.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ramolale_2021_youth_sport")
FILES = {
    'n_the_Relationship_Between_Self-Efficacy_and_Prosocial_Antisocial_Behavior_in_Elite_Youth_Sport.XLSX': ('https://ndownloader.figshare.com/files/31094032',
        'e3ec41b7622fb1f7d1660cb89eeac733a13a018dc16ae2008969f8a218fde0dc'),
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
    d = pd.read_excel(raw('n_the_Relationship_Between_Self-Efficacy_and_Prosocial_Antisocial_Behavior_in_Elite_Youth_Sport.XLSX'))
    assert len(d) == 158 and d["ID"].is_unique
    d["id"] = d["ID"]
    d["cov_age"] = d["Age"]
    write("ramolale_2021_self_efficacy", d, [f"SE{i}" for i in range(1, 11)], [1, 2, 3, 4], ["cov_age"])
    write("ramolale_2021_mental_toughness", d, [f"MT{i}" for i in range(1, 15)], [1, 2, 3, 4, 5], ["cov_age"])
    write("ramolale_2021_pabss", d, [f"PAS{i}" for i in range(1, 21)], [1, 2, 3, 4, 5], ["cov_age"])


if __name__ == "__main__":
    main()
