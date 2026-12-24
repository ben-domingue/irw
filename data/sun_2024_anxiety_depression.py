#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpsyt.2024.1402680.s002 (figshare 26301574, supplement of the paper)
# DOI: 10.3389/fpsyt.2024.1402680 (paper)
#   Sun C, Zhu Z, Zhang P, et al. (2024). Exploring the interconnections of anxiety, depression, sleep problems and
#   health-promoting lifestyles among Chinese university students. Frontiers in Psychiatry.
# License: CC BY 4.0
# Data: 3,896 Chinese university students. sun_2024_gad7 (GAD1-7) and sun_2024_phq9 (PHQ1-9), 0-3 as answered.
# Not shipped: PSQI1-7 are the seven scored PSQI components, not answers; the HPLP-II columns are subscale totals.
# Covariates: age; sex and degree as the source's codes, which the file does not label.
# PII: none. Item text: the file has no wording.
# Screens: half the sample answers 0 to every GAD-7 item, so repeated rows are expected and none is removed.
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
URL = "https://ndownloader.figshare.com/files/47684887"
N_ROWS = 3896
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "sun_2024_gad7": rng("GAD", 1, 7),
    "sun_2024_phq9": rng("PHQ", 1, 9),
}
PERMITTED = {
    "sun_2024_gad7": range(0, 4),
    "sun_2024_phq9": range(0, 4),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Age': 'cov_age', 'Sex': 'cov_sex', 'Degree': 'cov_degree', 'Only-child': 'cov_only_child'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'SN': 'row number',
 'PSQI*': 'scored sleep components, not answers',
 'IR': 'lifestyle subscale total',
 'HR': 'lifestyle subscale total',
 'SM': 'lifestyle subscale total',
 'NU': 'lifestyle subscale total',
 'PA': 'lifestyle subscale total',
 'SG': 'lifestyle subscale total'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL))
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
