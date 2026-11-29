#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/cnppndt2nw
# DOI: 10.17632/cnppndt2nw (data)
#   Kholid MN, Sudarsono H, Trisanti A, Maisaroh M (2022). The Intention of Muslim Customers to Adopt Mobile Banking
#   [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley Data record)
# Data: COGENT_ADOPTION M_BANKING_PLS.xlsx, Sheet1: 219 Indonesian Muslim bank customers, twelve blocks (RA, COM, COMX,
#   TR, OB, SAT, CUA, PR, RE, AT, INT, AU), all 1-5. Paper: Sudarsono H, Kholid MN, Trisanty A, Maisaroh M (2022),
#   Cogent Business & Management 9:2154102, doi:10.1080/23311975.2022.2154102. Its Table 2 prints each construct with
#   its item codes: Relative advantage (RA), Compatibility (COM), Complexity (COMX), Trialability (TR), Observability
#   (OB), Perceived risk (PR), Religiosity (RE), Intention (INT); its abstract names customer awareness, which the paper
#   codes AW and the deposit CUA. The paper reports RA1-4 where the deposit has RA1-6. SAT, AT and AU are not in the
#   paper's model and keep their codes (kholid_2022_mbank_sat, _at, _au).
# Covariates: none in the file.
# Screens: no timestamp; 9 rows repeat another's answers (straightliners and two near-all-5 rows); pinned below.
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
URL = 'https://data.mendeley.com/public-files/datasets/cnppndt2nw/files/418505dc-87ab-4ad4-b560-3f485291f009/file_downloaded'
N_ROWS = 219
EXPECTED_DUP_ROWS = 9
ID_COL = None
WAVE_COL = None
COVS = {}
COV_MAPS = {}
BLOCKS = {'kholid_2022_mbank_relative_advantage': ['RA1', 'RA2', 'RA3', 'RA4', 'RA5', 'RA6'],
 'kholid_2022_mbank_compatibility': ['COM1', 'COM2', 'COM3', 'COM4', 'COM5'],
 'kholid_2022_mbank_complexity': ['COMX1', 'COMX2', 'COMX3', 'COMX4', 'COMX5'],
 'kholid_2022_mbank_trialability': ['TR1', 'TR2', 'TR3', 'TR4', 'TR5'],
 'kholid_2022_mbank_observability': ['OB1', 'OB2', 'OB3', 'OB4', 'OB5'],
 'kholid_2022_mbank_sat': ['SAT1', 'SAT2', 'SAT3', 'SAT4', 'SAT5'],
 'kholid_2022_mbank_customer_awareness': ['CUA1', 'CUA2', 'CUA3', 'CUA4', 'CUA5'],
 'kholid_2022_mbank_perceived_risk': ['PR1', 'PR2', 'PR3', 'PR4', 'PR5'],
 'kholid_2022_mbank_religiosity': ['RE1', 'RE2', 'RE3', 'RE4', 'RE5'],
 'kholid_2022_mbank_at': ['AT1', 'AT2', 'AT3', 'AT4', 'AT5'],
 'kholid_2022_mbank_intention': ['INT1', 'INT2', 'INT3', 'INT4', 'INT5'],
 'kholid_2022_mbank_au': ['AU1', 'AU2', 'AU3', 'AU4', 'AU5']}
# (lo, hi) response range per table
RANGES = {'kholid_2022_mbank_relative_advantage': (1, 5),
 'kholid_2022_mbank_compatibility': (1, 5),
 'kholid_2022_mbank_complexity': (1, 5),
 'kholid_2022_mbank_trialability': (1, 5),
 'kholid_2022_mbank_observability': (1, 5),
 'kholid_2022_mbank_sat': (1, 5),
 'kholid_2022_mbank_customer_awareness': (1, 5),
 'kholid_2022_mbank_perceived_risk': (1, 5),
 'kholid_2022_mbank_religiosity': (1, 5),
 'kholid_2022_mbank_at': (1, 5),
 'kholid_2022_mbank_intention': (1, 5),
 'kholid_2022_mbank_au': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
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
