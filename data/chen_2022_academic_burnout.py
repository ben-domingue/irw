#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpsyg.2022.964169.s002 (figshare 21540246, supplement of the paper)
# DOI: 10.3389/fpsyg.2022.964169 (paper)
#   Chen K, Liu F, Mou L, Zhao P, Guo L (2022). How physical exercise impacts academic burnout in college students: The
#   mediating effects of self-efficacy and resilience. Frontiers in Psychology.
# License: CC BY 4.0
# Data: 1,270 Chinese undergraduates. The columns are only numbered; blocks were identified by matching the file's totals.
#   chen_2022_pars3 -- Q1-Q3, Physical Activity Rating Scale (intensity, duration, frequency), 1-5.
#   chen_2022_gses10 -- Q4-Q13, General Self-Efficacy Scale, 1-4; the sum equals the source total S in every row.
#   chen_2022_cdrisc25 -- Q14-Q38, Connor-Davidson Resilience Scale, 1-5; the sum equals R in every row.
#   chen_2022_academic_burnout -- Q39-Q58, 20 items, 1-5; the sum equals A in every row. Some items correlate near zero
#     or negatively with the rest, which fits unreversed positively worded items. Nothing is recoded.
# Dropped cells: 4 answers of 5 on the 4-point self-efficacy scale.
# Repeated rows: 4 rows give the same varied answers as an earlier row on every item. The source does not explain
#   them: all match on gender, two on major, none on grade. Every row is kept, and cov_repeated_row is 1 on the later
#   one (irw#4142).
# Covariates: gender, major and grade as the source's codes, which the file does not label. PII: none.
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
URL = "https://ndownloader.figshare.com/files/38179140"
N_ROWS = 1270
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_FLAGGED = 4
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "chen_2022_pars3": rng("Q", 1, 3),
    "chen_2022_gses10": rng("Q", 4, 13),
    "chen_2022_cdrisc25": rng("Q", 14, 38),
    "chen_2022_academic_burnout": rng("Q", 39, 58),
}
PERMITTED = {
    "chen_2022_pars3": range(1, 6),
    "chen_2022_gses10": range(1, 5),
    "chen_2022_cdrisc25": range(1, 6),
    "chen_2022_academic_burnout": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {'chen_2022_gses10': 4}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'gender': 'cov_gender', 'major': 'cov_major', 'grade': 'cov_grade'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'P': 'scale total or group',
 'S': 'scale total or group',
 'R': 'scale total or group',
 'A': 'scale total or group',
 'E': 'scale total or group',
 'B': 'scale total or group',
 'A.1': 'scale total or group',
 'L/M/H': 'scale total or group'}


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
