#!/usr/bin/env python3
# Source: https://borealisdata.ca/dataset.xhtml?persistentId=doi:10.5683/SP3/KPJIX3
# DOI: 10.5683/sp3/kpjix3
# Garrett, B., Caulfield, T., Musoke, R., Murdoch, B., Tang, X., & Lam, J. S. T. (2023). Demographic and psychometric predictors associated with engagement in risk-associated alternative healthcare behaviours. PLOS ONE, 18(9), e0291016. https://doi.org/10.1371/journal.pone.0291016
# Data: RAAH_Survey_English_Raw_Survey_Anonymous_Data.csv, RAAH_Survey_French_Raw_Survey_Anonymous_Data.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: none
# English and French versions of one online survey in North America; cov_language marks the version and the ids of the French sample follow those of the English. The files have the same columns, which are read by position because two question codes occur twice; test runs by the authors (channel "preview") are left out. The item codes are the question codes of the files, except where a code occurs twice: Q44 is used for two blocks and the second is named Q44b here. Two attention checks (Q26_4, Q42_8) are left out. Risky health behaviors are 1 = yes, 0 = no; they were asked only of people who said that they had used alternative health care.
# Item text: shipped for the risky health behaviors, which the authors wrote; held for the others, published scales with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "garrett_2023_raah")
FILES = {
    'RAAH_Survey_English_Raw_Survey_Anonymous_Data.csv': ('https://borealisdata.ca/api/access/datafile/492376',
        '20b581329d2220207a7204efd2de17cc73cce3acc447c30dbe3a3f5bae633f68'),
    'RAAH_Survey_French_Raw_Survey_Anonymous_Data.csv': ('https://borealisdata.ca/api/access/datafile/492379',
        '93dd19d49f4edffb6869da7fed22a2f7023b6c47de876c47495c4789e6fac0b0'),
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
    agree7 = ["strongly disagree", "disagree", "somewhat disagree", "neither", "somewhat agree", "agree", "strongly agree"]
    agree6 = ["strongly disagree", "disagree", "mildly disagree", "mildly agree", "agree", "strongly agree"]
    true4 = ["very false for me", "somewhat false for me", "somewhat true for me", "very true for me"]
    french = {"fortement en désaccord": "strongly disagree", "en désaccord": "disagree", "un peu en désaccord": "somewhat disagree", "un peu d'accord": "somewhat agree", "d'accord": "agree", "fortement d'accord": "strongly agree", "légèrement en désaccord": "mildly disagree", "légèrement d'accord": "mildly agree",
              "très faux pour moi": true4[0], "très faux à propos de moi": true4[0], "relativement faux à propos de moi": true4[1], "relativement vrai à propos de moi": true4[2], "très vrai à propos de moi": true4[3], "oui": "yes", "non": "no"}


    def plain(s):
        s = s.str.replace("’", "'").str.split().str.join(" ").str.lower()
        return s.where(~s.str.startswith(("neither", "ni en"), na=False), "neither").replace(french)


    parts = []
    for lang in ("English", "French"):
        x = pd.read_csv(raw([n for n in FILES if lang in n][0]), header=None, dtype=str, encoding="utf-8-sig")
        codes = x.iloc[0].tolist()
        x = x.iloc[3:]
        x = x[x[7] != "preview"]
        x["cov_language"] = lang
        parts.append(x)
    d = pd.concat(parts, ignore_index=True)
    d = d[d[list(range(28, 136))].notna().any(axis=1)].reset_index(drop=True)
    d["id"] = range(1, len(d) + 1)
    age = d[14].str.replace("De ", "").str.replace(" à ", "-").str.replace(" ans", "").str.replace(" years old", "").str.replace(" et plus", " or more").str.replace(" years or more", " or more")
    d["cov_age_band"] = age
    d["cov_gender"] = d[15].map({"Woman": "female", "Femme": "female", "Man": "male", "Homme": "male", "Non-binary": "non-binary", "Non binaire": "non-binary"})
    d["cov_healthcare_worker"] = plain(d[18]).map({"yes": 1, "no": 0})
    d["cov_chronic_illness"] = plain(d[25]).map({"yes": 1, "no": 0})
    d["cov_health"] = plain(d[23]).replace({"bon état de santé général": "generally healthy", "très bon état de santé": "very healthy", "souvent en mauvaise santé": "frequently unwell"})
    d["cov_completion_time_s"] = pd.to_numeric(d[3])
    covs = [c for c in d.columns if str(c).startswith("cov_")]
    second = [i for i, c in enumerate(codes) if c.startswith("Q44_") and i > 100]


    def block(table, cols, options, allowed):
        items = {c: codes[c].replace("Q44_", "Q44b_") if c in second else codes[c] for c in cols}
        assert len(set(items.values())) == len(items)
        w = d.copy()
        for c in cols:
            v = plain(w[c])
            assert v.dropna().isin(options).all(), set(v.dropna()) - set(options)
            w[c] = v.map(dict(zip(options, allowed)))
        write(table, w, items, allowed, covs)


    block("garrett_2023_raah_risky", range(28, 63), ["no", "yes"], [0, 1])
    block("garrett_2023_raah_persuasion", [*range(63, 72), *range(73, 94)], agree7, list(range(1, 8)))
    block("garrett_2023_raah_reward", range(94, 99), true4, [1, 2, 3, 4])
    block("garrett_2023_raah_medicine", range(99, 104), agree7, list(range(1, 8)))
    block("garrett_2023_raah_science", range(105, 109), agree7, list(range(1, 8)))
    block("garrett_2023_raah_health_beliefs", [*range(109, 124), *range(125, 136)], agree6, list(range(1, 7)))


if __name__ == "__main__":
    main()
