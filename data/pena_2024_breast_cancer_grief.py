#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.27868260.v1
# DOI: 10.6084/m9.figshare.27868260.v1 (data)
#   Pena C (2024). The role of emotional regulation and interpersonal support in grief, depression, and markers of
#   inflammation in Hispanic women with breast cancer [Data set]. figshare.
# License: CC BY 4.0 (DataCite record; the figshare API returns an empty licence field)
# Data: 129 Hispanic women with breast cancer. All items as answered, nothing reversed.
#   pena_2024_mspss -- perceived social support, 12 items, 1-7.
#   pena_2024_hopelessness -- Beck Hopelessness Scale, 18 of the 20 items (5 and 11 are absent), 0 false / 1 true.
#   pena_2024_anps_seeking_sadness -- 12 items of the Affective Neuroscience Personality Scales, 0-3.
#   pena_2024_ders18 -- Difficulties in Emotion Regulation, 18 items, 1-5.
#   pena_2024_fsii -- Frequency of Suicidal Ideation Inventory, 5 items, 1-5.  pena_2024_phq9 -- PHQ-9, 0-3.
# Covariates: age and education only. The other background answers, the losses named, insurance and free text are left out
#   because the group is small and clinical.
# PII: none; the study code is replaced by the row number. Item text: not shipped; the wording is in the SPSS labels.
# Screens: 115 of 129 women answer every ideation item the same, nearly all "never".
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
URL = "https://ndownloader.figshare.com/files/50657415"
N_ROWS = 129
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "pena_2024_mspss": [f"mspss_{i:02d}" for i in range(1, 13)],
    "pena_2024_hopelessness": [f"bhi_{i:02d}" for i in range(1, 21) if i not in (5, 11)],
    "pena_2024_anps_seeking_sadness": [f"anps_{i:02d}" for i in range(1, 13)],
    "pena_2024_ders18": [f"ders_{i:02d}" for i in range(1, 19)],
    "pena_2024_fsii": [f"fsii_{i:02d}" for i in range(1, 6)],
    "pena_2024_phq9": rng("phq9_", 1, 9),
}
PERMITTED = {
    "pena_2024_mspss": range(1, 8),
    "pena_2024_hopelessness": range(0, 2),
    "pena_2024_anps_seeking_sadness": range(0, 4),
    "pena_2024_ders18": range(1, 6),
    "pena_2024_fsii": range(1, 6),
    "pena_2024_phq9": range(0, 4),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'demo_2': 'cov_age', 'demo_7': 'cov_education'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'id_participant': 'study code',
 'demo*': 'background answers of a small clinical group',
 'ddgp_*': 'losses experienced',
 'ddpg_*': 'losses experienced',
 'iddpg_*': 'free text',
 '*': 'form status'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(fetch(URL).getvalue())
        f.flush()
        d, meta = pyreadstat.read_sav(f.name)
    d["demo_7"] = d["demo_7"].map(meta.variable_value_labels["demo_7"])
    d = d.drop(columns=[c for c in d.columns if c.endswith(("_complete", "_comp"))])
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
