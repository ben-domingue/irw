#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/yrj99vnxbs
# DOI: 10.17632/yrj99vnxbs.1 (data)
#   Zuniga Huertas MK (2026). Influencer Marketing [Data set]. Mendeley Data. https://doi.org/10.17632/yrj99vnxbs.1
# License: CC BY 4.0 (Mendeley Data record)
# Data: 'Data-known influencer.sav' (Study 1), 180 respondents, 7-point items named by their SPSS variable labels.
#   Not carried: items VAR00003-VAR00020 (no or partial labels), the opinion item, education and income codes (no value
#   labels), composites and confidence bounds. Study 2 ('Data-unknown influencer.sav', N=81) is below the 100 floor.
# Covariates: gender, age band, whether the respondent knew the influencer.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- codes only in the deposit.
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
URL = 'https://data.mendeley.com/public-api/zip/yrj99vnxbs/download/1'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = 'Influencer Marketing/Data-known influencer.sav'
N_ROWS = 180
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'VAR00064': 'cov_gender', 'VAR00063': 'cov_age_band', 'VAR00001': 'cov_knows_influencer'}
COV_MAPS = {'cov_gender': {0.0: 'female', 1.0: 'male'},
 'cov_age_band': {'Até 19 anos': 'lt_20',
                  '20 a 30 anos': '20_30',
                  '31 a 40 anos': '31_40',
                  '41 a 50 anos': '41_50',
                  '51 a 60 anos': '51_60',
                  '61 a 70 anos': '61_70',
                  'Mais de 70 anos': 'gt_70'},
 'cov_knows_influencer': {0.0: 'yes', 1.0: 'no'}}
RENAME = {}
BLOCKS = {'zuniga_2026_filter_hedonic_attitude': ['Ah1',
                                         'Ah2',
                                         'Ah3',
                                         'Ah4',
                                         'Ah5',
                                         'Ah6',
                                         'Ah7',
                                         'Ah8',
                                         'Ah9',
                                         'Ah10',
                                         'Ah11',
                                         'Ah12',
                                         'Ah13',
                                         'Ah14'],
 'zuniga_2026_filter_filter_use': ['F1', 'F2', 'F3'],
 'zuniga_2026_filter_authenticity': ['Aut1', 'Aut2', 'Aut3', 'Aut4', 'Aut5', 'Aut6', 'Aut7', 'Aut8'],
 'zuniga_2026_filter_engagement': ['Eng1', 'Eng2', 'Eng3', 'Eng4', 'Eng5'],
 'zuniga_2026_filter_purchase_int': ['Ic1', 'Ic2', 'Ic3'],
 'zuniga_2026_filter_skepticism': ['Cet1', 'Cet2', 'Cet3', 'Cet4', 'Cet5', 'Cet6', 'Cet7']}
