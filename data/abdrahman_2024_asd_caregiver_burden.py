#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/hjd4bdtpry
# DOI: 10.17632/hjd4bdtpry.1 (data)
#   RAHMAN FNA (2024). Problem behaviours and caregiver burden among children with Autism Spectrum Disorder in Kuching, Sarawak [Data set]. Mendeley Data. https://doi.org/10.17632/hjd4bdtpry.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: the deposit workbook, 230 caregivers (StudyIDnumber). Aberrant Behavior Checklist 58 items 0-3 (caregiver
#   rating of the child) and Zarit Burden Interview 22 items 0-4 (caregiver self-report), per the record description and
#   the item headers. Questionnaire administered in Malay or English.
# Covariates: questionnaire language, child gender and age, caregiver gender and age (recoded gender columns as deposited: codes).
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: clinical free text (medications, other conditions), collection dates, timestamps and study site not carried (prep keeps only the listed columns).
# Item text: not shipped -- ABC and ZBI are published instruments; headers abbreviate the wording.
import io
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

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://data.mendeley.com/public-api/zip/hjd4bdtpry/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Problem behaviours and caregiver burden among children with Autism Spectrum Disorder in Kuching, Sarawak/29.6 CSY Data.sav'
N_ROWS = 230
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = 'pid'
COVS = {'language': 'cov_language',
 'child_gender': 'cov_child_gender',
 'child_age': 'cov_child_age',
 'caregiver_gender': 'cov_caregiver_gender',
 'caregiver_age': 'cov_caregiver_age'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'abdrahman_2024_abc': ['abc_1',
                        'abc_2',
                        'abc_3',
                        'abc_4',
                        'abc_5',
                        'abc_6',
                        'abc_7',
                        'abc_8',
                        'abc_9',
                        'abc_10',
                        'abc_11',
                        'abc_12',
                        'abc_13',
                        'abc_14',
                        'abc_15',
                        'abc_16',
                        'abc_17',
                        'abc_18',
                        'abc_19',
                        'abc_20',
                        'abc_21',
                        'abc_22',
                        'abc_23',
                        'abc_24',
                        'abc_25',
                        'abc_26',
                        'abc_27',
                        'abc_28',
                        'abc_29',
                        'abc_30',
                        'abc_31',
                        'abc_32',
                        'abc_33',
                        'abc_34',
                        'abc_35',
                        'abc_36',
                        'abc_37',
                        'abc_38',
                        'abc_39',
                        'abc_40',
                        'abc_41',
                        'abc_42',
                        'abc_43',
                        'abc_44',
                        'abc_45',
                        'abc_46',
                        'abc_47',
                        'abc_48',
                        'abc_49',
                        'abc_50',
                        'abc_51',
                        'abc_52',
                        'abc_53',
                        'abc_54',
                        'abc_55',
                        'abc_56',
                        'abc_57',
                        'abc_58'],
 'abdrahman_2024_zbi': ['zbi_1',
                        'zbi_2',
                        'zbi_3',
                        'zbi_4',
                        'zbi_5',
                        'zbi_6',
                        'zbi_7',
                        'zbi_8',
                        'zbi_9',
                        'zbi_10',
                        'zbi_11',
                        'zbi_12',
                        'zbi_13',
                        'zbi_14',
                        'zbi_15',
                        'zbi_16',
                        'zbi_17',
                        'zbi_18',
                        'zbi_19',
                        'zbi_20',
                        'zbi_21',
                        'zbi_22']}
# (lo, hi) response range per table
RANGES = {'abdrahman_2024_abc': (0, 3), 'abdrahman_2024_zbi': (0, 4)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}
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


KEEP = {"StudyIDnumber": "pid", "QuestionnaireLanguage": "language", "ChildGender_recode": "child_gender",
        "@1.Childsageinyears": "child_age", "CaregiverGender_recode": "caregiver_gender", "@1.Ageforcaregiveryears": "caregiver_age"}


def prep(d):
    """ABC items are source columns 21-78 ('@1.Excessivelyactive...' .. '@58.Showsf...'), ZBI items columns 79-100
    ('@1.Doyoufeel...' .. '@22.Overall...'); renamed abc_1..abc_58, zbi_1..zbi_22 by position. Every other column
    (timestamps, collection dates, study site, clinical history, free-text medications and conditions, therapy history,
    caregiver socio-economics, recodes, subscale and total scores) is not carried."""
    cols = list(d.columns)
    abc, zbi = cols[21:79], cols[79:101]
    assert abc[0].startswith("@1.Excessivelyactive") and abc[-1].startswith("@58.") and len(abc) == 58
    assert zbi[0].startswith("@1.Doyoufeel") and zbi[-1].startswith("@22.Overall") and len(zbi) == 22
    out = d[list(KEEP)].rename(columns=KEEP)
    for i, c in enumerate(abc, 1):
        out[f"abc_{i}"] = d[c]
    for i, c in enumerate(zbi, 1):
        out[f"zbi_{i}"] = d[c]
    return out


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
