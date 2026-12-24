#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.30490658.v1
# DOI: 10.6084/m9.figshare.30490658.v1 (data)
#   Bhatt A, Khadka R, Thapa M, Sharma A, Joshi M, Khadka Mishra D (2025). Relationship of parenting styles on depression,
#   anxiety, stress and self-esteem of adolescents [Data set]. figshare.
# License: CC BY 4.0 (DataCite record; the figshare API returns an empty licence field)
# Data: 583 school-going adolescents in Nepal.
#   bhatt_2025_psdq -- P2Q1-32, Parenting Styles and Dimensions Questionnaire, 1-5.
#   bhatt_2025_dass21 -- P3Q1-21, DASS-21, 0-3.
#   bhatt_2025_rses -- P4Q1-10, Rosenberg Self-Esteem Scale, 1-4, as answered (the file's Rev_ columns are not used).
# Not shipped: P3Q22-29, eight unlabelled questions in other formats; the reversed copies, scores and groupings.
# Repeated rows: 5 rows give the same varied answers as an earlier row on every item. The source does not explain
#   them: all five differ in some of the other questions, one of them only in ID. Every row is kept, and
#   cov_repeated_row is 1 on the later one (irw#4142).
# Covariates: age, and sex as coded (0/1, unlabelled). PII: none; the village names in P1Q6 are not carried.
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
URL = "https://ndownloader.figshare.com/files/59183936"
N_ROWS = 583
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_FLAGGED = 5
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "bhatt_2025_psdq": rng("P2Q", 1, 32),
    "bhatt_2025_dass21": rng("P3Q", 1, 21),
    "bhatt_2025_rses": rng("P4Q", 1, 10),
}
PERMITTED = {
    "bhatt_2025_psdq": range(1, 6),
    "bhatt_2025_dass21": range(0, 4),
    "bhatt_2025_rses": range(1, 5),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'P1Q1': 'cov_age', 'P1Q2': 'cov_sex'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'ID': 'row number',
 'P1Q*': 'family background; P1Q6 is a village name',
 'P3Q2*': 'questions outside the DASS-21, unlabelled',
 '*': 'reversed copy, score or grouping'}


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
