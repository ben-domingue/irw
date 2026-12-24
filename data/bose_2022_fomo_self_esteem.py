#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.20624124.v1
# DOI: 10.6084/m9.figshare.20624124.v1 (data)
#   Bose S, Kavan K (2022). The FoMO phenomenon: The young adults' struggle with self-esteem and rejection sensitivity
#   [Data set]. figshare.
# License: CC BY 4.0 (DataCite record; the figshare API returns an empty licence field)
# Data: 190 young adults from three Indian cities, online form.
#   bose_2022_fomo -- q1-q10, Fear of Missing Out Scale, 1-5; q10 is blank for 46 people.
#   bose_2022_rses -- Rosenberg Self-Esteem Scale, 0-3, named rses_1-10 in file order. Every item correlates positively
#     with the others, so the negatively worded ones look already reversed by the authors. Shipped as published.
# Not shipped: Q1-Q18, rejection sensitivity, where each cell is a product of two answers and not an answer.
# Repeated rows: 5 rows give the same varied answers as an earlier row on every item. The source does not explain
#   them: all five match on age, gender, residence, education and every other column but the participant number; four
#   repeat the same person. Every row is kept, and cov_repeated_row is 1 on the later one (irw#4142).
# Covariates: age, gender, area of residence, education, how often social media is checked. PII: none.
# Item text: not shipped; the Rosenberg wording is in the column headers, the others have none.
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
URL = "https://ndownloader.figshare.com/files/36825468"
N_ROWS = 190
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_FLAGGED = 5
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "bose_2022_fomo": rng("q", 1, 10),
    "bose_2022_rses": rng("rses_", 1, 10),
}
PERMITTED = {
    "bose_2022_fomo": range(1, 6),
    "bose_2022_rses": range(0, 4),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Age': 'cov_age',
 'Gender': 'cov_gender',
 'Area of Residence': 'cov_residence',
 'Education Qualification': 'cov_education',
 'How often do you check social media?': 'cov_social_media_checks'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'Participant': 'row number', 'Total*': 'scale score', 'Q*': 'product of two answers'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL))
    d.columns = [str(c).strip() for c in d.columns]
    wording = list(d.columns)[-11:-1]
    assert wording[0].startswith("On the whole") and wording[-1].startswith("I take a positive")
    d = d.rename(columns=dict(zip(wording, rng("rses_", 1, 10))))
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
