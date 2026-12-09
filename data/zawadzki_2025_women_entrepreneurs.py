#!/usr/bin/env python3
# Source: https://zenodo.org/records/15504940
# DOI: 10.5281/zenodo.15504940 (data)
#   Zawadzki P, Teston SdF, Cazella CF, Pelizza Vier Machado H (2025). Dataset on Entrepreneurial Self-Efficacy and Psychological Well-Being of Brazilian Women Entrepreneurs in Southern Brazil [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15504940
# License: CC BY 4.0 (Zenodo record)
# Data: Dados_BAR.xlsx, sheet Dados, 252 respondents (PAR). The Legenda sheet gives every statement, its code and
#   scale: entrepreneurial self-efficacy (six dimensions, 1-7) and psychological well-being (six dimensions, 1-6).
# Dropped: five of the six well-being blocks (positive relations, autonomy, environmental mastery, purpose in life,
#   self-acceptance). Their negatively worded statements are stored already reversed (item-rest r positive, e.g. BRP1,
#   BAU5, BPV2) except BDO5 (r -0.44), and the legend's '*' marks do not match which ones were reversed; the reversal
#   cannot be verified, so those tables are not shipped. Personal growth has no negatively worded statement and ships.
# Covariates: education (Portuguese labels mapped to English), age in whole years (floored from the deposit's fractional age; 29 missing).
# Screens: PAR 147/148: same 29 shipped answers, education and fractional age (they differ on the unshipped
#   well-being items); repeat submission, 148 dropped. No other whole-row duplicate.
# PII: none
# Item text: not shipped -- cheap later: the Legenda sheet gives every Portuguese statement beside its code (ESE De Noble et al.; Ryff PWB -- register check needed).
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
URL = 'https://zenodo.org/api/records/15504940/files/Dados_BAR.xlsx/content'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 251
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 0
ID_COL = 'PAR'
COVS = {'ESC': 'cov_education', 'age_years': 'cov_age'}
COV_MAPS = {'cov_education': {'Pós-graduação': 'postgraduate',
                   'Ensino Superior': 'higher_education',
                   'Ensino Médio': 'secondary',
                   'Ensino Fundamental': 'primary'}}
RENAME = {}
BLOCKS = {'zawadzki_2025_ese_opportunities': ['APO1', 'APO2', 'APO3', 'APO4', 'APO5'],
 'zawadzki_2025_ese_innovative_env': ['AAI1', 'AAI2', 'AAI3', 'AAI4'],
 'zawadzki_2025_ese_core_purpose': ['AON1', 'AON2', 'AON3', 'AON4'],
 'zawadzki_2025_ese_human_resources': ['AGR1', 'AGR2', 'AGR3'],
 'zawadzki_2025_ese_investor_relations': ['ACI1', 'ACI2', 'ACI3', 'ACI4'],
 'zawadzki_2025_ese_unexpected_change': ['AEM1', 'AEM2', 'AEM3'],
 'zawadzki_2025_pwb_personal_growth': ['BCP1', 'BCP2', 'BCP3', 'BCP4', 'BCP5', 'BCP6']}
# (lo, hi) response range per table
RANGES = {'zawadzki_2025_ese_opportunities': (1, 7),
 'zawadzki_2025_ese_innovative_env': (1, 7),
 'zawadzki_2025_ese_core_purpose': (1, 7),
 'zawadzki_2025_ese_human_resources': (1, 7),
 'zawadzki_2025_ese_investor_relations': (1, 7),
 'zawadzki_2025_ese_unexpected_change': (1, 7),
 'zawadzki_2025_pwb_personal_growth': (1, 6)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'BRP1': 'psychological well-being item in a block not shipped (see header)',
 'BRP2': 'psychological well-being item in a block not shipped (see header)',
 'BRP3': 'psychological well-being item in a block not shipped (see header)',
 'BRP4': 'psychological well-being item in a block not shipped (see header)',
 'BRP5': 'psychological well-being item in a block not shipped (see header)',
 'BRP6': 'psychological well-being item in a block not shipped (see header)',
 'BAU1': 'psychological well-being item in a block not shipped (see header)',
 'BAU2': 'psychological well-being item in a block not shipped (see header)',
 'BAU3': 'psychological well-being item in a block not shipped (see header)',
 'BAU4': 'psychological well-being item in a block not shipped (see header)',
 'BAU5': 'psychological well-being item in a block not shipped (see header)',
 'BAU6': 'psychological well-being item in a block not shipped (see header)',
 'BDO1': 'psychological well-being item in a block not shipped (see header)',
 'BDO2': 'psychological well-being item in a block not shipped (see header)',
 'BDO3': 'psychological well-being item in a block not shipped (see header)',
 'BDO4': 'psychological well-being item in a block not shipped (see header)',
 'BDO5': 'psychological well-being item in a block not shipped (see header)',
 'BDO6': 'psychological well-being item in a block not shipped (see header)',
 'BPV1': 'psychological well-being item in a block not shipped (see header)',
 'BPV2': 'psychological well-being item in a block not shipped (see header)',
 'BPV3': 'psychological well-being item in a block not shipped (see header)',
 'BPV4': 'psychological well-being item in a block not shipped (see header)',
 'BPV5': 'psychological well-being item in a block not shipped (see header)',
 'BPV6': 'psychological well-being item in a block not shipped (see header)',
 'BAA1': 'psychological well-being item in a block not shipped (see header)',
 'BAA2': 'psychological well-being item in a block not shipped (see header)',
 'BAA3': 'psychological well-being item in a block not shipped (see header)',
 'BAA4': 'psychological well-being item in a block not shipped (see header)',
 'BAA5': 'psychological well-being item in a block not shipped (see header)',
 'BAA6': 'psychological well-being item in a block not shipped (see header)',
 'apo': 'standardized latent score',
 'aai': 'standardized latent score',
 'aon': 'standardized latent score',
 'agr': 'standardized latent score',
 'aci': 'standardized latent score',
 'aem': 'standardized latent score',
 'brp': 'standardized latent score',
 'bau': 'standardized latent score',
 'bdo': 'standardized latent score',
 'bcp': 'standardized latent score',
 'bpv': 'standardized latent score',
 'baa': 'standardized latent score',
 'IDA': 'fractional age in years (shipped floored as cov_age)',
 'NAC': 'nationality, constant (Brasileira)'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name='Dados', header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    """age (IDA) is deposited in fractional years; shipped floored to whole years (coarser than the source).
    PAR 147 and 148 are adjacent and identical on all 29 shipped items, education and the fractional age
    (25.965777): a repeat submission; the second (148) is dropped."""
    assert (d.loc[d.PAR == 147, "IDA"].values == d.loc[d.PAR == 148, "IDA"].values).all()
    d = d[d.PAR != 148].copy()
    d["age_years"] = np.floor(pd.to_numeric(d["IDA"], errors="coerce"))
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
