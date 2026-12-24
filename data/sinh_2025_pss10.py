#!/usr/bin/env python3
# Source: https://zenodo.org/records/17070498
# DOI: 10.5281/zenodo.17070498 (data)
#   Sinh (2025). data VN-PSS-10 [Data set]. Zenodo.
# License: CC BY 4.0
# Data: data VN-PSS-10.xlsx, 150 respondents to the Vietnamese Perceived Stress Scale (PSS-10), 0-4.
#   Items 4, 5, 7 and 8 are the scale's four positively worded items; the file stores them already reversed (columns PS41,
#   PS51, PS71, PS81), and its SUM column adds them as stored. They ship as stored, under the file's names, so a higher
#   response means more stress on every item.
# Covariates: none in the file.
# PII: none.
# Item text: not shipped -- codes only; the Vietnamese PSS-10 wording is not in the deposit.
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
URL = "https://zenodo.org/api/records/17070498/files/data%20VN-PSS-10.xlsx/content"
N_ROWS = 150
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
BLOCKS = {
    "sinh_2025_pss10": [
        "PS1", "PS2", "PS3", "PS41", "PS51", "PS6", "PS71", "PS81", "PS9", "PS10"],
}
PERMITTED = {
    "sinh_2025_pss10": list(range(0, 5)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {

}
NOT_CARRIED = {
    'ID': 'row number',
    'SUM': 'sum score',
    'F1': 'factor sum',
    'F2': 'factor sum',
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
