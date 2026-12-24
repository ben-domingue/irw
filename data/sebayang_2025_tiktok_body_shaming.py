#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.17982461
# DOI: 10.5281/zenodo.17982461 (data)
#   Sebayang AJ, Wiratno KZMJ, Umbas RF (2025). Pengaruh penggunaan TikTok secara aktif terhadap perilaku body shaming
#   dan self-esteem [Data set]. Zenodo.
# License: CC BY 4.0
# Data: 121 Indonesian respondents, 11 statements answered 1-5, in the three groups the sheet's top header marks:
#   sebayang_2025_tiktok_use (q1-q4), sebayang_2025_body_shaming (q5-q8), sebayang_2025_self_esteem (q9-q11).
#   The grouping is the depositors'. The self-esteem statements are about worry over one's body, so a higher answer
#   means lower self-esteem. The deposit does not label 1 and 5.
# Items: q1-q11 are positions in the sheet; the source has no codes. No covariates in the file. PII: none.
# Item text: not shipped; the Indonesian wording is the third row of the sheet.
# Screens: 7 repeated and 9 straight-lined rows over the 11 items, kept: chance repeats are plausible at this length.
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
URL = "https://zenodo.org/api/records/17982461/files/Data%20Kuisioner%20Research_%20Pengaruh%20Penggunaan%20Tiktok%20Secara%20Aktif%20terhadap%20perilaku%20Body%20Shaming%20dan%20Self-esteem%20.xlsx/content"
N_ROWS = 121
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "sebayang_2025_tiktok_use": rng("q", 1, 4),
    "sebayang_2025_body_shaming": rng("q", 5, 8),
    "sebayang_2025_self_esteem": rng("q", 9, 11),
}
PERMITTED = {
    "sebayang_2025_tiktok_use": range(1, 6),
    "sebayang_2025_body_shaming": range(1, 6),
    "sebayang_2025_self_esteem": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'nomor': 'row number'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL), header=None).iloc[3:].reset_index(drop=True)
    d.columns = ["nomor"] + rng("q", 1, 11)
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
