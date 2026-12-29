#!/usr/bin/env python3
# Source: https://zenodo.org/records/25278070
# DOI: 10.5281/zenodo.25278070
# Dai, X., Palmeri, A., Yang, Z. R., Leung, A. K.-y., Kung, F., & Tay, L. (2026). Paradox Mindset, Basic Psychological Need Satisfaction, and Well-Being [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25278070
# Data: study1.sav, study2.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Study 1: 580 students in the US; study 2: 302 employed adults. ids run on across the studies. The paradox mindset and life satisfaction scales are each one table over both studies. Items whose code ends in R in the source are statements in the opposite direction, given here as answered. Attention checks and the race columns are not used.
# Item text: not shipped -- the files have item codes only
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "dai_2026_paradox")
FILES = {
    'study1.sav': ('https://zenodo.org/api/records/25278070/files/Study%201%20cleaned.sav/content',
        'fa6f61956673f1315a0ded246542057a5cdb506a111d8884b216e53a7b18f7df'),
    'study2.csv': ('https://zenodo.org/api/records/25278070/files/Study%202%20data_deidentified.csv/content',
        '5a4011de56df3cacbb07777e31ba1f7e954ba288f0270130f9fc7804c5367248'),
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
    a, b = pd.read_spss(raw("study1.sav"), convert_categoricals=False), pd.read_csv(raw("study2.csv"))
    assert (len(a), len(b)) == (580, 302)
    a["id"], b["id"] = range(1, 581), range(581, 581 + 302)
    a["cov_study"], b["cov_study"] = "study 1", "study 2"
    a["cov_gender"], a["cov_age"] = a["Gender"].map({1: "male", 2: "female"}), a["Age"]
    b["cov_gender"], b["cov_age"] = b["gender"].map({1: "male", 2: "female"}), b["age"]
    own, seven = ["cov_gender", "cov_age"], list(range(1, 8))
    a = a.rename(columns={f"para_{i}": f"ParadoxMindset_{i}" for i in range(1, 10)} | {f"LifeS_{i}": f"LifeSatis_{i}" for i in range(1, 6)})
    for name, code, k in (("mindset", "ParadoxMindset", 9), ("life_satisfaction", "LifeSatis", 5)):
        items = [f"{code}_{i}" for i in range(1, k + 1)]
        keep = ["id", "cov_study"] + own + items
        write("dai_2026_paradox_" + name, pd.concat([a[keep], b[keep]], ignore_index=True), items, seven, ["cov_study"] + own)
    for name, code, k, top in (("needs_study1", "auto|rela|comp", 21, 7), ("academic_satisfaction", "AcaS", 5, 7), ("affect", "PA|NAf", 12, 5)):
        items = [c for c in a.columns if re.fullmatch(rf"({code})_\d+R?", c)]
        assert len(items) == k
        write("dai_2026_paradox_" + name, a, items, list(range(1, top + 1)), own)
    needs = [f"{c}_{i}" for c in ("autonomy", "competence", "relatedness") for i in (1, 2, 3)]
    write("dai_2026_paradox_needs_study2", b, needs, seven, own)
    for name, code, k in (("job_satisfaction", "JobSatis", 5), ("work_family", "WFB", 6), ("meaning", "Meaning", 5)):
        write("dai_2026_paradox_" + name, b, [f"{code}_{i}" for i in range(1, k + 1)], seven, own)


if __name__ == "__main__":
    main()
