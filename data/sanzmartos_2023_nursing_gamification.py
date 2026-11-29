#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/KZ7600
# DOI: 10.7910/DVN/KZ7600 (data)
#   Sanz Martos S (2023). Replication blinder Data for Effectiveness of gamification in nursing degree education: A
#   quasi-experimental study [Data set]. Harvard Dataverse. (The same file is also deposited as Dataverse EDZSBJ.)
# License: CC0 1.0 (Dataverse dataset licence)
# Data: "Suplementary file 1.xlsx", Hoja1: Spanish nursing students in a gamification quasi-experiment; 133 rows, six of
#   which repeat a participant's row exactly (same Participant number, every column) and are dropped (asserted),
#   leaving 127. A ten-item satisfaction questionnaire (Item 1..Item 10, 1-5) is answered before and after the
#   gamified session; the twenty knowledge questions (Knowledge 1-20, 0/1 scored) once.
# Tables: _session_satisfaction (item = Item1..Item10 at both waves, wave = pre / post; the header "Item 5" and
#   "Item 1" spellings are normalised, and the post block's columns, which pandas reads as "Item 1.1" .., are mapped
#   back by position) and _nursing_knowledge (Knowledge1-20, 0/1, single administration). Totals and means are not
#   carried, nor the yes/no adjective checklist.
# Covariates: cov_gender, cov_age (years), cov_prior_knowledge (prior knowledge of gamification, yes/no).
# Screens: no timestamp; six exact duplicate participant rows dropped. After that, 44 participant-waves repeat
#   another's answers and demographics: 55 of 127 post-session satisfaction blocks straightline (all 5s), which accounts
#   for them; pinned below.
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
URL = 'https://dataverse.harvard.edu/api/access/datafile/7588152'
N_ROWS = 254
EXPECTED_DUP_ROWS = 44
ID_COL = 'Participant'
WAVE_COL = 'wave_label'
COVS = {'Age': 'cov_age', 'Gender': 'cov_gender', 'Previous Knowledge about gamification': 'cov_prior_knowledge'}
COV_MAPS = {'cov_gender': {'Men': 'men', 'Women': 'women'}, 'cov_prior_knowledge': {'No': 'no', 'Yes': 'yes'}}
BLOCKS = {'sanzmartos_2023_session_satisfaction': ['Item1',
                                          'Item2',
                                          'Item3',
                                          'Item4',
                                          'Item5',
                                          'Item6',
                                          'Item7',
                                          'Item8',
                                          'Item9',
                                          'Item10'],
 'sanzmartos_2023_nursing_knowledge': ['Knowledge1',
                                       'Knowledge2',
                                       'Knowledge3',
                                       'Knowledge4',
                                       'Knowledge5',
                                       'Knowledge6',
                                       'Knowledge7',
                                       'Knowledge8',
                                       'Knowledge9',
                                       'Knowledge10',
                                       'Knowledge11',
                                       'Knowledge12',
                                       'Knowledge13',
                                       'Knowledge14',
                                       'Knowledge15',
                                       'Knowledge16',
                                       'Knowledge17',
                                       'Knowledge18',
                                       'Knowledge19',
                                       'Knowledge20']}
# (lo, hi) response range per table
RANGES = {'sanzmartos_2023_session_satisfaction': (1, 5), 'sanzmartos_2023_nursing_knowledge': (0, 1)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    rep = d.duplicated()
    assert rep.sum() == 6 and not d[~rep]["Participant"].duplicated().any()
    d = d[~rep].reset_index(drop=True)
    cols = list(d.columns)
    i_pre = cols.index("Item 1")
    i_post = cols.index("Item 1.1")
    pre = {cols[i_pre + k]: f"Item{k + 1}" for k in range(10)}
    post = {cols[i_post + k]: f"Item{k + 1}" for k in range(10)}
    assert cols[i_pre + 10] == "Total_pre" and cols[i_post + 10] == "Total_post"
    know = {f"Knowledge {k}": f"Knowledge{k}" for k in range(1, 21)}
    cv = ["Participant", "Gender", "Age", "Previous Knowledge about gamification"]
    a = d[cv + list(pre) + list(know)].rename(columns={**pre, **know})
    a["wave_label"] = "pre"
    b = d[cv + list(post)].rename(columns=post)
    b["wave_label"] = "post"
    return pd.concat([a, b], ignore_index=True)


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
