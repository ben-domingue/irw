#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.7689842
# DOI: 10.5281/zenodo.7689842 (data)
#   Mairean C (2023). Lifelong traumatic events, social support, and health-related quality of life among older adults
#   [Data set]. Zenodo.
# License: CC BY 4.0
# Data: 172 Romanian adults aged 60 and over.
#   mairean_2023_older_mspss -- perceived social support, 12 items, 1-7.
#   mairean_2023_older_sf36 -- the 36 MOS SF-36 items, already converted by the author to the 0-100 item scoring, where
#     higher is better health; the original answers are not in the file. Item names are the source's (MOS_3_8 is one item).
# Not shipped: the Life Events Checklist, where 32 of 172 people are recorded as exposed to all 17 events, against four or
#   fewer at any total from 8 to 16, which reads as a coding artefact; the 29 active-ageing (AAI) questions, a mix of yes/no facts and frequencies; all scores.
# Covariates: age, sex, rural/urban, marital status, education, religiosity. Income and housing are left out.
# PII: none. Item text: the file has no wording.
# Screens: 16 people answer all 12 support items alike; kept.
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
URL = "https://zenodo.org/api/records/7689842/files/BD.sav/content"
N_ROWS = 172
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


SF36 = rng("MOS_", 1, 9) + ["MOS_3_8"] + rng("MOS_", 11, 36)
BLOCKS = {
    "mairean_2023_older_mspss": rng("MSPSS_", 1, 12),
    "mairean_2023_older_sf36": SF36,
}
PERMITTED = {
    "mairean_2023_older_mspss": range(1, 8),
    "mairean_2023_older_sf36": [0, 20, 25, 40, 50, 60, 75, 80, 100],
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Varsta': 'cov_age',
 'Sex': 'cov_sex',
 'Mediul_provenienta': 'cov_residence',
 'Stare_civila': 'cov_marital_status',
 'Studii': 'cov_education',
 'Religiozitate': 'cov_religiosity'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'Venit_lunar': 'income',
 'Locuință': 'housing',
 'AAI*': 'active-ageing facts',
 'MOS_sanatate*': 'score',
 'LEC*': 'life events, implausible pattern',
 'MSPS_*': 'score',
 'm*': 'recode of an SF-36 item',
 '*': 'score'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(fetch(URL).getvalue())
        f.flush()
        d, meta = pyreadstat.read_sav(f.name)
    LABELS = {
        "Sex": {1: "male", 2: "female"},
        "Mediul_provenienta": {1: "rural", 2: "urban"},
        "Stare_civila": {1: "married", 2: "unmarried", 3: "divorced", 4: "widowed"},
        "Studii": {1: "primary", 2: "lower secondary", 3: "upper secondary", 4: "post-secondary", 5: "higher"},
        "Religiozitate": {1: "very religious", 2: "religious", 3: "slightly religious", 4: "not religious"},
    }
    for c, m in LABELS.items():
        d[c] = d[c].map(m)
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
