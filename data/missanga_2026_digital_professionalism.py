#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.32953286
# DOI: 10.6084/m9.figshare.32953286
# Missanga, M., & Furia, F. F. (2026). Dataset for: Knowledge, Attitude, and Influencing Factors Towards Digital Professionalism Among Undergraduate Medical Students in Tanzania [Data set]. figshare. https://doi.org/10.6084/m9.figshare.32953286
# Data: Knowledge_and_attitide_towards_digital_Professionalism.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 411 undergraduate medical students in Tanzania.
# Knowledge: 11 short cases, scored 0 wrong, 1 right (whether the online behaviour is professional). The value labels show the answer behind the score: 0 is "Yes" for the six cases of bad conduct and "No" for the others.
# Attitudes: 8 cases with a statement, stored 1 to 3. For Obesity_people the labels run 1 agree to 3 disagree; it is returned to 1 disagree, 2 neutral, 3 agree like the other seven.
# The definition question, the use of social media and the totals are not used. The questionnaire number repeats across people, so the id is the row.
# Item text: shipped for knowledge (SPSS labels; one is cut short). Not shipped for attitude -- four of the eight labels are cut inside the case or question, and no article was found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "missanga_2026_digital_professionalism")
FILES = {
    'Knowledge_and_attitide_towards_digital_Professionalism.sav': ('https://ndownloader.figshare.com/files/66485327',
        '7208242e4a4546c1ea71b10d143c25ae3e6b7ea79a471f43f9f0858f3864afb5'),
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
    d = pd.read_spss(raw("Knowledge_and_attitide_towards_digital_Professionalism.sav"), convert_categoricals=False)
    assert len(d) == 411
    d["id"] = range(1, 412)
    d["cov_age"] = d["Age"]
    d["cov_year_of_study"] = d["Year_study"]
    covs = ["cov_age", "cov_year_of_study"]
    knowledge = ['Crazy_shift_tonight', 'Baby_with_rareskin_condition', 'Nurses_day_celebration', 'Oldguy_kinda_unstable', 'It_wasnt_easy', 'Disorganized_hospital', 'X_ray', 'Wont_tell_you_full_truth', 'Self_medicating_antibiotics', 'Misleading_information', 'Nurse_wearing_uniform']
    attitude = ['Relative_of_the_patient', 'Obesity_people', 'Peers_online_behavior', 'Break_patients_trust', 'SM_knowlwdge_sharing', 'Course_on_DP', 'Clear_guidelines', 'Excessive_drinking_committee']
    write("missanga_2026_dp_knowledge", d, knowledge, [0, 1], covs)
    write("missanga_2026_dp_attitude", d, attitude, [1, 2, 3], covs, undo=["Obesity_people"], top=4)


if __name__ == "__main__":
    main()
