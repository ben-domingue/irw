#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.24445692 (version 2)
# DOI: 10.5281/zenodo.24445692 (data)
#   Kulkarni H (2026). AI-TPACK item-level survey dataset of in-service school and university teachers in India
#   (N = 120), version 2 [Data set]. Zenodo.
# License: CC BY 4.0
# Data: 120 in-service teachers in India, December 2024 to July 2025. kulkarni_2026_ai_tpack: 13 items, 1-5, on content,
#   pedagogical and AI-technological knowledge (CK, PK, AITK, AITCK, AITPK, AITPACK).
# Covariates: teaching level, familiarity with AI, prior exposure to AI. PII: none; city and country are left out.
# Item text: the file has no wording.
# Screens: 7 repeated rows, nearly all of them 5 on every item, kept.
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
URL = "https://zenodo.org/api/records/24445692/files/AI_TPACK_item_scores_N120.csv/content"
N_ROWS = 120
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "kulkarni_2026_ai_tpack": ["CK1", "CK2", "CK3", "PK1", "PK2", "AITK1", "AITK2", "AITCK1", "AITCK2", "AITPK1", "AITPK2",
                               "AITPACK1", "AITPACK2"],
}
PERMITTED = {
    "kulkarni_2026_ai_tpack": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'level': 'cov_teaching_level', 'familiar': 'cov_ai_familiarity', 'exposure': 'cov_ai_exposure'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'pid': 'pseudonymous code; the row number is used',
 'city': 'location',
 'country': 'location, free text',
 'CK': 'subscale mean',
 'PK': 'subscale mean',
 'AITK': 'subscale mean',
 'AITCK': 'subscale mean',
 'AITPK': 'subscale mean',
 'AITPACK': 'subscale mean',
 'AI': 'subscale mean'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_csv(fetch(URL))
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
