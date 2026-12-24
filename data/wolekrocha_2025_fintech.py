#!/usr/bin/env python3
# Source: https://zenodo.org/records/17362139
# DOI: 10.5281/zenodo.17362139 (data)
#   Wolek Rocha A, Bezerra A, Borba da Silveira A, Monticelli J (2025). Dataset: UTAUT and organizational legitimacy in Fintech
#   adoption in Brazil [Data set]. Zenodo.
# License: CC BY 4.0
# Data: Dataset_UTAUT_Legitimacy_Brazil.xlsx, 476 Brazilian adults familiar with fintechs, 1-5. Six scales of five items:
#   performance expectancy, effort expectancy, social influence, facilitating conditions, perceived organizational
#   legitimacy (PL), intention to use (IU).
# Covariates: age band, gender, education, region, monthly income band, in Portuguese as labelled in the file.
# PII: none.
# Item text: not shipped -- codes only in the data file; Read_me_Dataset.pdf in the deposit is the codebook.
# Screens: 33 repeated answer rows and 18 straight-lined rows over all item columns; pinned below.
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
URL = "https://zenodo.org/api/records/17362139/files/Dataset_UTAUT_Legitimacy_Brazil.xlsx/content"
N_ROWS = 476
EXPECTED_DUP_ROWS = 33
EXPECTED_STRAIGHTLINERS = 18
BLOCKS = {
    "wolekrocha_2025_performance_expectancy": [
        "PE1", "PE2", "PE3", "PE4", "PE5"],
    "wolekrocha_2025_effort_expectancy": [
        "EE1", "EE2", "EE3", "EE4", "EE5"],
    "wolekrocha_2025_social_influence": [
        "SI1", "SI2", "SI3", "SI4", "SI5"],
    "wolekrocha_2025_facilitating_conditions": [
        "FC1", "FC2", "FC3", "FC4", "FC5"],
    "wolekrocha_2025_legitimacy": [
        "PL1", "PL2", "PL3", "PL4", "PL5"],
    "wolekrocha_2025_intention": [
        "IU1", "IU2", "IU3", "IU4", "IU5"],
}
PERMITTED = {
    "wolekrocha_2025_performance_expectancy": list(range(1, 6)),
    "wolekrocha_2025_effort_expectancy": list(range(1, 6)),
    "wolekrocha_2025_social_influence": list(range(1, 6)),
    "wolekrocha_2025_facilitating_conditions": list(range(1, 6)),
    "wolekrocha_2025_legitimacy": list(range(1, 6)),
    "wolekrocha_2025_intention": list(range(1, 6)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'AGE': ('cov_age_band', None),
    'GEN': ('cov_gender', {'Masculino': 'male', 'Feminino': 'female'}),
    'SCH': ('cov_education', None),
    'REG': ('cov_region', None),
    'INC': ('cov_income_brl_month', None),
}
NOT_CARRIED = {
    'ID': 'identifier',
    'TCLE': 'consent',
    'USE_VER': 'screening question',
    'FIN': 'fintech used',
    'T_USE': 'usage question',
    'SER': 'usage question',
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
