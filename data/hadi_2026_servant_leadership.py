#!/usr/bin/env python3
# Source: https://zenodo.org/records/25142828
# DOI: 10.5281/zenodo.25142828 (data)
#   Hadi S (2026). Data and SmartPLS bootstrap output for "Linking Servant Leadership to Competence and Innovative
#   Work Behavior through Contextual-Need and Growth-Need Motivation" [Data set]. Zenodo.
# License: CC BY 4.0
# Data: data_items_anonymized.csv, 144 respondents, 1-5. Five scales: servant leadership (6), contextual-need motivation
#   (6), growth-need motivation (4), competence (6), innovative work behavior (4).
# Covariates: none in the file.
# PII: none.
# Item text: not shipped -- codes only in the data file.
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
URL = "https://zenodo.org/api/records/25142828/files/data_items_anonymized.csv/content"
N_ROWS = 144
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
BLOCKS = {
    "hadi_2026_servant_leadership": [
        "SL1", "SL2", "SL3", "SL4", "SL5", "SL6"],
    "hadi_2026_contextual_motivation": [
        "CNM1", "CNM2", "CNM3", "CNM4", "CNM5", "CNM6"],
    "hadi_2026_growth_motivation": [
        "GNM1", "GNM2", "GNM3", "GNM4"],
    "hadi_2026_competence": [
        "COM1", "COM2", "COM3", "COM4", "COM5", "COM6"],
    "hadi_2026_innovative_behavior": [
        "IWB1", "IWB2", "IWB3", "IWB4"],
}
PERMITTED = {
    "hadi_2026_servant_leadership": list(range(1, 6)),
    "hadi_2026_contextual_motivation": list(range(1, 6)),
    "hadi_2026_growth_motivation": list(range(1, 6)),
    "hadi_2026_competence": list(range(1, 6)),
    "hadi_2026_innovative_behavior": list(range(1, 6)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {

}
NOT_CARRIED = {
    'case': 'row number',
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
