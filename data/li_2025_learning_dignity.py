#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.15074720
# DOI: 10.5281/zenodo.15074720 (data)
#   Li Z, Wang L, Fan W, Cheng M, Sun W, Yang Z (2025). Learning for dignity: The relationship between self-esteem and
#   learning engagement in middle school students, a moderated mediation model [Data set]. Zenodo.
# License: CC BY 4.0
# Data: Chinese middle-school students. The file has prefixes only; the instruments below are read from the prefix (pinyin
#   initials), the item count, the scale and the item correlations, and the deposit does not name them.
#   li_2025_dignity_engagement -- XT1-17, learning engagement, 1-7.
#   li_2025_dignity_self_efficacy -- XN1-22, academic self-efficacy, 1-5.
#   li_2025_dignity_stress -- YL1-14, perceived stress, 1-5; items 4-7, 9, 10 and 13 barely correlate with the rest, as the
#     positively worded PSS-14 items do. Not reversed.
#   li_2025_dignity_self_esteem -- ZZ1-10, self-esteem, 1-4.
# Repeated records: 22 students of rows 1196-1224 were entered again, in the same order, among rows 1655-1683, with grade,
#   gender, location and every score identical. The second entries are dropped as a copying error; the 7 rows between them
#   match nobody and are kept (irw#4142).
# Dropped cells: XN6 = 7 on a 1-5 scale; on the 1-4 self-esteem scale one 5 and one 3.77 (a filled-in mean).
# id: `num` restarts between classes (928 values for 1,684 rows, grade and sex differ within it), so the row number is used.
# Covariates: grade and sex as coded, unlabelled. PII: none. Item text: the file has no wording.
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
URL = "https://zenodo.org/api/records/15074720/files/Learning%20for%20Dignity%20The%20Relationship%20between%20Self-esteem%20and%20Learning%20Engagement%20in%20Middle%20School%20Students%20A%20Moderated%20Mediation%20Model.xlsx/content"
N_ROWS = 1684
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 22
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "li_2025_dignity_engagement": rng("XT", 1, 17),
    "li_2025_dignity_self_efficacy": rng("XN", 1, 22),
    "li_2025_dignity_stress": rng("YL", 1, 14),
    "li_2025_dignity_self_esteem": rng("ZZ", 1, 10),
}
PERMITTED = {
    "li_2025_dignity_engagement": range(1, 8),
    "li_2025_dignity_self_efficacy": range(1, 6),
    "li_2025_dignity_stress": range(1, 6),
    "li_2025_dignity_self_esteem": range(1, 5),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {'li_2025_dignity_self_efficacy': 1, 'li_2025_dignity_self_esteem': 2}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'grade': 'cov_grade', 'gendar': 'cov_sex'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'num': 'not unique', 'loca': 'location code', '*': 'total, dummy or z-score'}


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