# (lo, hi) response range per table
RANGES = {'zuniga_2026_filter_hedonic_attitude': (1, 7),
 'zuniga_2026_filter_filter_use': (1, 7),
 'zuniga_2026_filter_authenticity': (1, 7),
 'zuniga_2026_filter_engagement': (1, 7),
 'zuniga_2026_filter_purchase_int': (1, 7),
 'zuniga_2026_filter_skepticism': (1, 7)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'VAR00003': 'item without a variable label (construct not identifiable) or single question',
 'VAR00004': 'item without a variable label (construct not identifiable) or single question',
 'VAR00005': 'item without a variable label (construct not identifiable) or single question',
 'VAR00006': 'item without a variable label (construct not identifiable) or single question',
 'VAR00007': 'item without a variable label (construct not identifiable) or single question',
 'VAR00008': 'item without a variable label (construct not identifiable) or single question',
 'VAR00009': 'item without a variable label (construct not identifiable) or single question',
 'VAR00010': 'item without a variable label (construct not identifiable) or single question',
 'VAR00011': 'item without a variable label (construct not identifiable) or single question',
 'VAR00012': 'item without a variable label (construct not identifiable) or single question',
 'VAR00013': 'item without a variable label (construct not identifiable) or single question',
 'VAR00014': 'item without a variable label (construct not identifiable) or single question',
 'VAR00015': 'item without a variable label (construct not identifiable) or single question',
 'VAR00016': 'item without a variable label (construct not identifiable) or single question',
 'VAR00017': 'item without a variable label (construct not identifiable) or single question',
 'VAR00018': 'item without a variable label (construct not identifiable) or single question',
 'VAR00019': 'item without a variable label (construct not identifiable) or single question',
 'VAR00020': 'item without a variable label (construct not identifiable) or single question',
 'VAR00035': 'item without a variable label (construct not identifiable) or single question',
 'VAR00065': 'item without a variable label (construct not identifiable) or single question',
 'VAR00066': 'item without a variable label (construct not identifiable) or single question',
 'FInf': 'composite score / confidence bound',
 'PFil': 'composite score / confidence bound',
 'Int': 'composite score / confidence bound',
 'HAtV': 'composite score / confidence bound',
 'Eng': 'composite score / confidence bound',
 'IC': 'composite score / confidence bound',
 'PA': 'composite score / confidence bound',
 'NA': 'composite score / confidence bound',
 'AV': 'composite score / confidence bound',
 'Cet': 'composite score / confidence bound',
 'LMCI_1': 'composite score / confidence bound',
 'UMCI_1': 'composite score / confidence bound',
 'LMCI_2': 'composite score / confidence bound',
 'UMCI_2': 'composite score / confidence bound',
 'LMCI_3': 'composite score / confidence bound',
 'UMCI_3': 'composite score / confidence bound',
 'LMCI_4': 'composite score / confidence bound',
 'UMCI_4': 'composite score / confidence bound',
 'LMCI_5': 'composite score / confidence bound',
 'UMCI_5': 'composite score / confidence bound',
 'LMCI_6': 'composite score / confidence bound',
 'UMCI_6': 'composite score / confidence bound',
 'LMCI_7': 'composite score / confidence bound',
 'UMCI_7': 'composite score / confidence bound',
 'LMCI_8': 'composite score / confidence bound',
 'UMCI_8': 'composite score / confidence bound',
 'LMCI_9': 'composite score / confidence bound',
 'UMCI_9': 'composite score / confidence bound',
 'LMCI_10': 'composite score / confidence bound',
 'UMCI_10': 'composite score / confidence bound',
 'LMCI_11': 'composite score / confidence bound',
 'UMCI_11': 'composite score / confidence bound',
 'LMCI_12': 'composite score / confidence bound',
 'UMCI_12': 'composite score / confidence bound',
 'LMCI_13': 'composite score / confidence bound',
 'UMCI_13': 'composite score / confidence bound',
 'LMCI_14': 'composite score / confidence bound',
 'UMCI_14': 'composite score / confidence bound',
 'LMCI_15': 'composite score / confidence bound',
 'UMCI_15': 'composite score / confidence bound',
 'LMCI_16': 'composite score / confidence bound',
 'UMCI_16': 'composite score / confidence bound',
 'LMCI_17': 'composite score / confidence bound',
 'UMCI_17': 'composite score / confidence bound',
 'LMCI_18': 'composite score / confidence bound',
 'UMCI_18': 'composite score / confidence bound',
 'LMCI_19': 'composite score / confidence bound',
 'UMCI_19': 'composite score / confidence bound',
 'LMCI_20': 'composite score / confidence bound',
 'UMCI_20': 'composite score / confidence bound',
 'LMCI_21': 'composite score / confidence bound',
 'UMCI_21': 'composite score / confidence bound',
 'LMCI_22': 'composite score / confidence bound',
 'UMCI_22': 'composite score / confidence bound',
 'LMCI_23': 'composite score / confidence bound',
 'UMCI_23': 'composite score / confidence bound',
 'LMCI_24': 'composite score / confidence bound',
 'UMCI_24': 'composite score / confidence bound',
 'LMCI_25': 'composite score / confidence bound',
 'UMCI_25': 'composite score / confidence bound',
 'LMCI_26': 'composite score / confidence bound',
 'UMCI_26': 'composite score / confidence bound',
 'LMCI_27': 'composite score / confidence bound',
 'UMCI_27': 'composite score / confidence bound',
 'LMCI_28': 'composite score / confidence bound',
 'UMCI_28': 'composite score / confidence bound'}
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


REN = {'VAR00021': 'Ah1', 'VAR00022': 'Ah2', 'VAR00023': 'Ah3', 'VAR00024': 'Ah4', 'VAR00025': 'Ah5', 'VAR00026': 'Ah6', 'VAR00027': 'Ah7', 'VAR00028': 'Ah8', 'VAR00029': 'Ah9', 'VAR00030': 'Ah10', 'VAR00031': 'Ah11', 'VAR00032': 'Ah12', 'VAR00033': 'Ah13', 'VAR00034': 'Ah14', 'VAR00040': 'Aut1', 'VAR00041': 'Aut2', 'VAR00042': 'Aut3', 'VAR00043': 'Aut4', 'VAR00044': 'Aut5', 'VAR00045': 'Aut6', 'VAR00046': 'Aut7', 'VAR00047': 'Aut8', 'VAR00048': 'Eng1', 'VAR00049': 'Eng2', 'VAR00050': 'Eng3', 'VAR00051': 'Eng4', 'VAR00052': 'Eng5', 'VAR00053': 'Ic1', 'VAR00054': 'Ic2', 'VAR00055': 'Ic3', 'VAR00056': 'Cet1', 'VAR00057': 'Cet2', 'VAR00058': 'Cet3', 'VAR00059': 'Cet4', 'VAR00060': 'Cet5', 'VAR00061': 'Cet6', 'VAR00062': 'Cet7'}


def prep(d):
    """Items are SPSS VAR000nn columns whose variable labels name them (Ah1-14, Aut1-8, Eng1-5, Ic1-3, Cet1-7); renamed
    to those labels. Cet4-Cet6 (labelled 'Cet4-' etc.) are stored reverse-scored: raw restored as 8 - x."""
    d = d.rename(columns=REN)
    for c in ["Cet4", "Cet5", "Cet6"]:
        d[c] = 8 - d[c]
    return d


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
