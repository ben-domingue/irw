#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.22116555
# DOI: 10.5281/zenodo.22116555 (data)
#   Smederevac S, Oljača M, Pajić D, Mitrović D (2026). Genetic and environmental overlap between internalizing
#   psychopathology, childhood family conditions, and adult life events [Data set]. Zenodo.
# License: CC BY 4.0
# Data: smederevac_2026_pdsq -- Psychiatric Diagnostic Screening Questionnaire, 125 yes/no items (0/1), 918 Serbian adults
#   in 459 twin pairs. One row per twin: id is the pair number and the twin (1 or 2), cluster_id the pair.
# Covariates: age, sex and education as coded; zygosity by DNA (half the pairs) and by questionnaire, as the source's 1/2.
#   The record speaks of a codebook but the deposit does not hold one, so these codes are not labelled here.
# Not shipped: the family-condition and life-event columns (undocumented codes, some outside their range); all scores.
# PII: the pair code `sifra` contains initials and is dropped. Item text: the file has no wording.
# Screens: many people endorse nothing, so repeated rows are expected and none is removed.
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
URL = "https://zenodo.org/api/records/22116555/files/Dataset_PDSQ_family_life%20events.csv/content"
N_ROWS = 918
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


SUB69 = [f"PDSQ69{x}" for x in "ABCDEFGH"]
SUB77 = [f"PDSQ77{x}" for x in "abcdefgh"]
ITEMS = [f"PDSQ{i:02d}" for i in range(1, 69)] + SUB69 + rng("PDSQ", 70, 76) + SUB77 + rng("PDSQ", 78, 111)
BLOCKS = {
    "smederevac_2026_pdsq": [c for c in ITEMS],
}
PERMITTED = {
    "smederevac_2026_pdsq": range(0, 2),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'cluster_id': 'cluster_id',
 'age': 'cov_age',
 'sex': 'cov_sex',
 'education': 'cov_education',
 'zyg_dna': 'cov_zygosity_dna',
 'zyg_q': 'cov_zygosity_questionnaire'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    s = pd.read_csv(fetch(URL), encoding="utf-8-sig", low_memory=False).replace(" ", np.nan)
    assert len(s) == 459 and s["ID"].is_unique
    parts = []
    for tw in (1, 2):
        p = pd.DataFrame({"id": s["ID"].astype(str) + f"_{tw}", "cluster_id": s["ID"], "age": s[f"starost_b{tw}"],
                          "sex": s[f"pol_b{tw}"], "education": s[f"OBRAZ_b{tw}"], "zyg_dna": s["DNK_zig"],
                          "zyg_q": s["zig_upitnik"]})
        parts.append(pd.concat([p, s[[f"{c}_b{tw}" for c in ITEMS]].set_axis(ITEMS, axis=1)], axis=1))
    d = pd.concat(parts, ignore_index=True)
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
