#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpsyg.2021.770891
# DOI: 10.3389/fpsyg.2021.770891
# Bacchini, D., De Angelis, G., Dragone, M., Esposito, C., & Affuso, G. (2021). Individual and Environmental Correlates of Adolescents’ Moral Decision-Making in Moral Dilemmas. Frontiers in Psychology, 12, 770891. https://doi.org/10.3389/fpsyg.2021.770891
# Data: _Individual_and_Environmental_Correlates_of_Adolescents_Moral_Decision-Making_in_Moral_Dilemmas.XLSX
# License: CC BY 4.0 (article licence; the data file is the article's own supplementary material)
# Codebook: none
# Italian adolescents, 984 rows. Six questionnaires, one table each, as answered (the file's reversed copies, ending in r, are not used):
# callous-unemotional traits (24 items, 1-4), temperament (36, 1-5), mother and father acceptance and rejection (24 each, 1-4), moral disengagement (23, 1-5; item 11 is not in the file), values (21, 1-6).
# 99 is missing. The few fractional answers equal the item's mean, so they are fills for missing answers; they are dropped.
# (eatq_26 has 3.39 in five cells where the item's mean is 2.39; dropped too.)
# Left out: exposure to violence, whose items the deposit does not identify, and the two moral dilemmas.
# Sex is coded 1/2 without a key and is left out.
# Item text: not shipped -- item numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bacchini_2021_adolescents_battery")
FILES = {
    '_Individual_and_Environmental_Correlates_of_Adolescents_Moral_Decision-Making_in_Moral_Dilemmas.XLSX': ('https://ndownloader.figshare.com/files/31567553',
        'a2a0d7ef66ade9612ab82b420551211033e8456058f9b3fd4b4538707f4c8cfa'),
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
    d = pd.read_excel(raw('_Individual_and_Environmental_Correlates_of_Adolescents_Moral_Decision-Making_in_Moral_Dilemmas.XLSX')).replace(99, float("nan"))
    assert len(d) == 984
    d["id"] = range(1, 985)
    d["cov_age"] = d["a_età_T5"]
    for pattern, n, allowed, table in [('icu_{}', 24, [1, 2, 3, 4], 'bacchini_2021_icu'), ('eatq_{}', 36, [1, 2, 3, 4, 5], 'bacchini_2021_eatq'), ('a_pbm{}', 24, [1, 2, 3, 4], 'bacchini_2021_parenting_mother'), ('a_pbp{}', 24, [1, 2, 3, 4], 'bacchini_2021_parenting_father'), ('a_md_{}', 24, [1, 2, 3, 4, 5], 'bacchini_2021_moral_disengagement'), ('a_pvq_{}', 21, [1, 2, 3, 4, 5, 6], 'bacchini_2021_pvq21')]:
        items = [pattern.format(i) for i in range(1, n + 1) if pattern.format(i) in d.columns]
        assert len(items) == (23 if table.endswith("disengagement") else n)
        frac = d[items].where(d[items] % 1 != 0)
        whole = d[items].where(d[items] % 1 == 0)
        assert all(abs(v - whole[c].mean()) < 0.1 for c in items if c != "eatq_26" for v in frac[c].dropna().unique()), table
        x = d[["id", "cov_age"]].join(whole)
        write(table, x, items, allowed, ["cov_age"])


if __name__ == "__main__":
    main()
