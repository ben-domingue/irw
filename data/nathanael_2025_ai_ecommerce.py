#!/usr/bin/env python3
# Source: https://zenodo.org/records/17502785
# DOI: 10.5281/zenodo.17502785 (data)
#   Nathanael F, Tarunadjaja NN, Ong K (2025). AI For E-Commerce: Customer Satisfaction & Purchase Decision [Data set].
#   Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: "Final Responden.xlsx", sheet "Final Responses": 229 Indonesian e-commerce users; the "Likert Scale" sheet gives
#   the six-point anchors (1 = Strongly Disagree .. 6 = Strongly Agree), and the deposit's "Operational Variable
#   Table.xlsx" names every construct and gives each item's English wording and source reference.
# Tables, item = the deposit's code, constructs as the operational table names them: _responsiveness (RPS1-3),
#   _perceived_usability (PU1-3), _interactivity (ITY1-3), _chatbots (CB1-4), _image_search (IS1-4),
#   _recommendation_system (RS1-3), _customer_satisfaction (CS1-5), _purchase_decision (PD1-3). All 1-6.
# Covariates: none in the file.
# Screens: no timestamp; 8 rows repeat another's answers (straightliners and two alternating 1/4 and 4/6 patterns,
#   careless rather than copied); pinned below.
# PII: none.
# Item text: in Operational Variable Table.xlsx (English); items adapted from the cited references (ref1-ref4), so it
#   would need rights rows before shipping; not shipped this batch.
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
URL = 'https://zenodo.org/api/records/17502785/files/Final%20Responden.xlsx/content'
N_ROWS = 229
EXPECTED_DUP_ROWS = 8
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'nathanael_2025_responsiveness': ['RPS1', 'RPS2', 'RPS3'],
 'nathanael_2025_perceived_usability': ['PU1', 'PU2', 'PU3'],
 'nathanael_2025_interactivity': ['ITY1', 'ITY2', 'ITY3'],
 'nathanael_2025_chatbots': ['CB1', 'CB2', 'CB3', 'CB4'],
 'nathanael_2025_image_search': ['IS1', 'IS2', 'IS3', 'IS4'],
 'nathanael_2025_recommendation_system': ['RS1', 'RS2', 'RS3'],
 'nathanael_2025_customer_satisfaction': ['CS1', 'CS2', 'CS3', 'CS4', 'CS5'],
 'nathanael_2025_purchase_decision': ['PD1', 'PD2', 'PD3']}
# (lo, hi) response range per table
RANGES = {'nathanael_2025_responsiveness': (1, 6),
 'nathanael_2025_perceived_usability': (1, 6),
 'nathanael_2025_interactivity': (1, 6),
 'nathanael_2025_chatbots': (1, 6),
 'nathanael_2025_image_search': (1, 6),
 'nathanael_2025_recommendation_system': (1, 6),
 'nathanael_2025_customer_satisfaction': (1, 6),
 'nathanael_2025_purchase_decision': (1, 6)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Final Responses")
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
