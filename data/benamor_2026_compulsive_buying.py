#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.32209665.v1
# DOI: 10.6084/m9.figshare.32209665.v1 (data)
#   Ben Amor, F. (2026). Data of Online Compulsive Buying Behavior, Social Media Addiction, Impulsive Buying Behavior,
#   Distress, and Materialism [Data set]. figshare. https://doi.org/10.6084/m9.figshare.32209665.v1
# License: CC BY 4.0
# Data: 312 social-media users (Ben Amor 2026, figshare).
#   benamor_2026_anxiety -- Anxiety, 7 items.
#   benamor_2026_stress -- Stress, 4 items.
#   benamor_2026_materialism -- Materialism, 6 items.
#   benamor_2026_impulsive_buying -- Impulsive buying behaviour, 9 items.
#   benamor_2026_compulsive_buying -- Online compulsive buying behaviour, 6 items.
#   benamor_2026_sm_addiction -- Social media addiction, 7 items.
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
URL = "https://ndownloader.figshare.com/files/64352841"
N_ROWS = 312
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "benamor_2026_anxiety": rng("Anx", 1, 7),
    "benamor_2026_stress": rng("Stress", 1, 4),
    "benamor_2026_materialism": rng("Mater", 1, 6),
    "benamor_2026_impulsive_buying": rng("IBB", 1, 9),
    "benamor_2026_compulsive_buying": rng("OCBB", 1, 6),
    "benamor_2026_sm_addiction": rng("SMA", 1, 7),
}
PERMITTED = {
    "benamor_2026_anxiety": range(1, 6),
    "benamor_2026_stress": range(1, 6),
    "benamor_2026_materialism": range(1, 6),
    "benamor_2026_impulsive_buying": range(1, 6),
    "benamor_2026_compulsive_buying": range(1, 6),
    "benamor_2026_sm_addiction": range(1, 6),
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
    d = pd.read_csv(fetch(URL), sep=";", encoding="utf-8-sig")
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
