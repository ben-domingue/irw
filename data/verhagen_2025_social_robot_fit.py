#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/30871880
# DOI: 10.6084/m9.figshare.30871880 (data)
#   Verhagen T, van de Sanden S, Nas EH, Hindriks K (2025). "Public dataset." Data of manuscript "Does it fit? The
#   impact of perceived contextual fit on customer satisfaction with social robots in retail" (International Journal
#   of Social Robotics) [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: the deposit's one CSV: 224 shoppers who met a social robot in a store. Column headers name the scales (with the
#   depositor's spelling): "Task Technolofy Fit_1-3", "Individual Technolofy Fit_1-3", "Store Technolofy Fit_1-3"
#   (1-5), "Satisfactionrobot_1-4" and "Statisfactionstore_1" / "Satisfactionstore_2-4" (1-7).
# Tables: item = a short code derived from the header, scale abbreviation + the header's own item number (Task
#   Technolofy Fit_2 -> TTF2, Satisfactionrobot_3 -> SATR3, Satisfactionstore_4 -> SATS4); the rename is listed in
#   load() below. _task_technology_fit, _individual_tech_fit, _store_technology_fit (1-5), _robot_satisfaction,
#   _store_satisfaction (1-7). Purchaseinvolvement is a single item: not carried.
# Covariates: cov_gender_code, cov_age_band, cov_shopping_frequency (unlabelled codes, carried as coded).
# Screens: no timestamp; 2 rows repeat another row; pinned below. One cell (row 1, Task Technolofy Fit_2) holds the
#   header text instead of an answer; it is set missing (asserted to be the only such cell).
# PII: none.
# Item text: not shipped -- codes only in the deposit.
import io
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://ndownloader.figshare.com/files/60328019'
N_ROWS = 224
EXPECTED_DUP_ROWS = 2
ID_COL = None
WAVE_COL = None
COVS = {'Age': 'cov_age_band', 'Gender': 'cov_gender_code', 'Shopping frequency': 'cov_shopping_frequency'}
COV_MAPS = {}
BLOCKS = {'verhagen_2025_task_technology_fit': ['TTF1', 'TTF2', 'TTF3'],
 'verhagen_2025_individual_tech_fit': ['ITF1', 'ITF2', 'ITF3'],
 'verhagen_2025_store_technology_fit': ['STF1', 'STF2', 'STF3'],
 'verhagen_2025_robot_satisfaction': ['SATR1', 'SATR2', 'SATR3', 'SATR4'],
 'verhagen_2025_store_satisfaction': ['SATS1', 'SATS2', 'SATS3', 'SATS4']}
# (lo, hi) response range per table
RANGES = {'verhagen_2025_task_technology_fit': (1, 5),
 'verhagen_2025_individual_tech_fit': (1, 5),
 'verhagen_2025_store_technology_fit': (1, 5),
 'verhagen_2025_robot_satisfaction': (1, 7),
 'verhagen_2025_store_satisfaction': (1, 7)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Purchaseinvolvement': 'single item'}

REN = {"Task Technolofy Fit_%d": "TTF%d", "Individual Technolofy Fit_%d": "ITF%d", "Store Technolofy Fit_%d": "STF%d",
       "Satisfactionrobot_%d": "SATR%d", "Satisfactionstore_%d": "SATS%d", "Statisfactionstore_%d": "SATS%d"}


def load(content):
    d = pd.read_csv(io.BytesIO(content), sep=None, engine="python", encoding="utf-8-sig")
    d.columns = [str(c).strip() for c in d.columns]
    ren = {}
    for src, dst in REN.items():
        for k in range(1, 5):
            if src % k in d.columns:
                ren[src % k] = dst % k
    assert len(ren) == 17, sorted(ren)
    d = d.rename(columns=ren)
    items = list(ren.values())
    num = d[items].apply(pd.to_numeric, errors="coerce")
    bad = num.isna() & d[items].notna()
    assert int(bad.values.sum()) == 1 and bad.loc[0, "TTF2"], "expected one corrupt cell"   # row 1 TTF2 holds header text
    d[items] = num
    return d


def prep(d):
    return d


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = load(r.content)
    assert len(d) == N_ROWS, len(d)
    d = prep(d)
    dups = int(d.drop(columns=[c for c in (ID_COL,) if c], errors="ignore").duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d.duplicated([ID_COL] + ([WAVE_COL] if WAVE_COL else [])).any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        assert not WAVE_COL
        d["id"] = range(1, len(d) + 1)
    if WAVE_COL:
        d["wave"] = d[WAVE_COL]
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = (["wave"] if WAVE_COL else []) + list(COVS.values())
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", WAVE_COL} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
