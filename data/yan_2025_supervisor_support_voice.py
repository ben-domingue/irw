#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/30460136
# DOI: 10.6084/m9.figshare.30460136 (data)
#   Yan (2025). Perceived Supervisor Support and Voice Behavior: The Moderating Effect of Generation and Supervisor's
#   Affective Commitment [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: PSS-VOICE-SAC.sav: 345 employees in 29 organisations (OrgNo), each paired with a supervisor (S_* columns); four
#   five-item blocks, all 1-7. The .sav has no variable or value labels. The record gives the model as
#   "PSS-PMV/PHV-SAV" (perceived supervisor support; promotive and prohibitive voice; supervisor affective commitment).
# Tables, item = the deposit's code: _supervisor_support (PSS1-5) and _supervisor_commitment (SOC1-5, the supervisor's
#   affective commitment of the record's title). The two voice blocks are CVOC1-5 and YVOC1-5; their initials fit the
#   pinyin of promotive (cujin) and prohibitive (yizhi) voice, but nothing in the deposit says which is which, so the
#   tables keep the codes (_voice_cvoc, _voice_yvoc).
# Covariates: cov_org (OrgNo). Time, organisation ownership/size/industry and every employee and supervisor demographic
#   are unlabelled codes: not carried.
# Screens: no timestamp; no whole-row duplicates.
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
URL = 'https://ndownloader.figshare.com/files/59100413'
N_ROWS = 345
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'OrgNo': 'cov_org'}
COV_MAPS = {}
BLOCKS = {'yan_2025_supervisor_support': ['PSS1', 'PSS2', 'PSS3', 'PSS4', 'PSS5'],
 'yan_2025_supervisor_commitment': ['SOC1', 'SOC2', 'SOC3', 'SOC4', 'SOC5'],
 'yan_2025_voice_cvoc': ['CVOC1', 'CVOC2', 'CVOC3', 'CVOC4', 'CVOC5'],
 'yan_2025_voice_yvoc': ['YVOC1', 'YVOC2', 'YVOC3', 'YVOC4', 'YVOC5']}
# (lo, hi) response range per table
RANGES = {'yan_2025_supervisor_support': (1, 7),
 'yan_2025_supervisor_commitment': (1, 7),
 'yan_2025_voice_cvoc': (1, 7),
 'yan_2025_voice_yvoc': (1, 7)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'AGEG': 'unlabelled code (no value labels in the .sav)',
 'Age': 'unlabelled code (no value labels in the .sav)',
 'Gender': 'unlabelled code (no value labels in the .sav)',
 'Indus': 'unlabelled code (no value labels in the .sav)',
 'Level': 'unlabelled code (no value labels in the .sav)',
 'Owner': 'unlabelled code (no value labels in the .sav)',
 'S_AGE': 'unlabelled code (no value labels in the .sav)',
 'S_EDU': 'unlabelled code (no value labels in the .sav)',
 'S_GEN': 'unlabelled code (no value labels in the .sav)',
 'S_LEVEL': 'unlabelled code (no value labels in the .sav)',
 'S_TENU': 'unlabelled code (no value labels in the .sav)',
 'Size': 'unlabelled code (no value labels in the .sav)',
 'Stu': 'unlabelled code (no value labels in the .sav)',
 'Tenure': 'unlabelled code (no value labels in the .sav)',
 'Time': 'unlabelled code (no value labels in the .sav)'}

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
