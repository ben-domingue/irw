#!/usr/bin/env python3
# Source: https://zenodo.org/records/15704260
# DOI: 10.5281/zenodo.15704260 (data)
#   Hutapea, D. R., Tampubolon, Y. S., & Halim, E. (2025). The Role of Pay Later in Shaping Impulsive Buying and Loyalty
#   on E-Marketplace Platforms [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15704260
# License: CC BY 4.0
# Data: 357 users of pay-later services in Greater Jakarta, Indonesia (Hutapea et al. 2025, Zenodo).
#   hutapea_2025_happiness -- Happiness with shopping, 5 items.
#   hutapea_2025_self_control -- Self-control, 5 items; stored as answered: the items run in both directions and some
#     correlate near zero or negatively.
#   hutapea_2025_social_influence -- Social influence, 5 items.
#   hutapea_2025_ease_of_use -- Ease of use of pay later, 5 items.
#   hutapea_2025_impulsive_buying -- Impulsive buying behaviour, 5 items.
#   hutapea_2025_satisfaction -- Satisfaction with pay later, 5 items.
#   hutapea_2025_trust -- Trust in pay later, 5 items.
#   hutapea_2025_pay_later_intention -- Intention to use pay later, 5 items.
# Covariates: none in the file. PII: none carried.
# Item text: not shipped; the file has no wording.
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
URL = "https://zenodo.org/records/15704260/files/The%20Role%20of%20Pay%20Later%20in%20Shaping%20Impulsive%20Buying%20and%20Loyalty%20on%20E-Marketplace%20Platforms.xlsx?download=1"
N_ROWS = 357
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "hutapea_2025_happiness": rng("H", 1, 5),
    "hutapea_2025_self_control": rng("SC", 1, 5),
    "hutapea_2025_social_influence": rng("SI", 1, 5),
    "hutapea_2025_ease_of_use": rng("EOU", 1, 5),
    "hutapea_2025_impulsive_buying": rng("IBB", 1, 5),
    "hutapea_2025_satisfaction": rng("S", 1, 5),
    "hutapea_2025_trust": rng("T", 1, 5),
    "hutapea_2025_pay_later_intention": rng("IUP", 1, 5),
}
PERMITTED = {
    "hutapea_2025_happiness": range(1, 6),
    "hutapea_2025_self_control": range(1, 6),
    "hutapea_2025_social_influence": range(1, 6),
    "hutapea_2025_ease_of_use": range(1, 6),
    "hutapea_2025_impulsive_buying": range(1, 6),
    "hutapea_2025_satisfaction": range(1, 6),
    "hutapea_2025_trust": range(1, 6),
    "hutapea_2025_pay_later_intention": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL), sheet_name="Model 1")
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
