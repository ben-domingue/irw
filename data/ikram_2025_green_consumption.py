#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/w5mgykm85c
# DOI: 10.17632/w5mgykm85c (data)
#   Ikram T (2025). The Architecture of Intention: A Moderated Mediation Model of Green Self-Identity and Social
#   Influence in Sustainable Consumption [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley record)
# Data: CSC DATA CODING.csv, 1,095 consumers in Pakistan (the record's abstract says 1,092). Codes only, 1-5. Block
#   names from the record's abstract and the SmartPLS reports in the deposit: SR sense of retribution, AI access to
#   information, LPP labelling & peer pressure (the three Consumer Sustainability Consciousness triggers), GSI green
#   self-identity, SI social influence, GCI green consumption intention. The five .xlsx files are SmartPLS output.
# Covariates: the eight demographic columns as deposited codes (no value labels in the deposit).
# Screens: whole-row duplicates over items + covariates pinned below; no timestamp column.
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
URL = "https://data.mendeley.com/public-files/datasets/w5mgykm85c/files/7405d566-f684-449d-93dd-53deb441aed0/file_downloaded"
N_ROWS = 1095
EXPECTED_DUP_ROWS = 0
ID_COL = "RESPONDENT NO"
PREF = {"SR": ("sense_of_retribution", 6), "AI": ("access_to_information", 4), "LPP": ("labelling_peer_pressure", 4),
        "GSI": ("green_self_identity", 3), "SI": ("social_influence", 4), "GCI": ("green_consumption_intent", 3)}
BLOCKS = {f"ikram_2025_{n}": [f"{k}{i}" for i in range(1, s + 1)] for k, (n, s) in PREF.items()}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {"GENERATION": "cov_generation", "GENDER": "cov_gender", "MARITAL STATUS": "cov_marital_status",
        "EDU LEVEL": "cov_education", "EMPLOYMENT STATUS": "cov_employment", "MONTHLY INCOME": "cov_income",
        "URBAN/RURAL": "cov_urban_rural", "ENVIRONMENTAL AWARENESS": "cov_environmental_awareness"}
COV_FUNCS = {}
NOT_CARRIED = {}


def load(content):
    d = pd.read_csv(io.BytesIO(content))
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
