#!/usr/bin/env python3
# Source: https://zenodo.org/records/15112867
# DOI: 10.5281/zenodo.15112867 (data)
#   Harlianto J, Delfiani W, Prasetyaningsih PW (2025). Work-Life Balance, Employee Well-Being, and Quiet Quitting
#   [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: Data WLB EWB QQ.xlsx, sheet Data: 250 Indonesian employees (NO runs to 258). Codes only; every response
#   within 1-5. The record names three constructs, and the codes group into them: work-life balance as its four
#   directional sub-dimensions (WIPL work interference with personal life, PLIW personal life interference with
#   work, PLEW personal life enhancement of work, WEPL work enhancement of personal life), employee well-being as
#   four (PWB psychological, SOWB social, WWB workplace, SUWB subjective), and quiet quitting (QQ1-9). Two more
#   blocks, ICM1-4 and ICD1-3, are not named anywhere in the deposit and ship under their codes.
# Covariates: none in the file.
# Screens: no timestamp column. 31 of 250 rows give one value per block on every block, 27 of them in file rows
#   128-178; 18 whole-row duplicates among them (15 straightliners, 5 block-constant pairs). Kept as deposited,
#   pinned below; the dictionary Notes state the straightlining.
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
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://zenodo.org/api/records/15112867/files/Data%20WLB%20EWB%20QQ.xlsx/content"
N_ROWS = 250
EXPECTED_DUP_ROWS = 18
ID_COL = "NO"
BLOCKS = {
    "harlianto_2025_work_life_balance": ["WIPL1", "WIPL2", "WIPL3", "PLIW1", "PLIW2", "PLEW1", "PLEW2", "WEPL1", "WEPL2"],
    "harlianto_2025_icm": ["ICM1", "ICM2", "ICM3", "ICM4"],
    "harlianto_2025_icd": ["ICD1", "ICD2", "ICD3"],
    "harlianto_2025_employee_wellbeing": ["PWB1", "PWB2", "PWB3", "SOWB1", "SOWB2", "SOWB3", "WWB1", "WWB2", "WWB3",
                                          "SUWB1", "SUWB2", "SUWB3"],
    "harlianto_2025_quiet_quitting": [f"QQ{i}" for i in range(1, 10)],
}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {}
COV_FUNCS = {}
NOT_CARRIED = {}


def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Data")
    d.columns = [str(c).strip() for c in d.columns]
    return d



def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load(get(URL))
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicate submissions, over the substantive columns (items + covariate sources)
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = list(COVS.values())
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs)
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
