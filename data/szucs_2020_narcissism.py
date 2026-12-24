#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.3977825
# DOI: 10.5281/zenodo.3977825 (data), 10.31234/osf.io/mxve9 (preprint)
#   Szücs A, Szanto K, Adalbert J, Wright AGC, Clark L, Dombrovski AY (2020). Dataset and analysis script for the manuscript
#   "Status, rivalry and admiration-seeking in narcissism and depression: a behavioral study" [Data set]. Zenodo.
# License: CC BY 4.0
# Data: two samples, cov_sample: psychology undergraduates in Vancouver, and adults of 50 and over in Pittsburgh, most of them
#   depressed.
#   szucs_2020_ffni -- Five-Factor Narcissism Inventory short form, 60 items, 1-5.
#   szucs_2020_bpni -- Brief Pathological Narcissism Inventory, 28 items, 0-5.
#   Everything as answered; the file's reversed copies of FFNI items 19, 27 and 38 are not carried.
# id: the Vancouver item files carry no participant code and are in no common order, so a Vancouver person has a different id
#   in each table (F..., B...) and no covariates. Pittsburgh ids (P...) link the two tables.
# Left out: DASS-21 (70 people), IPIP dominance (81) and the Hamilton interview (85): under 100 people each.
# Covariates: Pittsburgh only: age, sex, years of education, recruitment group. PII: none; income and race are not carried.
# Item text: the files have no wording.
import io
import sys
from pathlib import Path

import pandas as pd
import zipfile
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://zenodo.org/api/records/3977825/files/ds_items.zip/content"
N_ROWS = 224
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


URL_WIDE = "https://zenodo.org/api/records/3977825/files/ds_pooled_wide.csv/content"
BLOCKS = {
    "szucs_2020_ffni": rng("ffni_", 1, 60),
    "szucs_2020_bpni": rng("bpni_", 1, 28),
}
PERMITTED = {
    "szucs_2020_ffni": range(1, 6),
    "szucs_2020_bpni": range(0, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'sample': 'cov_sample',
 'age': 'cov_age',
 'sex': 'cov_sex',
 'education': 'cov_education_years',
 'group_dep': 'cov_group'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'ffni_*': 'reversed copy', 'ipipds_*': '81 people', 'ham_*': '85 people'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    z = zipfile.ZipFile(fetch(URL))
    f, b, p = (pd.read_csv(z.open(f"ds_items_{n}.csv")) for n in ("s1_ffni", "s1_bpni", "s2"))
    assert (len(f), len(b), len(p)) == (70, 69, 85)
    wide = pd.read_csv(fetch(URL_WIDE)).set_index("subject")
    f["id"], b["id"] = [f"F{i}" for i in range(1, 71)], [f"B{i}" for i in range(1, 70)]
    p = p.rename(columns={"subject": "id"}).join(wide[["age", "sex", "education", "group_dep"]], on="id")
    f["sample"] = b["sample"] = "Vancouver"
    p["sample"] = "Pittsburgh"
    d = pd.concat([f, b, p], ignore_index=True)
    for c in ("age", "education"):
        d[c] = d[c].astype("Int64")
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
