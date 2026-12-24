#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.25491508
# DOI: 10.5281/zenodo.25491508 (data)
#   Molnár L, Simon-Horváth K (2026). Attitudes toward artificial intelligence: positive and negative evaluations,
#   behavioural intention and use (Hungary, 2026) [Data set]. Zenodo.
# License: CC BY 4.0
# Data: 680 Hungarian adults, April-May 2026; 1 strongly disagree to 7 strongly agree.
#   molnar_2026_ai_attitudes -- 18 items: cognitive, affective and behavioural (C/A/B), positive and negative (P/N). The
#     negative items are separate evaluations and are not reversed.
#   molnar_2026_ai_intention (BI1-3), molnar_2026_ai_use (UB1-4).
# Covariates: gender, age group, education, type of settlement. PII: none.
# Item text: not shipped; English wording is in the SPSS labels, the Hungarian wording that was shown is not.
# Screens: 11 rows repeat another over the 25 items; they are extreme response patterns (all 7 for positive items and 1 for
#   negative ones, or the reverse), mostly with different demographics, and are kept.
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
URL = "https://zenodo.org/api/records/25491508/files/AI_attitudes_ambivalence_HU2026_N680.sav/content"
N_ROWS = 680
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "molnar_2026_ai_attitudes": ["CP1", "CP2", "CP3", "CN1", "CN2", "CN4", "AP1", "AP3", "AP4", "AN3", "AN4", "AN5",
                                 "BP2", "BP3", "BP5", "BN1", "BN3", "BN5"],
    "molnar_2026_ai_intention": rng("BI", 1, 3),
    "molnar_2026_ai_use": rng("UB", 1, 4),
}
PERMITTED = {
    "molnar_2026_ai_attitudes": range(1, 8),
    "molnar_2026_ai_intention": range(1, 8),
    "molnar_2026_ai_use": range(1, 8),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'gender': 'cov_gender', 'age': 'cov_age_group', 'education': 'cov_education', 'settlement': 'cov_settlement'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(fetch(URL).getvalue())
        f.flush()
        d, meta = pyreadstat.read_sav(f.name)
    d = d.drop(columns="id")
    for c in COVS:
        d[c] = d[c].map(meta.variable_value_labels[c])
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
