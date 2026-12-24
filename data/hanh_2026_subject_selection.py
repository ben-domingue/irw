#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.31932867
# DOI: 10.6084/m9.figshare.31932867 (data)
#   Hanh N (2026). Dataset for: Testing a Theory of Planned Behavior Model of Vietnamese Grade 10 Students' Elective
#   Subject Selection under the 2018 General Education Reform [Data set]. figshare.
# License: CC BY 4.0
# Data: 27.3.26 KQKSHS lop 10.csv, 1,889 grade 10 students. Theory of Planned Behavior scales, 1-5: attitude (6),
#   subjective norm (5), perceived behavioral control (6), intention (5), behavior (5).
# Covariates: the ten elective subjects are 0/1 columns named for the subject and are carried as chosen/not chosen. The
#   deposit has no codebook, so gender, school, geography and family codes have no defined meaning and are not carried.
#   Hotrotaichinh (financial support, 1-5) is a single item outside the five scales.
# PII: none (no text columns).
# Item text: not shipped -- codes only and no questionnaire in the deposit.
# Screens: 236 repeated answer rows and 217 straight-lined rows over all item columns; pinned below.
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
URL = "https://ndownloader.figshare.com/files/63427098"
N_ROWS = 1889
EXPECTED_DUP_ROWS = 236
EXPECTED_STRAIGHTLINERS = 217
BLOCKS = {
    "hanh_2026_attitude": [
        "ATT1", "ATT2", "ATT3", "ATT4", "ATT5", "ATT6"],
    "hanh_2026_subjective_norm": [
        "SN1", "SN2", "SN3", "SN4", "SN5"],
    "hanh_2026_perceived_control": [
        "PBC1", "PBC2", "PBC3", "PBC4", "PBC5", "PBC6"],
    "hanh_2026_intention": [
        "INT1", "INT2", "INT3", "INT4", "INT5"],
    "hanh_2026_behavior": [
        "BEH1", "BEH2", "BEH3", "BEH4", "BEH5"],
}
PERMITTED = {
    "hanh_2026_attitude": list(range(1, 6)),
    "hanh_2026_subjective_norm": list(range(1, 6)),
    "hanh_2026_perceived_control": list(range(1, 6)),
    "hanh_2026_intention": list(range(1, 6)),
    "hanh_2026_behavior": list(range(1, 6)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'Geography': ('cov_elective_geography', None),
    'EconomicsandLaw': ('cov_elective_economics_law', None),
    'Physics': ('cov_elective_physics', None),
    'Chemistry': ('cov_elective_chemistry', None),
    'Biology': ('cov_elective_biology', None),
    'Technology': ('cov_elective_technology', None),
    'Informatics': ('cov_elective_informatics', None),
    'Music': ('cov_elective_music', None),
    'Art': ('cov_elective_art', None),
}
NOT_CARRIED = {
    'Gender': 'code not defined in the deposit',
    'School_location': 'code not defined in the deposit',
    'School_type': 'code not defined in the deposit',
    'Family_financial_status': 'code not defined in the deposit',
    'Parents_education': 'code not defined in the deposit',
    'Parent_occupation': 'code not defined in the deposit',
    'Career_clarity': 'code not defined in the deposit',
    'Influence_source': 'code not defined in the deposit',
    'TT': 'row number',
    'Hotrotaichinh': 'single item',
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
