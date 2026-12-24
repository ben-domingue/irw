#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.25120873
# DOI: 10.5281/zenodo.25120873 (data)
#   Lesigang J, Pietschnig J (2026). Supplementary files for the manuscript "Associations of bullshit receptivity and
#   bullshit sensitivity with the Big Five personality traits" [Data set]. Zenodo.
# License: CC BY 4.0
# Data: 773 people tested by student groups (University of Vienna).
#   lesigang_2026_bfi2 -- BFI-2, 60 items, 1-5, as answered; items keyed low are not reversed.
#   lesigang_2026_bsr -- 20 statements rated for profundity, 1-5. They mix pseudo-profound statements with truly profound
#     ones: items 3, 4, 10, 11, 14, 15, 17, 18, 19 and 20 follow the file's bullshit score, the other ten the profound one.
# Repeated rows: 3 rows give the same varied answers as an earlier row on every item. The source does not explain
#   them: same tester, but age differs in all three, and sex and education in two. Every row is kept, and
#   cov_repeated_row is 1 on the later one (irw#4142).
# Covariates: age in whole years (the source computes decimals from birth dates; one age of 0.03 is blanked), gender,
#   education, and the attention check (4 is correct). PII: none; tester and participant codes are not carried.
# Item text: the file has no wording.
import io
import sys
from pathlib import Path

import pandas as pd
import numpy as np
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://zenodo.org/api/records/25120873/files/Supplementary%20Data.xlsx/content"
N_ROWS = 773
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_FLAGGED = 3
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "lesigang_2026_bfi2": rng("BFI", 1, 60),
    "lesigang_2026_bsr": rng("BSR", 1, 20),
}
PERMITTED = {
    "lesigang_2026_bfi2": range(1, 6),
    "lesigang_2026_bsr": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'age': 'cov_age', 'sex': 'cov_gender', 'education': 'cov_education', 'attentionCheck': 'cov_attention_check'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'group': 'student group',
 'tester': 'tester code',
 'participantID': 'code, unique only within tester',
 'openness': 'scale mean',
 'conscientiousness': 'scale mean',
 'extraversion': 'scale mean',
 'agreeableness': 'scale mean',
 'neuroticism': 'scale mean',
 'BSR': 'scale mean',
 'agreementTrueProfound': 'scale mean',
 'BSS': 'scale mean'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL), sheet_name="data")
    d["age"] = np.floor(d["age"].where(d["age"] >= 10)).astype("Int64")
    d["sex"] = d["sex"].map({"f": "female", "m": "male", "d": "diverse/other"})
    d["education"] = d["education"].map({1: "no finished school", 2: "mandatory school", 3: "vocational school",
                                         4: "high school", 5: "university"})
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
        kept = [c for c in covs if t[c].notna().any()]  # a covariate may be empty in one sample of several
        t = t[["id", "item", "resp"] + kept + ITEMCOVS].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
