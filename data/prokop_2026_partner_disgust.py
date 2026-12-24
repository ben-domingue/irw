#!/usr/bin/env python3
# Source: https://zenodo.org/records/25490113
# DOI: 10.5281/zenodo.25490113 (data)
#   Prokop, P., & Fančovičová, J. (2026). Partner-directed disgust in cohabiting couples: complaint lists and
#   questionnaire data [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25490113
# License: CC BY 4.0
# Data: 201 adults in Slovakia living with a partner, asked online in 2021 (Prokop & Fančovičová, Zenodo).
#   prokop_2026_partner_disgust -- Disgust at a partner's habits, 0 not at all to 6 extremely disgusting, 49 items;
#     R26 repeats R14 and R40 repeats R04, two questions asked twice.
#   prokop_2026_partner_habits -- Which of the 49 habits the partner has, no 0 or yes 1, 49 items; numbered as the
#     ratings; Y26 repeats Y14 and Y40 repeats Y04.
#   prokop_2026_partner_satisfaction -- Satisfaction with the relationship, 4 items.
#   prokop_2026_pathogen_disgust -- Pathogen disgust, Three-Domain Disgust Scale, 7 items.
# Study 2 of the deposit. Study 1, lists of complaints from 36 couples, is left out.
# Covariates: sex, age, years in the relationship, wave of data collection. PII: none carried.
# Item text: not shipped; the file carries the Slovak wording and an English translation.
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
URL = "https://zenodo.org/api/records/25490113/files/Partner%20disgust%20data.xlsx/content"
N_ROWS = 201
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "prokop_2026_partner_disgust": [f"R{i:02d}" for i in range(1, 50)],
    "prokop_2026_partner_habits": [f"Y{i:02d}" for i in range(1, 50)],
    "prokop_2026_partner_satisfaction": rng("Sat", 1, 4),
    "prokop_2026_pathogen_disgust": rng("Path", 1, 7),
}
PERMITTED = {
    "prokop_2026_partner_disgust": range(0, 7),
    "prokop_2026_partner_habits": range(0, 2),
    "prokop_2026_partner_satisfaction": range(0, 7),
    "prokop_2026_pathogen_disgust": range(0, 7),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Sex': 'cov_sex', 'Age': 'cov_age', 'Relationship_years': 'cov_relationship_years', 'Wave': 'cov_wave'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'Included': 'follows from orientation',
 'Orientation': 'not needed, sensitive',
 'Partner_age': 'not needed',
 'Cohabitation_years': 'not needed',
 'Children': 'not needed',
 'Desired_children': 'not needed',
 'Total_47': 'mean',
 'F1_hygiene_28': 'mean',
 'F2_habits_8': 'mean',
 'Experienced': 'mean',
 'N_yes_47': 'total',
 'Satisfaction': 'mean',
 'Pathogen': 'mean'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL), sheet_name="Study2_data").rename(columns={"ID": "id"})
    d["Sex"] = d["Sex"].astype(str).str.strip().str.lower()
    return d


def explained(col):
    return any(col == k or (k.endswith("*") and col.startswith(k[:-1])) for k in NOT_CARRIED)


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    left = [c for c in d.columns if c not in items_all and c not in COVS and c != "id" and not explained(c)]
    assert not left, ("source columns neither shipped nor explained", left)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    d[items_all] = d[items_all].apply(pd.to_numeric, errors="raise")
    if "id" not in d.columns:
        d["id"] = range(1, len(d) + 1)
    rep = d.duplicated(items_all) & (d[items_all].nunique(axis=1) >= MIN_DISTINCT)
    if REPEATS_DROPPED is not None:
        assert int(rep.sum()) == REPEATS_DROPPED, int(rep.sum())
        d = d[~rep].copy()
    d = d.rename(columns=COVS)
    covs = list(COVS.values())
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and len(items) >= 3, name
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        bad = ~t["resp"].isin(perm)
        assert int(bad.sum()) == CELLS_DROPPED.get(name, 0), (name, int(bad.sum()), sorted(t.resp[bad].unique())[:9])
        t = t[~bad].copy()
        t["resp"] = t["resp"].astype(int)
        itemcovs = []
        kept = [c for c in covs if t[c].notna().any()]  # a covariate may be empty in one sample of several
        t = t[["id", "item", "resp"] + kept + ITEMCOVS + itemcovs].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
