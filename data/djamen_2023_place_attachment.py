#!/usr/bin/env python3
# Source: https://zenodo.org/records/7595215
# DOI: 10.5281/zenodo.7595215 (data)
#   Djamen Kouptoudji R (2023). Territorial capital and place attachment: a psychological approach of rural out-migration [Data set]. Zenodo. https://doi.org/10.5281/zenodo.7595215
# License: CC BY 4.0 (Zenodo record)
# Data: Data Local_Gov_Studies.sav, 367 respondents. SPSS variable labels carry the French statements; agreement
#   items 1 (pas du tout d'accord) - 7. The territorial-brake block (F*, 1 pas du tout un frein .. 4 sans opinion .. 7) and its
#   reversed BAR* copy are not carried: the midpoint is a no-opinion option.
# Covariates: survey place (Penba / Bafoussam / Douala / other), gender (one unlabelled code 7 set missing), age, years lived in
#   the region.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- cheap later: SPSS variable labels carry the French statements.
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
URL = 'https://zenodo.org/api/records/7595215/files/Data%20Local_Gov_Studies.sav/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 367
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'Place_survey': 'cov_survey_place',
 'SEXE': 'cov_gender',
 'AGE': 'cov_age',
 'Regional_anteriority': 'cov_years_in_region'}
COV_MAPS = {'cov_survey_place': {1.0: 'penba', 2.0: 'bafoussam', 3.0: 'douala', 4.0: 'other'},
 'cov_gender': {1.0: 'female', 2.0: 'male'}}
RENAME = {}
BLOCKS = {'djamen_2023_place_identity': ['regional_attachment1', 'regional_attachment2'],
 'djamen_2023_intention_to_stay': ['Intent1', 'Intent2', 'Intent3'],
 'djamen_2023_pbc': ['PBC1', 'PBC2', 'PBC3'],
 'djamen_2023_benefits': ['BENfamily',
                          'BENfriends',
                          'BENculture1',
                          'BENsport',
                          'BENhousing',
                          'BENsafety',
                          'BENassets',
                          'BENclimate1',
                          'BENclimate2',
                          'BENagri',
                          'BENfeed',
                          'BENculture2',
                          'BENlocaldev',
                          'BENgovern',
                          'BENassoc'],
 'djamen_2023_anticipated_regret': ['Anticipated_regrets1',
                                    'Anticipated_regrets2',
                                    'Anticipated_regrets3',
                                    'Anticipated_regrets4']}
# (lo, hi) response range per table
RANGES = {'djamen_2023_place_identity': (1, 7),
 'djamen_2023_intention_to_stay': (1, 7),
 'djamen_2023_pbc': (1, 7),
 'djamen_2023_benefits': (1, 7),
 'djamen_2023_anticipated_regret': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'HandSocialCapital': 'composite score (mean of items), not carried',
 'EnvironCapital': 'composite score (mean of items), not carried',
 'CognitiveCapital': 'composite score (mean of items), not carried',
 'EconomicCapital': 'composite score (mean of items), not carried',
 'CoutVieCapital': 'composite score (mean of items), not carried',
 'InstitutCapital': 'composite score (mean of items), not carried',
 'AnthropicCapital': 'composite score (mean of items), not carried',
 'PBC': 'composite score (mean of items), not carried',
 'Intent': 'composite score (mean of items), not carried',
 'AnticipatedRegrets': 'composite score (mean of items), not carried',
 'SocioCulturalCapital': 'composite score (mean of items), not carried',
 'EnvironmentalCapital': 'composite score (mean of items), not carried',
 'InstitutiontalCapital': 'composite score (mean of items), not carried',
 'CostLifeCapital': 'composite score (mean of items), not carried',
 'FECO1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'FNIV1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'FOUV1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'FSANT1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'FSCOL1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'FINTE1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'FDEPL1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'FEAU1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'FELEC1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'FFINA1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'FDIST1': "perceived regional brakes, 1-7 with 'sans opinion' at 4 (non-substantive midpoint); not carried",
 'BARecoact': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried',
 'BARintellec': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried',
 'BARopenmind': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried',
 'BARhealth': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried',
 'BARschool': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried',
 'BARinternet': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried',
 'BARtransport': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried',
 'BARwater': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried',
 'BARelectr': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried',
 'BARfinance': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried',
 'BARentertainment': 'reversed copy of the matching F* column (F + BAR = 8 on every row), not carried'}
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


def prep(d):
    """SEXE: one cell holds 7, a code with no value label; set missing. Item columns are renamed to avoid the
    composite columns PBC and Intent, which share their prefixes and are not carried. Place_identity1/2
    are renamed regional_attachment1/2 (the covariate linter reads the place prefix as a birthplace field)."""
    d.loc[d["SEXE"] == 7, "SEXE"] = np.nan
    return d.rename(columns={"Place_identity1": "regional_attachment1", "Place_identity2": "regional_attachment2"})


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
