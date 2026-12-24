#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0253808.s003 (S3 file of the paper)
# DOI: 10.1371/journal.pone.0253808 (paper)
#   Shrestha DB, Katuwal N, Tamang A, Paudel A, Gautam A, Sharma M, Bhusal U, Budhathoki P (2021). Burnout among medical
#   students of a medical college in Kathmandu; a cross-sectional study. PLOS ONE.
# License: CC BY 4.0
# Data: shrestha_2021_olbi_s -- Oldenburg Burnout Inventory for students, 16 items, 1-4, 229 medical students in Nepal.
#   Disengagement D1-D8, exhaustion E1-E8; P and N mark positive and negative wording. Answers ran 1 strongly agree to 4
#   strongly disagree and the paper reverses the N items; the file already holds them reversed (they correlate positively with
#   the P items and add up to its totals), so a higher value is more burnout throughout. Shipped as stored.
# Covariates: age, gender, year of study. PII: none.
# Item text: not shipped; the file has no wording.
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
URL = "https://ndownloader.figshare.com/files/28568571"
N_ROWS = 229
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "shrestha_2021_olbi_s": ["D1P", "D2N", "D3P", "D4N", "D5P", "D6N", "D7P", "D8N", "E1N", "E2P", "E3N", "E4P", "E5N", "E6P", "E7N", "E8P"],
}
PERMITTED = {
    "shrestha_2021_olbi_s": range(1, 5),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Ageyears': 'cov_age', 'Gender': 'cov_gender', 'YearofStudy': 'cov_year'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'A': 'not unique (1-53 for 229 rows)',
 'Dtotal': 'total',
 'Etotal': 'total',
 'Daverage': 'mean',
 'Eaverage': 'mean',
 'Burnout*': 'category',
 'Gender_cat': 'same as Gender',
 'YOS_cat': 'same as YearofStudy'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    with tempfile.NamedTemporaryFile(suffix=".dta") as f:
        f.write(fetch(URL).getvalue())
        f.flush()
        d, meta = pyreadstat.read_dta(f.name)

    assert (d[[c for v in BLOCKS.values() for c in v]].sum(axis=1) == d["Dtotal"] + d["Etotal"]).all()
    d["Ageyears"] = d["Ageyears"].astype("Int64")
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
