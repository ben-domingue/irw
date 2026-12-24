#!/usr/bin/env python3
# Source: https://zenodo.org/records/23887463
# DOI: 10.5281/zenodo.23887463 (data)
#   Bernardo, J., Haryanto, E., & Tamara, D. (2026). BNPL Impulsive Buying [Data set]. Zenodo.
#   https://doi.org/10.5281/zenodo.23887463
# License: CC BY 4.0
# Data: 297 employed adults in Greater Jakarta, Indonesia, who had used Buy Now Pay Later services (Bernardo et al.
#   2026, Zenodo).
#   bernardo_2026_social_media_shopping -- Exposure to, engagement with and influence of product content on social
#     media, 15 items.
#   bernardo_2026_impulsive_buying -- Impulsive buying, 5 items.
#   bernardo_2026_bnpl_use -- Use of Buy Now Pay Later, 5 items.
# Built from the raw answers of the 297 rows (of 372) that the authors mark as passing their screening. Their processed
#   file holds rescaled values and is not used.
# Covariates: gender, age band, education. PII: none carried.
# Item text: not shipped; the file's headers carry the English wording.
import io
import sys
from pathlib import Path

import pandas as pd
import re
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://zenodo.org/records/23887463/files/02%20Raw%20Data.xlsx?download=1"
N_ROWS = 297
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "bernardo_2026_social_media_shopping": rng("F", 1, 15),
    "bernardo_2026_impulsive_buying": rng("G", 1, 5),
    "bernardo_2026_bnpl_use": rng("H", 1, 5),
}
PERMITTED = {
    "bernardo_2026_social_media_shopping": range(1, 6),
    "bernardo_2026_impulsive_buying": range(1, 6),
    "bernardo_2026_bnpl_use": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'C1': 'cov_gender', 'C4': 'cov_age', 'E3': 'cov_education'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'Status Screening': 'screening',
 'Alasan Screening': 'screening',
 '01 Timestamp': 'timestamp',
 'B1': 'consent',
 'C2': 'screening',
 'C3': 'place of residence',
 'C5': 'screening',
 'C6': "employer's industry",
 'D*': 'screening and single questions',
 'E1': 'multiple response',
 'E2': 'income',
 '42 Kolom tambahan': 'stray column'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL), sheet_name="Data Asli Highlight")
    cols = {}
    for c in d.columns:
        m = re.match(r"\d+ ([A-H])\.?(\d+)\b", str(c))
        cols[c] = f"{m[1]}{m[2]}" if m else str(c)
    d = d.rename(columns=cols)
    d = d[d["Status Screening"] == "VALID"].copy()
    assert len(d) == 297
    d["C1"] = d["C1"].str.lower()
    d["C4"] = d["C4"].str.replace(r" \(Years Old\)", " years", regex=True)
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
        kept = [c for c in covs if t[c].notna().any()]  # a covariate may be empty in one sample of several
        t = t[["id", "item", "resp"] + kept + ITEMCOVS].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
