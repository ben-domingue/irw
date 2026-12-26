#!/usr/bin/env python3
# Source: https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0129968
# DOI: 10.1371/journal.pone.0129968
# Van Hulle, C., Lemery-Chalfant, K., & Goldsmith, H. H. (2015). Trajectories of Sensory Over-Responsivity from Early to Middle Childhood: Birth and Temperament Risk Factors. Plos One, 10(6), e0129968. https://doi.org/10.1371/journal.pone.0129968
# Data: S1_Appendix.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 975 twins, answered by a parent; id is the child, and the row position, because ten rows repeat a family and twin number.
# At age 2: Toddler Behavior Assessment Questionnaire, 1 never to 7 always, 111 items (11 scales). Not-applicable answers are missing.
# At age 7: sensory over-responsivity inventory (SensOR), 0 no, 1 yes, bothered by the sensation: tactile (sdta) and auditory (sdau).
# Two tactile items nobody endorsed (sdta031m and the text item sdta31am) and all scores, income and birth data are left out.
# Family number is left out; cluster_id numbers the families in order of appearance.
# Item text: not shipped -- the variable list gives scale names only.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vanhulle_2015_twins")
FILES = {
    'S1_Appendix.csv': ('https://ndownloader.figshare.com/files/2148293',
        'dce6b66cf3e7732499a547b095d40858d6ed363b1dbd46ae2e160d9779404938'),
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
    d = pd.read_csv(raw("S1_Appendix.csv"))
    assert len(d) == 975
    d["id"] = range(1, 976)
    d["cluster_id"] = pd.factorize(d["newid"])[0] + 1
    d["cov_gender_code"] = d["gender"]
    tbaq = [c for c in d.columns if re.fullmatch(r"tb(f|sd)\w*\d{3}m", c)]
    sensor = [c for c in d.columns if re.fullmatch(r"sd(ta|au)\d{3}m", c) and d[c].nunique() > 1]
    assert len(tbaq) == 111, len(tbaq)
    two = d.assign(cov_age_months=d["P1age"])
    seven = d.assign(cov_age_months=d["P3age"])
    covs = ["cluster_id", "cov_age_months", "cov_gender_code"]
    write("vanhulle_2015_tbaq", two, tbaq, list(range(1, 8)), covs)
    write("vanhulle_2015_sensor", seven, sensor, [0, 1], covs)


if __name__ == "__main__":
    main()
