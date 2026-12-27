#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0293065
# DOI: 10.1371/journal.pone.0293065
# Steyn, A. A., van Slyke, C., Dick, G., Twinomurinzi, H., & Amusa, L. B. (2024). Student intentions to continue with distance learning post-COVID: An empirical analysis. PLOS ONE, 19(1), e0293065. https://doi.org/10.1371/journal.pone.0293065
# Data: journal.pone.0293065.s002.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 463 students who passed the attention checks. The construct names expand the codes of the file. Social isolation, resource inadequacy and autonomy are stored as 8 to 14; 7 is taken off.
# Not used: the attention checks, the marker items (Blue), abruptness, mandatoriness, status and the two scales whose content could not be settled (SatDL, Distress).
# Item text: not shipped -- the deposit holds item codes only, no wording.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "steyn_2024_distance")
FILES = {
    'journal.pone.0293065.s002.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0293065.s002',
        '412f7d782dc9000817ba5f1cbe9819e89853bd34a36732cdefd4e9fd0632938a'),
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
    d = pd.read_csv(raw('journal.pone.0293065.s002.csv'))
    sub = "SocIso ResInad Auto".split()
    d[[c + str(i) for c in sub for i in (1, 2, 3)]] -= 7
    assert len(d) == 463
    d["id"] = range(1, 464)
    d["cov_country"] = d["Country"].map({"SA": "South Africa", "USA": "USA"})
    scales = {
        'int_continue': [f"DL_Int{i}" for i in range(1, 4)],
        'performance': [f"Perf{i}" for i in range(1, 7)],
        'satisfaction': [f"Sat{i}" for i in range(1, 5)],
        'conflict': [f"SchFamCon{i}" for i in range(1, 4)],
        'strain': [f"Strain{i}" for i in range(1, 5)],
        'discontinuance': [f"Discont{i}" for i in range(1, 5)],
        'overload': [f"WorkOverload{i}" for i in range(1, 5)],
        'env_barriers': [f"EnvBar{i}" for i in range(1, 4)],
        'tech_barriers': [f"TechBar{i}" for i in range(1, 5)],
        'faculty_support': [f"FacSup{i}" for i in range(1, 5)],
        'tech_support': [f"TechSup{i}" for i in range(1, 4)],
        'inst_support': [f"InstSup{i}" for i in range(1, 4)],
        'social_support': [f"Sersonalsocialsupp_{i}" for i in range(1, 4)],
        'self_efficacy': [f"SelfEff{i}" for i in range(1, 4)],
        'compat_style': [f"CT_PWS{i}" for i in range(1, 5)],
        'compat_values': [f"CT_Val{i}" for i in range(1, 6)],
        'resilience': [f"Res{i}" for i in range(1, 5)],
        'self_regulation': [f"SelfReg{i}" for i in range(1, 5)],
        'tech_experience': [f"TechExp{i}" for i in range(1, 5)],
        'task_experience': [f"TaskExp{i}" for i in range(1, 5)],
        'positive_emotion': [f"PosEmo_{i}" for i in range(1, 7)],
        'negative_emotion': [f"NegEmo_{i}" for i in range(1, 7)],
        'venting': [f"Vent{i}" for i in range(1, 4)],
        'seeking': [f"AsstSeek{i}" for i in range(1, 4)],
        'isolation': [f"SocIso{i}" for i in range(1, 4)],
        'resources': [f"ResInad{i}" for i in range(1, 4)],
        'autonomy': [f"Auto{i}" for i in range(1, 4)],
    }
    every = [c for v in scales.values() for c in v]
    covs = ['cov_country']
    for name, items in scales.items():
        write("steyn_2024_distance_" + name, d, items, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
