#!/usr/bin/env python3
# Source: https://doi.org/10.5683/SP4/KJT2FX
# DOI: 10.5683/SP4/KJT2FX
# Ashbaugh, A. (2026). Supporting Data for Bad to the Bone? An Experimental Examination of Rumination Modes on Appraisals and Moral Emotions Following a VR-simulated Moral Transgression [Data set]. Borealis. https://doi.org/10.5683/SP4/KJT2FX
# Data: Dataset_VR_Rumination.csv
# License: CC BY 4.0 (CC BY 4.0 on the Borealis record)
# Codebook: Codebook_VR_Rumination.csv
# Participants in a virtual-reality experiment on rumination, 121 people: Repetitive Thinking Mode Questionnaire (18 items, 1-4), TOSCA-3 short form (44 answers to 11 scenarios, 1-5), PHQ-8 (0-3), State Shame and Guilt Scale (10 items, 1-5) and six emotion ratings (1-7) before (wave 1) and after (wave 2) the rumination task, CSGU attribution items (12, 1-5: control, stability, globality) and SGBQ shame and guilt items (6, 1-7).
# cov_condition: 1 abstract, 2 concrete, 3 control. The after-task columns are matched to the before-task ones by item number and emotion name.
# Item text: not shipped; the codebook names the scale of each column and gives no wording except for the manipulation checks, which are not shipped.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ashbaugh_2026_rumination")
FILES = {
    "Dataset_VR_Rumination.csv": ("https://borealisdata.ca/api/access/datafile/1288741?format=original",
        "505e14825b9b8a3c99af1f9521f29e030f33efbb5dd2312b25c74d98b5507306"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_csv(raw("Dataset_VR_Rumination.csv"))
    assert len(d) == 121
    d["id"] = range(1, 122)
    assert (d["Debrief_Consent"] == 1).all()
    d["cov_condition"] = d["Condition"]
    covs = ["cov_condition"]
    col = list(d.columns)
    five = [1, 2, 3, 4, 5]
    seven = [1, 2, 3, 4, 5, 6, 7]
    write("ashbaugh_2026_rtmq", d, [c for c in col if c.startswith("RTMQ_") and c[5].isdigit()], [1, 2, 3, 4], covs)
    tosca = [c for c in col if c.startswith("TOSCA_") and c[6].isdigit()]
    assert len(tosca) == 44
    write("ashbaugh_2026_tosca3s", d, tosca, five, covs)
    write("ashbaugh_2026_phq8", d, [f"PHQ8_{i}" for i in range(1, 9)], [0, 1, 2, 3], covs)
    write("ashbaugh_2026_csgu", d, [c for c in col if c.startswith("CSGU_") and c[5].isdigit()], five, covs)
    write("ashbaugh_2026_sgbq", d, [f"SGBQ_{k}_{i}" for k in ("Shame", "Guilt") for i in (1, 2, 3)], seven, covs)
    one = {next(c for c in col if c.startswith(f"SSGS_T1_{i}-")): f"SSGS_{i}" for i in range(1, 11)}
    two = {f"SSGS_T2_{i}": f"SSGS_{i}" for i in range(1, 11)}
    emo = ["Anx", "Anger", "Happy", "Emb", "Disg", "Sad"]
    low = {c.lower(): c for c in col}
    one.update({low[f"er_t1_{e.lower()}"]: f"ER_{e}" for e in emo})
    two.update({low[f"er_time2_{e.lower()}"]: f"ER_{e}" for e in emo})
    x = pd.concat([d[["id", "cov_condition"] + list(m)].rename(columns=m).assign(wave=w) for w, m in ((1, one), (2, two))], ignore_index=True)
    write("ashbaugh_2026_ssgs", x, [f"SSGS_{i}" for i in range(1, 11)], five, ["wave"] + covs)
    write("ashbaugh_2026_emotion_ratings", x, [f"ER_{e}" for e in emo], seven, ["wave"] + covs)


if __name__ == "__main__":
    main()
