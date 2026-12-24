#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0320059.s003 (figshare 28654414, S3 of the paper)
# DOI: 10.1371/journal.pone.0320059 (paper)
#   Chiu H-L, Wang K-J, Wang T-H (2025). PLOS ONE. Mortality salience, self-esteem and intention to reduce plastic use.
# License: CC BY 4.0
# Data: 357 online participants aged 20-70, randomised to a mortality salience or a control reading. All items 1-7.
#   chiu_2025_subjective_norm (SN_1-3), chiu_2025_perceived_control (PBC_1-3), chiu_2025_plastic_attitude (APRFG_1-3),
#   chiu_2025_plastic_intention (Intention_1-5), chiu_2025_rses (ESE_1-10, answered before the reading).
# Repeated rows: 8 rows give the same varied answers as an earlier row on every item. The source does not explain
#   them: all eight match on every other column of the file: age, gender, area, income, education and group. Every row
#   is kept, and cov_repeated_row is 1 on the later one (irw#4142).
# Covariates: the source's codes, unlabelled in the file. cov_group is the experimental group (-1 / 1); the file does not
#   say which is mortality salience, so it is not written as treat. PII: none.
# Item text: the file has no wording.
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
URL = "https://ndownloader.figshare.com/files/53189734"
N_ROWS = 357
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_FLAGGED = 8
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "chiu_2025_subjective_norm": rng("SN_", 1, 3),
    "chiu_2025_perceived_control": rng("PBC_", 1, 3),
    "chiu_2025_plastic_attitude": rng("APRFG_", 1, 3),
    "chiu_2025_plastic_intention": rng("Intention_", 1, 5),
    "chiu_2025_rses": rng("ESE_", 1, 10),
}
PERMITTED = {
    "chiu_2025_subjective_norm": range(1, 8),
    "chiu_2025_perceived_control": range(1, 8),
    "chiu_2025_plastic_attitude": range(1, 8),
    "chiu_2025_plastic_intention": range(1, 8),
    "chiu_2025_rses": range(1, 8),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Group': 'cov_group',
 'AGE': 'cov_age_group',
 'GENDER': 'cov_gender',
 'MARRIAGE': 'cov_marital_status',
 'INCOME': 'cov_income',
 'EDUCATION': 'cov_education',
 'RELIGIOSITY': 'cov_religiosity'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'AREA': 'region code',
 'ESE': 'scale mean',
 'APRFG': 'scale mean',
 'SN': 'scale mean',
 'PBC': 'scale mean',
 'Intention': 'scale mean'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL))
    d.columns = [str(c).strip() for c in d.columns]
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
