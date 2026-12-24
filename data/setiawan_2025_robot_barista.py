#!/usr/bin/env python3
# Source: https://zenodo.org/records/15081234
# DOI: 10.5281/zenodo.15081234 (data)
#   Setiawan, S. (2025). Data Set Experiential Value and Novelty Cultivating Brand Love and Behavioral Intentions in
#   Technopreneurship [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15081234
# License: CC BY 4.0
# Data: 250 customers of robot barista services (Setiawan 2025, Zenodo).
#   setiawan_2025_robot_experience_value -- Experiential value of robot barista service, 13 items.
#   setiawan_2025_robot_novelty -- Novelty of robot barista service, 3 items.
#   setiawan_2025_robot_satisfaction -- Customer satisfaction with robot barista service, 3 items.
#   setiawan_2025_robot_brand_love -- Brand love, 4 items.
#   setiawan_2025_robot_intention -- Behavioural intention, 4 items.
# 49 of the 250 respondents give one answer to all 27 questions; they are kept.
# Covariates: none in the file. PII: none carried.
# Item text: not shipped; the file has no wording.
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
URL = "https://zenodo.org/records/15081234/files/Survey_Experiental_Value_%2CNovelty%2C_Kepuasan_Pelanggan%2C_Brand_Love_dan_Behavior_terhadap_layanan_robot_barista%20%28Open%20Data%29.xlsx?download=1"
N_ROWS = 250
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "setiawan_2025_robot_experience_value": rng("EV", 1, 13),
    "setiawan_2025_robot_novelty": rng("NV", 1, 3),
    "setiawan_2025_robot_satisfaction": rng("CS", 1, 3),
    "setiawan_2025_robot_brand_love": rng("BL", 1, 4),
    "setiawan_2025_robot_intention": rng("BI", 1, 4),
}
PERMITTED = {
    "setiawan_2025_robot_experience_value": range(1, 6),
    "setiawan_2025_robot_novelty": range(1, 6),
    "setiawan_2025_robot_satisfaction": range(1, 6),
    "setiawan_2025_robot_brand_love": range(1, 6),
    "setiawan_2025_robot_intention": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {}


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
