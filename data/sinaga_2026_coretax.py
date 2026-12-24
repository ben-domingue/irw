#!/usr/bin/env python3
# Source: https://zenodo.org/records/19720989
# DOI: 10.5281/zenodo.19720989 (data)
#   Sinaga H, Limantoro J, Karina M (2026). Determinants of Mandatory Information System Adoption in Digital Government: An
#   Extended UTAUT Analysis of the Coretax Platform in Indonesia [Data set]. Zenodo.
# License: CC BY 4.0
# Data: Coretax Dataset.xlsx, 344 users of Indonesia's Coretax tax system, first half of 2026, 1-5. Eight scales: performance
#   expectancy (4), effort expectancy (4), social influence (3), facilitating conditions (4), HM (3), TR (4), TCI (4),
#   CA (4). HM and TR are read as hedonic motivation and trust; TCI and CA keep the source code as their name.
# Covariates: gender, age band (Indonesian labels translated), familiarity with Coretax.
# PII: none.
# Item text: not shipped -- Survey Instrument.pdf in the deposit has it in Indonesian and English; adapted UTAUT items.
# Screens: 4 repeated answer rows and 0 straight-lined rows over all item columns; pinned below.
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
URL = "https://zenodo.org/api/records/19720989/files/Coretax%20Dataset.xlsx/content"
N_ROWS = 344
EXPECTED_DUP_ROWS = 4
EXPECTED_STRAIGHTLINERS = 0
BLOCKS = {
    "sinaga_2026_performance_expectancy": [
        "PE1", "PE2", "PE3", "PE4"],
    "sinaga_2026_effort_expectancy": [
        "EE1", "EE2", "EE3", "EE4"],
    "sinaga_2026_social_influence": [
        "SI1", "SI2", "SI3"],
    "sinaga_2026_facilitating_conditions": [
        "FC1", "FC2", "FC3", "FC4"],
    "sinaga_2026_hedonic_motivation": [
        "HM1", "HM2", "HM3"],
    "sinaga_2026_trust": [
        "TR1", "TR2", "TR3", "TR4"],
    "sinaga_2026_tci": [
        "TCI1", "TCI2", "TCI3", "TCI4"],
    "sinaga_2026_ca": [
        "CA1", "CA2", "CA3", "CA4"],
}
PERMITTED = {
    "sinaga_2026_performance_expectancy": list(range(1, 6)),
    "sinaga_2026_effort_expectancy": list(range(1, 6)),
    "sinaga_2026_social_influence": list(range(1, 6)),
    "sinaga_2026_facilitating_conditions": list(range(1, 6)),
    "sinaga_2026_hedonic_motivation": list(range(1, 6)),
    "sinaga_2026_trust": list(range(1, 6)),
    "sinaga_2026_tci": list(range(1, 6)),
    "sinaga_2026_ca": list(range(1, 6)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'Gender': ('cov_gender', {'Laki-Laki': 'male', 'Perempuan': 'female'}),
    'Age': ('cov_age_band', {'21 - 30 Tahun': '21-30', '31 - 40 Tahun': '31-40', '41 - 50 Tahun': '41-50', '51 - 60 Tahun': '51-60'}),
    'Coretax_Familiarity': ('cov_coretax_familiarity', {'Cukup familiar': 'fairly familiar', 'Sangat familiar': 'very familiar'}),
}
NOT_CARRIED = {
    'Respondent_ID': 'identifier',
    'Coretax_User_Screening': 'constant',
    'Occupation': 'free-form categories',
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
