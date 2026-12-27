#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35482042
# DOI: 10.6084/m9.figshare.35482042
# Wu, C. L. (2026). When AI Feels Better Than People: Capability Pressure, Social Presence, and Support Seeking from Generative AI [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35482042
# Data: AIPerceived_Social_Presence_and_Support_Seeking_in_Generative_AI_Use276-02.xlsx
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Answers run 1 to 7. The item codes are the column names; the names of the blocks follow the content of the questions, which the author gives in a second sheet.
# Item text: not shipped -- the second sheet has the Chinese wording; the items are adapted from published scales on social presence, privacy and technostress, with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "wu_2026_ai_companion")
FILES = {
    'AIPerceived_Social_Presence_and_Support_Seeking_in_Generative_AI_Use276-02.xlsx': ('https://ndownloader.figshare.com/files/72974677',
        '7deb90aef331552434801b96872ba7bec437197cf6ba7fd62cc4ae6aed4322d9'),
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
    d = pd.read_excel(raw('AIPerceived_Social_Presence_and_Support_Seeking_in_Generative_AI_Use276-02.xlsx'), sheet_name="答案資料匯出")
    assert len(d) == 276
    d["id"] = range(1, 277)
    d["cov_gender"] = d["Q1"].map({1: 'male', 2: 'female'})
    d["cov_age"] = pd.to_numeric(d["Q2"], errors="coerce")
    d["cov_education"] = d["Q3"].map({1: 'junior high or less', 2: 'senior high', 3: 'university', 4: 'master', 5: 'doctorate'})
    d["cov_work_years"] = pd.to_numeric(d["Q4"], errors="coerce")
    d["cov_ai_years"] = pd.to_numeric(d["Q5"], errors="coerce")
    covs = ['cov_gender', 'cov_age', 'cov_education', 'cov_work_years', 'cov_ai_years']
    write("wu_2026_ai_companion_pressure", d, [f"Q9-{i}" for i in range(1, 10)], list(range(1, 8)), covs)
    write("wu_2026_ai_companion_social_support", d, [f"Q10-{i}" for i in range(1, 8)], list(range(1, 8)), covs)
    write("wu_2026_ai_companion_self_disclosure", d, [f"Q11-{i}" for i in range(1, 10)], list(range(1, 8)), covs)
    write("wu_2026_ai_companion_substitution", d, [f"Q12-{i}" for i in range(1, 9)], list(range(1, 8)), covs)
    write("wu_2026_ai_companion_online_benefit", d, [f"Q13-{i}" for i in range(1, 4)], list(range(1, 8)), covs)
    write("wu_2026_ai_companion_online_control", d, [f"Q14-{i}" for i in range(1, 5)], list(range(1, 8)), covs)
    write("wu_2026_ai_companion_concerns", d, [f"Q15-{i}" for i in range(1, 10)], list(range(1, 8)), covs)
    write("wu_2026_ai_companion_presence", d, [f"Q16-{i}" for i in range(1, 7)], list(range(1, 8)), covs)
    write("wu_2026_ai_companion_openness", d, [f"Q17-{i}" for i in range(1, 7)], list(range(1, 8)), covs)
    write("wu_2026_ai_companion_privacy", d, [f"Q18-{i}" for i in range(1, 6)], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
