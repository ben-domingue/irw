#!/usr/bin/env python3
# Source: https://zenodo.org/records/25435741
# DOI: 10.5281/zenodo.25435741 (data)
#   Tapullima-Mori C, Ramirez Paucar TA, Villa Vasquez NR, Pizzan-Tomanguillo SL, Pizzan-Tomanguillo NP (2026). Attitudes
#   toward artificial intelligence, academic AI use, and AI dependence among university students in the Peruvian Amazon:
#   dataset and R code [Data set]. Zenodo.
# License: CC BY 4.0
# Data: GAAIS Amazon data.csv, 1,146 students, online survey July-December 2026; 1-5 (strongly disagree to strongly agree).
#     tapullimamori_2026_gaais -- ACT1-32, Peruvian 32-item GAAIS (Galvez-Marquina et al. 2024).
#     tapullimamori_2026_ai_use -- USO1-6, academic AI use (Acosta-Enriquez et al. 2025).
#     tapullimamori_2026_ai_dependence -- DEP1-5, Dependence on AI (Morales-Garcia et al. 2024).
#   The authors screened 1,709 records down to these 1,146 (README). Responses ship as stored, nothing reversed.
# Covariates: age, sex, university type, field, study modality, frequency of AI use, all as labelled in the file.
# PII: none.
# Item text: not shipped -- codebook.csv in the deposit has the Spanish wording and English translations of all 43 items,
#   but the scales are three named third-party instruments (GAAIS is a hold in the rights register).
# Screens: 1 repeated answer rows and 0 straight-lined rows over all item columns; pinned below.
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
URL = "https://zenodo.org/api/records/25435741/files/GAAIS%20Amazon%20data.csv/content"
N_ROWS = 1146
EXPECTED_DUP_ROWS = 1
EXPECTED_STRAIGHTLINERS = 0
BLOCKS = {
    "tapullimamori_2026_gaais": [
        "ACT1", "ACT2", "ACT3", "ACT4", "ACT5", "ACT6", "ACT7", "ACT8", "ACT9", "ACT10", "ACT11", "ACT12",
        "ACT13", "ACT14", "ACT15", "ACT16", "ACT17", "ACT18", "ACT19", "ACT20", "ACT21", "ACT22", "ACT23",
        "ACT24", "ACT25", "ACT26", "ACT27", "ACT28", "ACT29", "ACT30", "ACT31", "ACT32"],
    "tapullimamori_2026_ai_use": [
        "USO1", "USO2", "USO3", "USO4", "USO5", "USO6"],
    "tapullimamori_2026_ai_dependence": [
        "DEP1", "DEP2", "DEP3", "DEP4", "DEP5"],
}
PERMITTED = {
    "tapullimamori_2026_gaais": list(range(1, 6)),
    "tapullimamori_2026_ai_use": list(range(1, 6)),
    "tapullimamori_2026_ai_dependence": list(range(1, 6)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'age': ('cov_age', None),
    'sex': ('cov_sex', None),
    'university_type': ('cov_university_type', None),
    'field_of_study': ('cov_field_of_study', None),
    'study_modality': ('cov_study_modality', None),
    'ai_use_frequency': ('cov_ai_use_frequency', None),
}
NOT_CARRIED = {
    'id': 'row number',
    'subsample': "random split for the authors' EFA and CFA",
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
