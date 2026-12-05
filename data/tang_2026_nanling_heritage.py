#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/4vrmr6d86g
# DOI: 10.17632/4vrmr6d86g (data)
#   Tang HJ (2026). Authenticity that must be internalized: Object-related authenticity, place attachment and
#   conservation expectancy in an ethnic heritage corridor [Data set]. Mendeley Data, v1.
# License: CC BY 4.0 (Mendeley record)
# Data: "459 - fomal.xlsx": 459 tourists and residents of the Nanling region (China), surveyed July 2026; every
#   header is "CODE full English stem", 1-7. The deposit's second file ("research datas 449 - 411 -formal.xlsx")
#   is the 411 valid responses the paper analysed; every one of its 411 rows is a row of the 459 file (checked
#   2026-12-04), so the 459 file is shipped and the subset is not. Seven blocks of seven, split on the code
#   prefix: OAC objective authenticity, CAC constructive authenticity, PD place dependence, PAF place affect,
#   PI place identity, VAL conservation valence, EXP conservation expectancy (the deposit title's "conservation
#   expectancy" model). Anchors are not stated anywhere in the deposit.
# Covariates: S1-S10, value labels parsed from the deposit's own headers ("1 = Male; 2 = Female"). S10 (attitude
#   to heritage tourism development, 1 = strongly support ... 7 = strongly oppose) is a single item, carried as a
#   covariate.
# Screens: no whole-row duplicates over items + covariates; no straightliners. Num. (1-500, unique) is the id.
# PII: none.
# Item text: shipped (header 'CODE stem'; the depositor's English, the Chinese wording is not deposited; no anchors).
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
URL = "https://data.mendeley.com/public-files/datasets/4vrmr6d86g/files/963cb8ae-1028-4ac0-8c3d-e272d48455fe/file_downloaded"
N_ROWS = 459
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = "Num."
PREFIX = {"tang_2026_objective_authenticity": "OAC", "tang_2026_constructive_authenticity": "CAC",
          "tang_2026_place_dependence": "PD", "tang_2026_place_affect": "PAF",
          "tang_2026_place_identity": "PI", "tang_2026_conservation_valence": "VAL",
          "tang_2026_conservation_expectancy": "EXP"}
BLOCKS = {k: [f"{p}{i}" for i in range(1, 8)] for k, p in PREFIX.items()}
RANGES = {k: (1, 7) for k in BLOCKS}
COVS = {"S1": "cov_relationship_to_region", "S2": "cov_gender", "S3": "cov_age_group", "S4": "cov_education",
        "S5": "cov_occupation", "S6": "cov_residence_length", "S7": "cov_visits_past_3y",
        "S8": "cov_local_ethnic_or_craft", "S9": "cov_income", "S10": "cov_heritage_tourism_attitude"}
COV_FUNCS = {}
NOT_CARRIED = {}
LABELS = {}


def load(content):
    d = pd.read_excel(io.BytesIO(content))
    codes = {}
    for c in d.columns:
        m = re.match(r"(S\d+|OAC\d|CAC\d|PD\d|PAF\d|PI\d|VAL\d|EXP\d) ", str(c))
        if m:
            codes[c] = m.group(1)
            if m.group(1).startswith("S"):
                LABELS[m.group(1)] = {int(k): v.strip() for k, v in re.findall(r"(\d+) = ([^;]+)", str(c))}
    d = d.rename(columns=codes)
    assert len(codes) == 59, len(codes)
    for src, cov in COVS.items():
        if src != "S10":
            lab = LABELS[src]
            COV_FUNCS[cov] = (lambda lab: lambda v: None if pd.isna(v) else slug(lab[int(v)]))(lab)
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
    # whole-row duplicates over the substantive columns, after the drops made in load()
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    straight = int((d[items_all].apply(pd.to_numeric).nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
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
        assert len(items) >= 2, (name, "single-item table")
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
