#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.20218336.v1 (additional file 1 of the paper)
# DOI: 10.1186/s12887-022-03451-7 (paper)
#   Sørensen CLB, Grønborg TK, Biering K (2022). Reliability and structural validity of the Danish short 4-item version of
#   the CES-DC in adolescents. BMC Pediatrics.
# License: CC BY 4.0 (data CC0)
# Data: 112 Danish pupils aged 15-17, test (wave 1) and retest (wave 2); 101 and 90 answered.
#   sorensen_2022_cesdc4 -- CES-DC items 12, 15, 18, 20, coded 0 slet ikke, 1 lidt, 2 nogle gange, 3 en hel del. Item 12 is
#     positively worded and is not reversed.
#   sorensen_2022_scl6 -- six SCL depression items, 0 slet ikke, 1 lidt, 2 noget, 3 en hel del, 4 særdeles meget.
# Covariates: age, gender (from whichever wave has them). PII: none; survey dates and class are not carried.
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
URL = "https://ndownloader.figshare.com/files/36134971"
N_ROWS = 191
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


CES = {"Slet ikke": 0, "Lidt": 1, "Nogle gange": 2, "En hel del": 3}
SCL = {"Slet ikke": 0, "Lidt": 1, "Noget": 2, "En hel del": 3, "Særdeles meget": 4}
BLOCKS = {
    "sorensen_2022_cesdc4": [f"ces_dc4_item{i}" for i in (12, 15, 18, 20)],
    "sorensen_2022_scl6": [f"scl_d6_item{i}" for i in (71, 14, 26, 30, 32, 57)],
}
PERMITTED = {
    "sorensen_2022_cesdc4": range(0, 4),
    "sorensen_2022_scl6": range(0, 5),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'wave': 'wave', 'alder': 'cov_age', 'koen': 'cov_gender'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'redcap*': 'survey platform field', 'my_first*': 'survey platform field', 'klasse': 'class', 'dato': 'date'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL)).rename(columns={"record_id": "id"})
    for c in [c for v in BLOCKS.values() for c in v]:
        code = d[c].map(CES if c.startswith("ces") else SCL)
        assert code.notna().sum() == d[c].notna().sum(), ("unknown answer label", c)
        d[c] = code
    d["wave"] = d["redcap_event_name"].map({"event_1_arm_1": 1, "event_2_arm_1": 2})
    d["koen"] = d["koen"].map({"Dreng": "boy", "Pige": "girl"})
    for c in ("alder", "koen"):
        d[c] = d.groupby("id")[c].transform("first")
    d = d[d[[c for v in BLOCKS.values() for c in v]].notna().any(axis=1)].reset_index(drop=True)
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
