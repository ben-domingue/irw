#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/31711435
# DOI: 10.6084/m9.figshare.31711435 (data)
#   Madhyamapurush W (2026). Factors Influencing Customer Satisfaction and Behavioral Intention in Local Food Tourism:
#   A Structural Equation Modeling Approach [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: "Underlying Data.xlsx": sheet Raw_Data, 380 tourists at Thai local-food destinations; sheet
#   Variable_Interpretation names each code's construct; sheet Questionnaire_Items gives every item's wording and the
#   scale (Likert 1-5). Questionnaire.docx is also deposited.
# Tables, item = the deposit's code, constructs from Variable_Interpretation: _food_quality (FQ1-4), _authenticity
#   (AU1-4), _service_quality (SQ1-4), _physical_environment (PE1-4), _perceived_value (PV1-4), _satisfaction (CS1-4),
#   _behavioral_intention (BI1-4), _cultural_experience (CE1-4).
# Covariates: cov_gender, cov_age_group, cov_nationality (domestic / international), cov_travel_purpose (as labelled).
# Screens: no timestamp; no whole-row duplicates.
# PII: none.
# Item text: Questionnaire_Items sheet (English stems); cheap to build later.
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
URL = 'https://ndownloader.figshare.com/files/62765851'
N_ROWS = 380
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'AgeGroup': 'cov_age_group',
 'Gender': 'cov_gender',
 'Nationality': 'cov_nationality',
 'TravelPurpose': 'cov_travel_purpose'}
COV_MAPS = {}
BLOCKS = {'madhyamapurush_2026_food_quality': ['FQ1', 'FQ2', 'FQ3', 'FQ4'],
 'madhyamapurush_2026_authenticity': ['AU1', 'AU2', 'AU3', 'AU4'],
 'madhyamapurush_2026_service_quality': ['SQ1', 'SQ2', 'SQ3', 'SQ4'],
 'madhyamapurush_2026_physical_environment': ['PE1', 'PE2', 'PE3', 'PE4'],
 'madhyamapurush_2026_perceived_value': ['PV1', 'PV2', 'PV3', 'PV4'],
 'madhyamapurush_2026_satisfaction': ['CS1', 'CS2', 'CS3', 'CS4'],
 'madhyamapurush_2026_behavioral_intention': ['BI1', 'BI2', 'BI3', 'BI4'],
 'madhyamapurush_2026_cultural_experience': ['CE1', 'CE2', 'CE3', 'CE4']}
# (lo, hi) response range per table
RANGES = {'madhyamapurush_2026_food_quality': (1, 5),
 'madhyamapurush_2026_authenticity': (1, 5),
 'madhyamapurush_2026_service_quality': (1, 5),
 'madhyamapurush_2026_physical_environment': (1, 5),
 'madhyamapurush_2026_perceived_value': (1, 5),
 'madhyamapurush_2026_satisfaction': (1, 5),
 'madhyamapurush_2026_behavioral_intention': (1, 5),
 'madhyamapurush_2026_cultural_experience': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name='Raw_Data')
    d.columns = [str(c).strip() for c in d.columns]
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
