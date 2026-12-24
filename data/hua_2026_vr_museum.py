#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.34875687
# DOI: 10.6084/m9.figshare.34875687 (data)
#   Hua Y (2026). Anonymized Survey Dataset for Push and Pull Drivers of Behavioral Intention toward VR Museums [Data set].
#   figshare.
# License: CC BY 4.0
# Data: data.xlsx, 502 people with prior experience of the Sanxingdui virtual reality museum, China, June-July 2026, 1-7.
#   Nine scales, codes CR, TI, AE, PE, ES, PEOU, FL, PU (4 items each) and BI (3). The deposit expands none of the codes;
#   PEOU, PU, BI and FL are named from the study's title model (technology acceptance and flow), and the other tables keep
#   the source code as their name.
# Covariates: not carried, the deposit does not define the codes.
# PII: none.
# Item text: not shipped -- codes only in the deposit.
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
URL = "https://ndownloader.figshare.com/files/72527749"
N_ROWS = 502
EXPECTED_DUP_ROWS = 1
EXPECTED_STRAIGHTLINERS = 0
BLOCKS = {
    "hua_2026_vr_cr": [
        "CR1", "CR2", "CR3", "CR4"],
    "hua_2026_vr_ti": [
        "TI1", "TI2", "TI3", "TI4"],
    "hua_2026_vr_ae": [
        "AE1", "AE2", "AE3", "AE4"],
    "hua_2026_vr_pe": [
        "PE1", "PE2", "PE3", "PE4"],
    "hua_2026_vr_es": [
        "ES1", "ES2", "ES3", "ES4"],
    "hua_2026_vr_ease_of_use": [
        "PEOU1", "PEOU2", "PEOU3", "PEOU4"],
    "hua_2026_vr_flow": [
        "FL1", "FL2", "FL3", "FL4"],
    "hua_2026_vr_usefulness": [
        "PU1", "PU2", "PU3", "PU4"],
    "hua_2026_vr_intention": [
        "BI1", "BI2", "BI3"],
}
PERMITTED = {
    "hua_2026_vr_cr": list(range(1, 8)),
    "hua_2026_vr_ti": list(range(1, 8)),
    "hua_2026_vr_ae": list(range(1, 8)),
    "hua_2026_vr_pe": list(range(1, 8)),
    "hua_2026_vr_es": list(range(1, 8)),
    "hua_2026_vr_ease_of_use": list(range(1, 8)),
    "hua_2026_vr_flow": list(range(1, 8)),
    "hua_2026_vr_usefulness": list(range(1, 8)),
    "hua_2026_vr_intention": list(range(1, 8)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {

}
NOT_CARRIED = {
    'GENDER': 'code not defined in the deposit',
    'AGE': 'code not defined in the deposit',
    'EDU': 'code not defined in the deposit',
    'OCC': 'code not defined in the deposit',
    'PRIOR_USE': 'code not defined in the deposit',
    'VISIT_TYPE': 'code not defined in the deposit',
    'DUR_TOTAL': 'code not defined in the deposit',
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
