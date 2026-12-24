#!/usr/bin/env python3
# Source: https://zenodo.org/records/23667046
# DOI: 10.5281/zenodo.23667046 (data)
#   Nugraha, P. W., Sari, I. P., & Seputro, F. H. (2026). Dataset The Role of Social Interactions and Marketing Stimuli
#   in Driving Impulsive Buying Behavior and Repurchase Intention in TikTok Livestream Commerce: Evidence from
#   Indonesian Consumers [Data set]. Zenodo. https://doi.org/10.5281/zenodo.23667046
# License: CC BY 4.0
# Data: 206 TikTok users in Indonesia who had bought through live streams (Nugraha et al. 2026, Zenodo).
#   nugraha_2026_viewing_frequency -- Frequency of watching live streams, 3 items.
#   nugraha_2026_c2l_interaction -- Customer-to-livestreamer interaction, 5 items.
#   nugraha_2026_c2c_interaction -- Customer-to-customer interaction, 5 items.
#   nugraha_2026_c2b_interaction -- Consumer-to-business interaction, 5 items.
#   nugraha_2026_product_info_quality -- Product information quality, 6 items.
#   nugraha_2026_sales_promotion -- Sales promotion, 4 items.
#   nugraha_2026_perceived_value -- Perceived value, 4 items.
#   nugraha_2026_impulsive_buying -- Impulsive buying behaviour, 9 items; stored as answered: the items do not all run
#     in one direction.
#   nugraha_2026_repurchase_intention -- Repurchase intention, 5 items.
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
URL = "https://zenodo.org/records/23667046/files/Dataset%20206%20respondents.csv?download=1"
N_ROWS = 206
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "nugraha_2026_viewing_frequency": rng("FoW", 1, 3),
    "nugraha_2026_c2l_interaction": rng("C2L", 1, 5),
    "nugraha_2026_c2c_interaction": rng("C2C", 1, 5),
    "nugraha_2026_c2b_interaction": rng("C2B", 1, 5),
    "nugraha_2026_product_info_quality": rng("PIQ", 1, 6),
    "nugraha_2026_sales_promotion": rng("SP", 1, 4),
    "nugraha_2026_perceived_value": rng("PV", 1, 4),
    "nugraha_2026_impulsive_buying": rng("IBB", 1, 9),
    "nugraha_2026_repurchase_intention": rng("RI", 1, 5),
}
PERMITTED = {
    "nugraha_2026_viewing_frequency": range(1, 6),
    "nugraha_2026_c2l_interaction": range(1, 6),
    "nugraha_2026_c2c_interaction": range(1, 6),
    "nugraha_2026_c2b_interaction": range(1, 6),
    "nugraha_2026_product_info_quality": range(1, 6),
    "nugraha_2026_sales_promotion": range(1, 6),
    "nugraha_2026_perceived_value": range(1, 6),
    "nugraha_2026_impulsive_buying": range(1, 6),
    "nugraha_2026_repurchase_intention": range(1, 6),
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
    d = pd.read_csv(fetch(URL), sep=",", encoding="utf-8-sig")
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
