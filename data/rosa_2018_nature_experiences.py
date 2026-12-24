#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpsyg.2018.01055.s001 (data sheet 1 of the paper)
# DOI: 10.3389/fpsyg.2018.01055 (paper)
#   Rosa CD, Profice CC, Collado S (2018). Nature experiences and adults' self-reported pro-environmental behaviors: The role
#   of connectedness to nature and childhood nature experiences. Frontiers in Psychology.
# License: CC BY 4.0
# Data: 216 young adults in Brazil.
#   rosa_2018_cns -- Connectedness to Nature Scale, 13 items, 1-5. CNS4 and CNS7 are headed "Reversed" in the file, correlate
#     positively with the rest and enter the file's mean as they stand: the source has already reversed them. Shipped as stored.
#   rosa_2018_peb -- pro-environmental behaviours, 10 items, 1-5.
# Dropped cells: 7 and 14 fractional answers, means filled in for missing ones.
# Left out: childhood and current contact with nature (single items), scale means.
# Covariates: gender, age (nine filled-in means blanked). PII: none.
# Item text: not shipped; the file's headers carry English wording, the survey was run in Brazil.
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
URL = "https://ndownloader.figshare.com/files/12208436"
N_ROWS = 216
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "rosa_2018_cns": rng("CNS", 1, 13),
    "rosa_2018_peb": rng("PEB", 1, 10),
}
PERMITTED = {
    "rosa_2018_cns": range(1, 6),
    "rosa_2018_peb": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {'rosa_2018_cns': 7, 'rosa_2018_peb': 14}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Age': 'cov_age', 'Gender': 'cov_gender'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL), header=None, skiprows=3)
    head = pd.read_excel(fetch(URL), header=None, nrows=3).iloc[2].astype(str)
    names = ["id"] + rng("CNS", 1, 13) + rng("PEB", 1, 10) + ["Age", "Gender"]
    assert all(h.replace("CN3", "CNS3").startswith(n + "_") for h, n in zip(head[1:26], names[1:]) if n != "Age"), list(head)
    d = d.iloc[:, :26].set_axis(names, axis=1)
    d["Age"] = d["Age"].where(d["Age"] % 1 == 0).astype("Int64")
    d["Gender"] = d["Gender"].map({0: "man", 1: "woman"})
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
