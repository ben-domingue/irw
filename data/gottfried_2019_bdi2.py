#!/usr/bin/env python3
# Source: https://osf.io/z4cb2/
#   Gottfried J, Chvojka E, Tancoš M, Palíšek P, Klocek A, Kratochvíl T (2019). Replication of BDI-II administration form
#   effect based on Georgi et al. (2018) [Data set]. OSF.
# License: CC BY 4.0
# Data: gottfried_2019_bdi2 -- Beck Depression Inventory-II, 21 items, 126 Czech young adults in a trial of questionnaire
#   against interview administration. The file numbers the options from 1: items 1-15, 17 and 19-21 run 1-4 for BDI scores 0-3;
#   items 16 (sleep) and 18 (appetite) run 1-7 for the options 0, 1a, 1b, 2a, 2b, 3a, 3b. Shipped as numbered.
# Left out: survey previews, one spam-flagged record and people with no answers (143 rows to 126); -99 is missing.
# Covariates: gender, age, and the source's group code 0/1, whose meaning the file does not state. PII: none; start and end
#   times and display-order columns are not carried.
# Item text: not shipped; BDI-II is a commercial instrument.
import io
import sys
from pathlib import Path

import pandas as pd
import pyreadstat
import tempfile
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://osf.io/download/9ducg/"
N_ROWS = 126
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "gottfried_2019_bdi2": rng("Q", 1, 21),
}
PERMITTED = {
    "gottfried_2019_bdi2": range(1, 8),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Pohlav_': 'cov_gender', 'V_k': 'cov_age', 'group': 'cov_group'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'*': 'survey platform field'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(fetch(URL).getvalue())
        f.flush()
        d, meta = pyreadstat.read_sav(f.name)
    d = d[(d["Status"] == 0) & d["Q1"].notna()].reset_index(drop=True)
    d[rng("Q", 1, 21)] = d[rng("Q", 1, 21)].replace(-99, float("nan"))
    four = [q for q in rng("Q", 1, 21) if q not in ("Q16", "Q18")]
    assert d[four].max().max() <= 4
    d["Pohlav_"] = d["Pohlav_"].map({1: "male", 2: "female"})
    d["V_k"] = pd.to_numeric(d["V_k"]).where(lambda v: v.between(15, 99)).astype("Int64")
    d["group"] = d["group"].replace("", None)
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
