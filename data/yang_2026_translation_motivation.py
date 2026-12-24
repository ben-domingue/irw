#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35356417
# DOI: 10.6084/m9.figshare.35356417 (data)
#   Yang K (2026). Exploring the Role of Motivation Theory in Enhancing Intrinsic and Extrinsic Motivation within
#   Translation Education [Data set].
#   figshare.
# License: CC BY 4.0
# Data: Data Set.xlsx, 517 university students, 1-5. Five scales: IM intrinsic motivation (4), EM extrinsic motivation (4),
#   SC (3), SE (5), LO (6). The record names intrinsic and extrinsic motivation, creativity, engagement and learning
#   outcomes; SC, SE and LO are read as student creativity, student engagement and learning outcomes.
# Covariates: gender, age band, education, department, as labelled in the file.
# PII: none.
# Item text: not shipped -- codes only in the deposit.
# Screens: 0 repeated answer rows and 0 straight-lined rows over all item columns; pinned below.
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
URL = "https://ndownloader.figshare.com/files/72688324"
N_ROWS = 517
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
BLOCKS = {
    "yang_2026_intrinsic_motivation": [
        "IM1", "IM2", "IM3", "IM4"],
    "yang_2026_extrinsic_motivation": [
        "EM1", "EM2", "EM3", "EM4"],
    "yang_2026_student_creativity": [
        "SC1", "SC2", "SC3"],
    "yang_2026_student_engagement": [
        "SE1", "SE2", "SE3", "SE4", "SE5"],
    "yang_2026_learning_outcomes": [
        "LO1", "LO2", "LO3", "LO4", "LO5", "LO6"],
}
PERMITTED = {
    "yang_2026_intrinsic_motivation": list(range(1, 6)),
    "yang_2026_extrinsic_motivation": list(range(1, 6)),
    "yang_2026_student_creativity": list(range(1, 6)),
    "yang_2026_student_engagement": list(range(1, 6)),
    "yang_2026_learning_outcomes": list(range(1, 6)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'Gender': ('cov_gender', None),
    'AgeGroup': ('cov_age_band', None),
    'Education': ('cov_education', None),
    'Department': ('cov_department', None),
}
NOT_CARRIED = {
    'ID': 'row number',
}


def load():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_excel(io.BytesIO(r.content))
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
