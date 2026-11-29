#!/usr/bin/env python3
# Source: https://zenodo.org/records/18767842
# DOI: 10.5281/zenodo.18767842 (data)
#   Rasyidin R, Ras N (2026). AI-Enabled Multilingual E-Menu Systems for Smart Restaurant Ordering: Examining Trust,
#   Efficiency, and Customer Satisfaction [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: Datamultilingual1.xlsx, Sheet1: 230 restaurant customers in Jakarta, 1-5. The record's abstract names the six
#   constructs: AI interaction quality (PAIQ), ease-of-use perception (PEOU), trust in AI systems (TRUST), service
#   efficiency (EFF), customer satisfaction (SAT) and intention to use (CUI).
# Tables, item = the deposit's code, constructs as the abstract names them.
# Covariates: none in the file.
# Screens: no timestamp. 119 rows repeat another's answers: 121 of the 230 respondents straightline (all 4s or all 5s),
#   which accounts for every repeat but one pair; no varied pattern recurs. Kept and pinned; the share of
#   straightliners is high and is noted here for anyone filtering on response quality.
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
URL = 'https://zenodo.org/api/records/18767842/files/Datamultilingual1.xlsx/content'
N_ROWS = 230
EXPECTED_DUP_ROWS = 119
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'rasyidin_2026_ai_interaction_quality': ['PAIQ1', 'PAIQ2', 'PAIQ3', 'PAIQ4', 'PAIQ5'],
 'rasyidin_2026_perceived_ease_of_use': ['PEOU1', 'PEOU2', 'PEOU3', 'PEOU4'],
 'rasyidin_2026_trust_in_ai': ['TRUST1', 'TRUST2', 'TRUST3', 'TRUST4'],
 'rasyidin_2026_service_efficiency': ['EFF1', 'EFF2', 'EFF3', 'EFF4'],
 'rasyidin_2026_customer_satisfaction': ['SAT1', 'SAT2', 'SAT3'],
 'rasyidin_2026_intention_to_use': ['CUI1', 'CUI2', 'CUI3']}
# (lo, hi) response range per table
RANGES = {'rasyidin_2026_ai_interaction_quality': (1, 5),
 'rasyidin_2026_perceived_ease_of_use': (1, 5),
 'rasyidin_2026_trust_in_ai': (1, 5),
 'rasyidin_2026_service_efficiency': (1, 5),
 'rasyidin_2026_customer_satisfaction': (1, 5),
 'rasyidin_2026_intention_to_use': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    d = d.dropna(how="all").reset_index(drop=True)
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
