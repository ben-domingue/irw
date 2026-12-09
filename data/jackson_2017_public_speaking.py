#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0169972
# DOI: 10.1371/journal.pone.0169972 (data); paper 10.1371/journal.pone.0169972
#   Jackson B, Compton J, Thornton AL, Dimmock JA (2017). Re-Thinking Anxiety: Using Inoculation Messages to Reduce and Reinterpret Public Speaking Fears [Data set]. figshare. https://doi.org/10.1371/journal.pone.0169972
# License: CC BY 4.0 (figshare record)
# Data: pone.0169972.s002.sav (PLOS ONE supporting file S2), 230 students; S1 is the inoculation message text. The
#   file carries no item wording; constructs are read from the variable names. Big Five items ship raw (the deposit's
#   *R columns are exact reversed copies). Soc_anx4 holds one 11 on a 1-5 item, set missing.
# Covariates: condition (control / inoculation), age, gender, GPA.
# Screens: whole-row duplicates over items + covariate sources pinned below; none.
# PII: none
# Item text: not shipped -- the deposit has no item wording; the paper names the instruments.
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
URL = 'https://ndownloader.figshare.com/files/7485670'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 230
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = None
COVS = {'Condition': 'cov_condition', 'Age': 'cov_age', 'Gender': 'cov_gender', 'GPA': 'cov_gpa'}
COV_MAPS = {'cov_condition': {1.0: 'control', 2.0: 'inoculation'}, 'cov_gender': {1.0: 'male', 2.0: 'female'}}
RENAME = {}
BLOCKS = {'jackson_2017_big_five': ['Agree1',
                           'Agree2',
                           'Consc1',
                           'Consc2',
                           'Extra1',
                           'Extra2',
                           'Neuro1',
                           'Neuro2',
                           'Open1',
                           'Open2'],
 'jackson_2017_social_anxiety': ['Soc_anx1', 'Soc_anx2', 'Soc_anx3', 'Soc_anx4'],
 'jackson_2017_self_efficacy': ['Self_eff_1', 'Self_eff_2', 'Self_eff_3', 'Self_eff_4'],
 'jackson_2017_somatic_anxiety': ['Somanx1', 'Somanx2', 'Somanx3', 'Somanx4', 'Somanx5'],
 'jackson_2017_worry': ['Worry1', 'Worry2', 'Worry3', 'Worry4', 'Worry5']}
# (lo, hi) response range per table
RANGES = {'jackson_2017_big_five': (1, 5),
 'jackson_2017_social_anxiety': (1, 5),
 'jackson_2017_self_efficacy': (1, 5),
 'jackson_2017_somatic_anxiety': (1, 4),
 'jackson_2017_worry': (1, 4)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {'jackson_2017_social_anxiety': [11]}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Agree1R': 'reverse-scored copy of the raw item (raw + copy = 6 on every row), not carried',
 'Consc2R': 'reverse-scored copy of the raw item (raw + copy = 6 on every row), not carried',
 'Extra1R': 'reverse-scored copy of the raw item (raw + copy = 6 on every row), not carried',
 'Neuro1R': 'reverse-scored copy of the raw item (raw + copy = 6 on every row), not carried',
 'Open2R': 'reverse-scored copy of the raw item (raw + copy = 6 on every row), not carried',
 'Consc_mean': 'composite score, not carried',
 'Neuro_mean': 'composite score, not carried',
 'Agree_mean': 'composite score, not carried',
 'Open_mean': 'composite score, not carried',
 'Extrav_mean': 'composite score, not carried',
 'Soc_anx': 'composite score, not carried',
 'Self_eff': 'composite score, not carried',
 'Somatic_anx': 'composite score, not carried',
 'Worry': 'composite score, not carried',
 'Pos_statements': 'composite score, not carried',
 'Neg_statements': 'composite score, not carried',
 'Self_state_1': 'self-statement ratings with fractional (imputed) cells, not carried',
 'Self_state_2': 'self-statement ratings with fractional (imputed) cells, not carried',
 'Self_state_3': 'self-statement ratings with fractional (imputed) cells, not carried',
 'Self_state_4': 'self-statement ratings with fractional (imputed) cells, not carried',
 'Self_state_5': 'self-statement ratings with fractional (imputed) cells, not carried',
 'Self_state_6': 'self-statement ratings with fractional (imputed) cells, not carried',
 'Self_state_7': 'self-statement ratings with fractional (imputed) cells, not carried',
 'Self_state_8': 'self-statement ratings with fractional (imputed) cells, not carried',
 'Self_state_9': 'self-statement ratings with fractional (imputed) cells, not carried',
 'Self_state_10': 'self-statement ratings with fractional (imputed) cells, not carried',
 'Threat': 'single item',
 'Importance': 'single item',
 'Task_anx': 'single item',
 'Anx_interpretation': 'single item',
 'Msg_impact': 'single item (manipulation check)'}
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
