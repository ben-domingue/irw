#!/usr/bin/env python3
# Source: https://osf.io/bnzyj/
# DOI: https://osf.io/bnzyj/ (data)
#   Ren G, Wu X, Lv T, Ye Y, Wang G, et al. (2026). Pre-adoption acceptance of mixed reality in medical education: learning
#   value, task-technology fit, anticipated cognitive load, and ease of use [Data set]. OSF.
# License: CC BY 4.0
# Data: MR_acceptance_data.csv, 266 people in medical fields rating a mixed-reality anatomy system from a video, 1-7.
#   Five three-item scales: anticipated cognitive load (ACL), perceived learning outcomes (PLO), task-technology fit
#   (TTF), perceived ease of use (PEOU), behavioral intention (BI).
# Covariates: gender and prior VR experience, labelled from the codebook.
# PII: none.
# Item text: not shipped -- MR_acceptance_codebook.csv in the deposit has the English wording of all 15 items, each adapted
#   from a cited article (Su & Cheng 2019; Plotzky et al. 2020; Alyoussef 2021; Barrett et al. 2021; Albeedan et al. 2023).
# Screens: 17 repeated answer rows and 21 straight-lined rows over all item columns; pinned below.
import io
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://osf.io/download/skruj/"
N_ROWS = 266
EXPECTED_DUP_ROWS = 17
EXPECTED_STRAIGHTLINERS = 21
BLOCKS = {
    "ren_2026_mr_cognitive_load": [
        "ACL1", "ACL2", "ACL3"],
    "ren_2026_mr_learning_outcomes": [
        "PLO1", "PLO2", "PLO3"],
    "ren_2026_mr_task_tech_fit": [
        "TTF1", "TTF2", "TTF3"],
    "ren_2026_mr_ease_of_use": [
        "PEOU1", "PEOU2", "PEOU3"],
    "ren_2026_mr_intention": [
        "BI1", "BI2", "BI3"],
}
PERMITTED = {
    "ren_2026_mr_cognitive_load": list(range(1, 8)),
    "ren_2026_mr_learning_outcomes": list(range(1, 8)),
    "ren_2026_mr_task_tech_fit": list(range(1, 8)),
    "ren_2026_mr_ease_of_use": list(range(1, 8)),
    "ren_2026_mr_intention": list(range(1, 8)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'gender': ('cov_gender', {1: 'male', 2: 'female'}),
    'vr_experience': ('cov_vr_experience', {1: 'yes', 0: 'no'}),
}
NOT_CARRIED = {
    'id': 'row number',
    'age_group': 'constant',
    'medical_background': 'constant',
}


def load():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_csv(io.BytesIO(r.content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    unbalanced = set(d.columns) - set(items_all) - set(COVS) - set(NOT_CARRIED)
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    d[items_all] = num
    full = num.dropna(how="all")
    assert int(full.duplicated().sum()) == EXPECTED_DUP_ROWS, int(full.duplicated().sum())
    straight = int((full.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, straight
    d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        d[cov] = d[src] if mapping is None else d[src].map(mapping)
        assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov)
        covs.append(cov)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and len(items) >= 3, name
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
