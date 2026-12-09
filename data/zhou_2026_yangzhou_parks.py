#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.28854707.v7
# DOI: 10.6084/m9.figshare.28854707.v7 (data)
#   Zhou Q (2026). The well-being mechanism of Yangzhou's park system [Data set]. figshare. https://doi.org/10.6084/m9.figshare.28854707.v7
# License: CC BY 4.0 (figshare record)
# Data: data_all_items.sav (SPSS, Chinese value labels, used for the covariate codes; questionnaire.docx is the English questionnaire), 1,189 respondents.
#   Not carried: residential place and district (geographic), favourite parks (free text), park category and exposure
#   counts, visit frequency / timing / activity flags (single behavioural questions), derived dichotomies and age bands,
#   and the factor-score files.
# Covariates: gender, age (years), education, monthly income band, occupation.
# Screens: 1 whole-row duplicate over items + covariates (a varied adjacent pair, rows 1012-1013); kept, pinned.
# PII: residential place (free-text address to community level) and street district dropped (geographic).
# Item text: not shipped -- cheap later: questionnaire.docx (English) carries the statements.
import io
import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = Path(os.environ.get("IRW_OUT_DIR") or REPO_ROOT / "automated_finding" / "irw_output")
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://ndownloader.figshare.com/files/64316181'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 1189
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 1
ID_COL = None
COVS = {'sex': 'cov_gender',
 '※exact_age': 'cov_age',
 '※specific_edu': 'cov_education',
 '※specific_income': 'cov_income',
 '※occupuation': 'cov_occupation'}
COV_MAPS = {'cov_gender': {1.0: 'male', 2.0: 'female'},
 'cov_education': {1.0: 'below_high_school', 2.0: 'junior_college', 3.0: 'bachelor', 4.0: 'master', 5.0: 'doctorate'},
 'cov_income': {1.0: 'lt_1000', 2.0: '1001_3000', 3.0: '3001_5000', 4.0: '5001_10000', 5.0: 'gt_10000'},
 'cov_occupation': {1.0: 'student',
                    2.0: 'retired_or_not_working',
                    3.0: 'enterprise',
                    4.0: 'individual',
                    5.0: 'other'}}
RENAME = {}
BLOCKS = {'zhou_2026_yzparks_park_quality': ['pq1', 'pq2', 'pq3', 'pq4', 'pq5', 'pq6'],
 'zhou_2026_yzparks_place_attachment': ['pa1', 'pa2', 'pa3', 'pa4', 'pa5', 'pa6', 'pa7'],
 'zhou_2026_yzparks_wellbeing': ['wb01', 'wb02', 'wb03', 'wb04', 'wb05', 'wb06', 'wb07', 'wb08', 'wb09', 'wb10']}
# (lo, hi) response range per table
RANGES = {'zhou_2026_yzparks_park_quality': (1, 4),
 'zhou_2026_yzparks_place_attachment': (1, 5),
 'zhou_2026_yzparks_wellbeing': (1, 5)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'※number': 'survey number (row id used instead)',
 '※residential_place': 'geographic, dropped',
 '※district': 'geographic, dropped',
 '※favourite_parks': 'free text',
 '※favourite_park_scale': 'park category of favourite park (text)',
 'park_scale': 'park category of favourite park (coded)',
 'subjective_proximity': 'single access / visit behaviour question or derived exposure measure',
 '※exposure_park_amount': 'single access / visit behaviour question or derived exposure measure',
 'park_exposure': 'single access / visit behaviour question or derived exposure measure',
 'travel_time': 'single access / visit behaviour question or derived exposure measure',
 'subjective_convenience': 'single access / visit behaviour question or derived exposure measure',
 'sujective_frequency': 'single access / visit behaviour question or derived exposure measure',
 'visit_frequency': 'single access / visit behaviour question or derived exposure measure',
 'visit_interval': 'single access / visit behaviour question or derived exposure measure',
 'visit_duration': 'single access / visit behaviour question or derived exposure measure',
 'activity_intensity': 'single access / visit behaviour question or derived exposure measure',
 'leisure_specialisation': 'single access / visit behaviour question or derived exposure measure',
 'space_sociality': 'single access / visit behaviour question or derived exposure measure',
 '※stroll': 'park-activity multiple-choice flag',
 '※execrise': 'park-activity multiple-choice flag',
 '※socialising': 'park-activity multiple-choice flag',
 '※entertainment': 'park-activity multiple-choice flag',
 '※parent_child_activity': 'park-activity multiple-choice flag',
 '※play': 'park-activity multiple-choice flag',
 '※sightseeing': 'park-activity multiple-choice flag',
 '※cultural_activity': 'park-activity multiple-choice flag',
 'age': 'derived band of a carried covariate',
 'edu': 'derived band of a carried covariate',
 'income': 'derived band of a carried covariate',
 'employment': 'derived band of a carried covariate'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    import pyreadstat, tempfile
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content); f.flush()
        d, _ = pyreadstat.read_sav(f.name, user_missing=False)
    return d


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


SRC = ['aestheic', 'abundance_fac', 'practicality_fac', 'maintenance', 'quality', 'overall_satisfaction', 'place_attraction', 'place_quality', 'place_irreplaceability', 'affective_involovement', 'self_integration', 'self_integration_the_other', 'social_opportunity', 'health_improvement', 'morbidity_reduction', 'sense_serenity', 'emotional_vitality', 'stress_relief', 'social_support', 'social_interaction', 'family_harmony', 'life_quality', 'sense_pleasure']
NEW = ['pq1', 'pq2', 'pq3', 'pq4', 'pq5', 'pq6', 'pa1', 'pa2', 'pa3', 'pa4', 'pa5', 'pa6', 'pa7', 'wb01', 'wb02', 'wb03', 'wb04', 'wb05', 'wb06', 'wb07', 'wb08', 'wb09', 'wb10']


def prep(d):
    # Items renamed by position to pq1-pq6, pa1-pa7, wb01-wb10; SRC holds the deposit's English variable names.
    return d.rename(columns=dict(zip(SRC, NEW)))


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    content = zipfile.ZipFile(io.BytesIO(r.content)).read(ZIP_MEMBER) if ZIP_MEMBER else r.content
    d = load(content)
    d.columns = [str(c).strip() for c in d.columns]
    d = d.rename(columns=RENAME)
    d = prep(d)
    assert len(d) == N_ROWS, len(d)
    if ID_COL:
        assert (d[[ID_COL, "wave"]] if "wave" in d else d[ID_COL]).duplicated().sum() == 0, "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[src] = d[src].map(lambda v: v.strip() if isinstance(v, str) else v)
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        else:
            d[cov] = d[src]
    covs = list(dict.fromkeys(COVS.values()))
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    dup_cols = items_all + [c for c in COVS if c not in items_all] + (["wave"] if "wave" in d else [])
    dups = int(d[dup_cols].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicates", dups)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", "wave"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        wv = ["wave"] if name in WAVE_TABLES else []
        src = d if (wv or "wave" not in d) else d[d["wave"] == WAVE_BASE]
        t = src[["id"] + wv + covs + items].melt(id_vars=["id"] + wv + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        if name in DROP_VALUES:
            t.loc[t["resp"].isin(DROP_VALUES[name]), "resp"] = np.nan
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + wv + covs].sort_values(["id"] + wv + ["item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
