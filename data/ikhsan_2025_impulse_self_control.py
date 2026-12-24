#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30184996.v1
# DOI: 10.6084/m9.figshare.30184996.v1 (data)
#   Ikhsan, R. (2025). Understanding The Impact of Social Media On Impulsive Buying Behavior: The Role of Self-control
#   as Moderation in E-Commerce Platforms [Data set]. figshare. https://doi.org/10.6084/m9.figshare.30184996.v1
# License: CC BY 4.0
# Data: 188 users of e-commerce platforms (Ikhsan 2025, figshare).
#   ikhsan_2025_ecom_smc -- SMC block (construct not named in the deposit), 5 items.
#   ikhsan_2025_ecom_sma -- SMA block (construct not named in the deposit), 4 items.
#   ikhsan_2025_ecom_ibi -- IBI block (construct not named in the deposit), 3 items.
#   ikhsan_2025_ecom_impulsive_buying -- Impulsive buying behaviour, 8 items.
#   ikhsan_2025_ecom_self_control -- Self-control, 6 items.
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
URL = "https://ndownloader.figshare.com/files/58146334"
N_ROWS = 188
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "ikhsan_2025_ecom_smc": rng("SMC", 1, 5),
    "ikhsan_2025_ecom_sma": rng("SMA", 1, 4),
    "ikhsan_2025_ecom_ibi": rng("IBI", 1, 3),
    "ikhsan_2025_ecom_impulsive_buying": rng("IBB", 1, 8),
    "ikhsan_2025_ecom_self_control": rng("SC", 1, 6),
}
PERMITTED = {
    "ikhsan_2025_ecom_smc": range(1, 6),
    "ikhsan_2025_ecom_sma": range(1, 6),
    "ikhsan_2025_ecom_ibi": range(1, 6),
    "ikhsan_2025_ecom_impulsive_buying": range(1, 6),
    "ikhsan_2025_ecom_self_control": range(1, 6),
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
    d = d.rename(columns=lambda c: str(c).replace(" ", ""))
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
