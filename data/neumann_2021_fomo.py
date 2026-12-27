#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/254QE
# DOI: 10.17605/OSF.IO/254QE
# Neumann, D., & Rhodes, N. (2021). Dispositional Fear of Missing Out Susceptibility: Development of a Trait-Scale [Data set]. OSF. https://doi.org/10.17605/OSF.IO/254QE
# Data: sample_a.csv, sample_b.csv, sample_c.csv, sample_d.csv, sample_e.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: SURVEY INSTRUMENTS/Sample A.docx to Sample E.docx (wording next to each item code)
# Five samples, A to E. People whose record the authors marked Fail for quality, who did not consent or who failed the attention check of samples A and B are left out; -99 is missing. An r at the end of an item code marks a reversed item; answers are as given. T and F at the end of the social desirability codes are the keyed answers; 1 is an answer of true. fomo_pool is the item pool, fomo_33 the 33 items kept after sample A, fomo_19 the final scale in samples C to E (cov_study). In image_* each person of sample D saw four of the eight pictures; in decision_satisf each person of sample E saw the four choices of one of four versions. The word fragments and the mood ratings after each choice are not used.
# Item text: fomo_pool, fomo_33, fomo_19, image_*, bisbas and bisbas_fffs shipped (survey documents, by item code). decision_satisf not shipped: the scenarios are not in the survey document. The other tables hold published scales without a located grant, or are held in the register.
# PII: none; the start and end times are not carried.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "neumann_2021_fomo")
FILES = {
    'sample_a.csv': ('https://osf.io/download/brf2n/',
        '237e9c0e0094e6328a6ae2f6c4e1f72d68de02a177943fd356f6c908de11307a'),
    'sample_b.csv': ('https://osf.io/download/bw58h/',
        '001f22a3d3a2340dc0832faae8166e795ac995ca1566b5f7b46c140ca0a51dce'),
    'sample_c.csv': ('https://osf.io/download/f3uej/',
        '464f97bb0274daef2031c452a0da8716cfabe915de800ab4ff86ae0778b245d3'),
    'sample_d.csv': ('https://osf.io/download/su82q/',
        '4db1178877507bf657d88cf0b93a479bf65f36939be6ad7a4d5a2a84799e04db'),
    'sample_e.csv': ('https://osf.io/download/3sb8h/',
        'd9ca701e3dc7b880b25d9a73166642df48836e4b53800c0372ba4793ac221f1d'),
}

def load(name, letter):
    d = pd.read_csv(raw(name), dtype=str, keep_default_na=False).replace("-99", "")
    d = d[(d["quality"] == "Pass") & (d["consent"] != "Fail")].copy()
    assert d["id"].is_unique
    d["cov_study"] = "sample " + letter
    d["cov_age"] = pd.to_numeric(d["age"], errors="coerce")
    for c in ("gender", "race", "education", "income"):
        if c in d:
            d["cov_" + c] = d[c].replace("", None).str.lower()
    return d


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
    a, b, c, d, e = (load(f"sample_{x}.csv", x.upper()) for x in "abcde")
    base = ["cov_age", "cov_gender", "cov_race", "cov_income"]
    edu = base + ["cov_education"]
    a = a[a["attentioncheck"] != "Fail"]
    b = b[b["attentioncheck"] != "Fail"]
    pick = lambda x, pattern: [i for i in x.columns if re.fullmatch(pattern, i)]
    r = lambda lo, hi: list(range(lo, hi + 1))

    sd = pick(a, r"socialdesirability_.*")
    a[sd] = a[sd].replace({"TRUE": "1", "FALSE": "0"})
    write("neumann_2021_social_desirability", a, sd, [0, 1], edu)
    write("neumann_2021_fomo_pool", a, pick(a, r"FOMO_\d+"), r(1, 5), edu)
    write("neumann_2021_panas_general", a, pick(a, r"(PA|NA)_[a-z]+"), r(1, 5), edu)
    write("neumann_2021_social_comparison", a, pick(a, r"SCO_.*"), r(1, 5), edu)
    write("neumann_2021_counterfactual", a, pick(a, r"CF_.*"), r(1, 5), edu)
    write("neumann_2021_fomo_przybylski", a, pick(a, r"PRZY_\d+"), r(1, 7), edu)
    write("neumann_2021_fomo_abel", a, pick(a, r"ABB_.*"), r(1, 7), edu)

    write("neumann_2021_fomo_33", b, pick(b, r"fomo_factor.*"), r(1, 5), edu)
    write("neumann_2021_risk_aversion", b, pick(b, r"riskaversion_.*"), r(1, 7), edu)
    write("neumann_2021_trait_anxiety", b, pick(b, r"traitanxiety_.*"), r(1, 4), edu)
    write("neumann_2021_bisbas", b, pick(b, r"(bis|bas)_.*"), r(1, 4), edu)
    write("neumann_2021_self_construal", b, pick(b, r"selfconstrual_.*"), r(1, 7), edu)
    write("neumann_2021_need_satisfaction", b, pick(b, r"needsatisfaction_.*"), r(1, 7), edu)

    x = pd.concat([c, d, e], ignore_index=True)
    covs = ["cov_study"] + base
    write("neumann_2021_fomo_19", x, pick(x, r"fomo_(social|regret|exper).*"), r(1, 5), covs)
    write("neumann_2021_bisbas_fffs", x, pick(x, r"(fffs|bis|bas)_.*"), r(1, 4), covs)
    y = pd.concat([c, d], ignore_index=True)
    mood = {i: i for i in pick(c, r"(PA|NA)_[a-z]+")}
    if pick(d, r"(positive|negative)affect_\d+"):
        d = d.rename(columns=dict(zip([f"positiveaffect_{i}" for i in r(1, 9)] + [f"negativeaffect_{i}" for i in r(1, 10)], mood)))
        y = pd.concat([c, d], ignore_index=True)
    write("neumann_2021_panas_now", y, list(mood), r(1, 5), covs)
    write("neumann_2021_panas_short", e, pick(e, r"control_(pa|na)_\d"), r(1, 5), edu)
    for word in ("positive", "negative", "arousal", "fomo"):
        write("neumann_2021_image_" + word, d, pick(d, r".*(Control|Experimental)_(state|likely)" + word), r(1, 10), edu)
    write("neumann_2021_decision_satisf", e, pick(e, r"[a-z]+_(ap|av|apav|apap)_satisfy_\dr?"), r(1, 7), edu)


if __name__ == "__main__":
    main()
