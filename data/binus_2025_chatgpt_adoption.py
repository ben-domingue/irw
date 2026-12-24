#!/usr/bin/env python3
# Source: https://zenodo.org/records/18008434
# DOI: 10.5281/zenodo.18008434 (data)
#   Binus University (2025). The Digital Adoption among BINUS Bekasi Students: The Roles of Performance Expectancy, Effort
#   Expectancy, Social Influence and Personal Innovativeness in Shaping Behavioral Intention to Use ChatGPT [Data set]. Zenodo.
# License: CC BY 4.0
# Data: one workbook, 150 students at BINUS University Bekasi, Indonesia, 14-15 December 2025, 1-5. Five scales:
#   performance expectancy (6), effort expectancy (4), social influence (3), personal innovativeness (3), behavioral
#   intention (3). Item names are the codes that end each column header. The record's only creator is the university.
# Covariates: gender and age band. Length of ChatGPT use is not carried: its categories overlap ("1 - 2 Tahun",
#   "< 2 Tahun", "> 1 Tahun").
# PII: none.
# Item text: not shipped -- the headers are the Indonesian statements, adapted from UTAUT; no grant recorded.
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
URL = "https://zenodo.org/api/records/18008434/files/The%20Digital%20Adoption%20among%20BINUS%20Bekasi%20Students_%20%20The%20Roles%20of%20Performance%20Expectancy%2C%20Effort%20Expectancy%2C%20Social%20Influence%20and%20Personal%20Innovativeness%20in%20Shaping%20Behavioral%20Intention%20to%20Use%20ChatGPT%20%282%29.xlsx/content"
N_ROWS = 150
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
BLOCKS = {
    "binus_2025_chatgpt_performance": [
        "PE1", "PE2", "PE3", "PE4", "PE5", "PE6"],
    "binus_2025_chatgpt_effort": [
        "EE1", "EE2", "EE3", "EE4"],
    "binus_2025_chatgpt_social_influence": [
        "SI1", "SI2", "SI3"],
    "binus_2025_chatgpt_innovativeness": [
        "PI1", "PI2", "PI3"],
    "binus_2025_chatgpt_intention": [
        "BI1", "BI2", "BI3"],
}
PERMITTED = {
    "binus_2025_chatgpt_performance": list(range(1, 6)),
    "binus_2025_chatgpt_effort": list(range(1, 6)),
    "binus_2025_chatgpt_social_influence": list(range(1, 6)),
    "binus_2025_chatgpt_innovativeness": list(range(1, 6)),
    "binus_2025_chatgpt_intention": list(range(1, 6)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'Jenis Kelamin': ('cov_gender', {'Perempuan': 'female', 'Laki-laki': 'male'}),
    'Umur': ('cov_age_band', None),
}
NOT_CARRIED = {
    'Timestamp': 'timestamp',
    'Sudah berapa lama Anda menggunakan ChatGPT?': 'overlapping categories',
}


def load():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_excel(io.BytesIO(r.content))
    d.columns = [str(c).strip() for c in d.columns]
    d = d.rename(columns={c: c.split("-")[-1].strip() for c in d.columns[4:]})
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
