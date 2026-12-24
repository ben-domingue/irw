#!/usr/bin/env python3
# Source: https://doi.org/10.3389/feduc.2023.1166018.s002 (figshare 24580135, supplement of the paper)
# DOI: 10.3389/feduc.2023.1166018 (paper)
#   Max A-L, Weitzel H, Lukas S (2023). Factors influencing the development of pre-service science teachers'
#   technological pedagogical content knowledge in a pedagogical makerspace. Frontiers in Education.
# License: CC BY 4.0
# Data: 495 German pre-service science teachers in four cohorts, before (wave 0) and after (wave 1) project work.
#   max_2023_digital_intention (INT_01-05), max_2023_tpack (T1_01-04, T2_01-09), max_2023_tech_acceptance (TAM_01-09),
#   max_2023_self_efficacy (SW_01-10), all 1-4; max_2023_motivation (KIM_01-12), 1-5.
# Rescaling undone: the file squeezes 5-point answers onto 1-4 (1, 1.75, 2.5, 3.25, 4). KIM is put back to 1-5.
#   Cohort 1 (29 people) answered T1, T2, TAM and SW on 5 points and the other cohorts on 4, so cohort 1 is left out of
#   those three tables: the same item name would otherwise carry two different scales.
# Missing: -9 in the source. treat is the source's Intervention column. Covariates: cohort; gender as coded, unlabelled.
# PII: none. Item text: the file has no wording.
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
URL = "https://ndownloader.figshare.com/files/43175017"
N_ROWS = 750
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


SCALES = {"INT": 5, "T1": 4, "T2": 9, "TAM": 9, "SW": 10, "KIM": 12}


def col(s, i):
    return f"{s}_{i:02d}"
BLOCKS = {
    "max_2023_digital_intention": [col("INT", i) for i in range(1, 6)],
    "max_2023_tpack": [col("T1", i) for i in range(1, 5)] + [col("T2", i) for i in range(1, 10)],
    "max_2023_tech_acceptance": [col("TAM", i) for i in range(1, 10)],
    "max_2023_self_efficacy": [col("SW", i) for i in range(1, 11)],
    "max_2023_motivation": [col("KIM", i) for i in range(1, 13)],
}
PERMITTED = {
    "max_2023_digital_intention": range(1, 5),
    "max_2023_tpack": range(1, 5),
    "max_2023_tech_acceptance": range(1, 5),
    "max_2023_self_efficacy": range(1, 5),
    "max_2023_motivation": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'wave': 'wave', 'Intervention': 'treat', 'Kohorte': 'cov_cohort', 'Geschlecht': 'cov_gender'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    s = pd.read_csv(fetch(URL), sep=None, engine="python", encoding="utf-8-sig", decimal=",").replace(-9, np.nan)
    assert len(s) == 495
    s.insert(0, "id", range(1, len(s) + 1))
    parts = []
    for w in (0, 1):
        p = s[["id", "Kohorte", "Geschlecht", "Intervention"]].copy()
        p["wave"] = w
        for scale, k in SCALES.items():
            for i in range(1, k + 1):
                v = s[f"{scale}{w}_{i:02d}"].astype(float)
                if scale == "KIM":
                    v = (v - 1) / 0.75 + 1
                elif scale != "INT":
                    v = v.where(s["Kohorte"] != 1)
                p[col(scale, i)] = v
        parts.append(p)
    d = pd.concat(parts, ignore_index=True)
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
