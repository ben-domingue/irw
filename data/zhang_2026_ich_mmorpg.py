#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/33365931
# DOI: 10.6084/m9.figshare.33365931 (data)
#   Zhang Y (2026). Questionnaire data [Data set]. figshare. (Intangible cultural heritage in the MMORPG Sword of
#   Justice: an experience-emotion-identity model.)
# License: CC BY 4.0 (figshare record)
# Data: 326.sav: 326 Sword of Justice Mobile players; seven blocks, all 1-7. The record's description expands every code:
#   cultural heritage value (CHV), knowledge acquisition (KA), design aesthetics (DA), perceived playfulness (PP),
#   emotional connection (EC), emotional attachment (EA), cultural identity (CI). The deposit also carries the
#   questionnaire and a variable-details PDF.
# Tables, item = the deposit's code, constructs as the record names them (zhang_2026_ich_<construct>).
# Covariates: none carried -- gender, age group, education and daily playtime are stored as codes whose labels are not
#   in the .sav (the variable labels give only the questions). The consent and screening questions are constant (1).
# Screens: no timestamp; no whole-row duplicates.
# PII: none.
# Item text: in the deposit's Questionnaire survey.pdf; not shipped this batch.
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
URL = 'https://ndownloader.figshare.com/files/67947006'
N_ROWS = 326
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'zhang_2026_ich_cultural_heritage_value': ['CHV1', 'CHV2', 'CHV3'],
 'zhang_2026_ich_design_aesthetics': ['DA1', 'DA2', 'DA3', 'DA4'],
 'zhang_2026_ich_perceived_playfulness': ['PP1', 'PP2', 'PP3'],
 'zhang_2026_ich_knowledge_acquisition': ['KA1', 'KA2', 'KA3'],
 'zhang_2026_ich_emotional_connection': ['EC1', 'EC2', 'EC3', 'EC4'],
 'zhang_2026_ich_emotional_attachment': ['EA1', 'EA2', 'EA3'],
 'zhang_2026_ich_cultural_identity': ['CI1', 'CI2', 'CI3']}
# (lo, hi) response range per table
RANGES = {'zhang_2026_ich_cultural_heritage_value': (1, 7),
 'zhang_2026_ich_design_aesthetics': (1, 7),
 'zhang_2026_ich_perceived_playfulness': (1, 7),
 'zhang_2026_ich_knowledge_acquisition': (1, 7),
 'zhang_2026_ich_emotional_connection': (1, 7),
 'zhang_2026_ich_emotional_attachment': (1, 7),
 'zhang_2026_ich_cultural_identity': (1, 7)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Doyouunderstandtheaboveinformationandvoluntarilyagreetoparticipa': 'consent/screen (constant) or '
                                                                     'unlabelled demographic code',
 'HaveyouplayedSwordofJusticeMobileandexperienceditsIntangibleCult': 'consent/screen (constant) or '
                                                                     'unlabelled demographic code',
 'Whatisyouragegroup': 'consent/screen (constant) or unlabelled demographic code',
 'WhatisyouraveragedailyplaytimeonSwordofJusticeMobile': 'consent/screen (constant) or unlabelled '
                                                         'demographic code',
 'Whatisyourgender': 'consent/screen (constant) or unlabelled demographic code',
 'Whatisyourhighestlevelofeducation': 'consent/screen (constant) or unlabelled demographic code'}

def load(content):
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(content)
        f.flush()
        d, _ = pyreadstat.read_sav(f.name)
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
