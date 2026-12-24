#!/usr/bin/env python3
# Source: https://zenodo.org/records/25160013
# DOI: 10.5281/zenodo.25160013 (data)
#   Phoebe E, Gunawan DN, Sowarahardja RM, Susanti L, et al. (2026). Questionnaire Data on User-Generated Content,
#   Affiliate Marketing, Consumer Trust, and Purchase Decisions of Indonesian Online Fashion Consumers (n = 242)
#   [Data set]. Zenodo.
# License: CC BY 4.0
# Data: Questionnaire_Data_n242.csv, 242 Indonesian online fashion shoppers, 29 September to 25 October 2026, 1-5.
#   Four scales: user-generated content (5), affiliate marketing (4), consumer trust (4), purchase decision (4).
#   The authors removed 8 straight-lined responses before deposit (record description).
# Covariates: gender, age band, occupation, monthly spending band, marketplace, as labelled in the file.
# PII: none; the respondent ids are artificial.
# Item text: not shipped -- the CSV has codes only; Questionnaire_Data_n242.pdf in the deposit was not read.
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
URL = "https://zenodo.org/api/records/25160013/files/Questionnaire_Data_n242.csv/content"
N_ROWS = 242
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
BLOCKS = {
    "phoebe_2026_user_content": [
        "UGC1", "UGC2", "UGC3", "UGC4", "UGC5"],
    "phoebe_2026_affiliate_marketing": [
        "AF1", "AF2", "AF3", "AF4"],
    "phoebe_2026_consumer_trust": [
        "CT1", "CT2", "CT3", "CT4"],
    "phoebe_2026_purchase_decision": [
        "PD1", "PD2", "PD3", "PD4"],
}
PERMITTED = {
    "phoebe_2026_user_content": list(range(1, 6)),
    "phoebe_2026_affiliate_marketing": list(range(1, 6)),
    "phoebe_2026_consumer_trust": list(range(1, 6)),
    "phoebe_2026_purchase_decision": list(range(1, 6)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'Gender': ('cov_gender', None),
    'Age': ('cov_age_band', None),
    'Occupation': ('cov_occupation', None),
    'Spending_IDR_month': ('cov_spending_idr_month', None),
    'Marketplace': ('cov_marketplace', None),
}
NOT_CARRIED = {
    'ID': 'artificial identifier',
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
