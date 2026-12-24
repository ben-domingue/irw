#!/usr/bin/env python3
# Source: https://zenodo.org/records/25115472
# DOI: 10.5281/zenodo.25115472 (data)
#   Vo, H. K., Vu, Q. D., Diep, M. D., et al. (2026). Dataset for: The Role of Parasocial Interaction with Influencers
#   in Impulse Buying Behavior among Gen Z in Ho Chi Minh City: An S-O-R Model of FOMO and Informativeness in Fashion on
#   TikTok Shop [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25115472
# License: CC BY 4.0
# Data: 268 Generation Z shoppers in Ho Chi Minh City, Vietnam (Vo et al., Zenodo).
#   vo_2026_fashion_fomo -- Fear of missing out on fashion products, 5 items.
#   vo_2026_influencer_informativeness -- Informativeness of an influencer's content, 5 items.
#   vo_2026_influencer_parasocial -- Parasocial interaction with an influencer, 4 items.
#   vo_2026_impulse_buying -- Impulse buying on TikTok Shop, 5 items.
# Repeated rows: 1 row gives the same varied answers as an earlier row on every item. The source does not explain it:
#   the file has no other column to compare. Every row is kept, and cov_repeated_row is 1 on the later one (irw#4142).
# Covariates: none in the file. PII: none carried.
# Item text: not shipped; the deposit's codebook carries English and Vietnamese wording.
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
URL = "https://zenodo.org/api/records/25115472/files/KHANG_data_N268.csv/content"
N_ROWS = 268
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_FLAGGED = 1
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "vo_2026_fashion_fomo": rng("FOMO", 1, 5),
    "vo_2026_influencer_informativeness": rng("IM", 1, 5),
    "vo_2026_influencer_parasocial": rng("PSI", 1, 4),
    "vo_2026_impulse_buying": rng("IBB", 1, 5),
}
PERMITTED = {
    "vo_2026_fashion_fomo": range(1, 6),
    "vo_2026_influencer_informativeness": range(1, 6),
    "vo_2026_influencer_parasocial": range(1, 6),
    "vo_2026_impulse_buying": range(1, 6),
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
    assert int(rep.sum()) == REPEATS_FLAGGED, int(rep.sum())
    d["cov_repeated_row"] = rep.astype(int)
    assert d["id"].is_unique
    d = d.rename(columns=COVS)
    covs = list(COVS.values()) + ["cov_repeated_row"]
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
