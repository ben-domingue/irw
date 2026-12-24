#!/usr/bin/env python3
# Source: https://doi.org/10.17608/k6.auckland.7128197.v1
# DOI: 10.17608/k6.auckland.7128197.v1 (data)
#   Sobko T, Brown GTL (2019). Connectedness to Nature Index-Parents of PreSchool Children [Data set]. University of Auckland.
# License: CC BY 4.0
# Data: 194 preschool children in Hong Kong, rated by a parent; id is the child.
#   sobko_2019_cni_ppc -- Connectedness to Nature Index for Parents of Preschool Children, 20 items, 1-5: enjoyment of nature
#     ENN, empathy EMN, responsibility SR, awareness AN.
#   sobko_2019_sdq -- Strengths and Difficulties Questionnaire, 25 items, 1-3 as stored (the usual scoring is 0-2). Nothing
#     is reversed: the positively worded items 7, 11, 14, 21 and 25 run against the difficulty items.
# Covariates: child gender, child age (the file's 1-5, labelled only "Child Age"), who answered. PII: none.
# Item text: not shipped; the file's labels carry English wording, shortened for the SDQ, which is a copyrighted instrument.
import io
import sys
from pathlib import Path

import pandas as pd
import tempfile
import pyreadstat
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://ndownloader.figshare.com/files/13117829"
N_ROWS = 194
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "sobko_2019_cni_ppc": [f"ENN_{i}" for i in range(1, 7)] + [f"EMN_{i}" for i in range(1, 5)] + [f"SR_{i}" for i in range(1, 6)] + [f"AN_{i}" for i in range(1, 6)],
    "sobko_2019_sdq": rng("Item", 1, 25),
}
PERMITTED = {
    "sobko_2019_cni_ppc": range(1, 6),
    "sobko_2019_sdq": range(1, 4),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Gender': 'cov_child_gender', 'Age': 'cov_child_age', 'FilledBy': 'cov_respondent'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'Tot_*': 'subscale total', 'Impact': 'total', 'Log_IS': 'total'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(fetch(URL).getvalue())
        f.flush()
        d, meta = pyreadstat.read_sav(f.name)

    d = d.rename(columns={"ID": "id"})
    d["id"] = d["id"].astype(int)
    d["Age"] = d["Age"].astype("Int64")
    for c in ("Gender", "FilledBy"):
        d[c] = d[c].map(meta.variable_value_labels[c]).str.lower()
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
