#!/usr/bin/env python3
# Source: https://zenodo.org/records/3490549
# DOI: 10.5281/zenodo.3490549 (data)
#   Zhu Y (2019). Narrowing the Gap Between Urban and Rural Fields: Trust in E-government Services as A Tool to Develop
#   Sustainable Government-citizen Relationship - The Case in Chongqing, China [Data set]. Zenodo.
#   Same sample as Lin X, Zeng R (2025). Trust in E-government as a Tool to Shape Political Trust Between Urban and
#   Rural Residents. SAGE Open 15(3). doi:10.1177/21582440251382154 (539 urban + 409 rural Chongqing residents = the
#   deposit's 948; Q4 splits 539 / 409).
# License: CC BY 4.0 (Zenodo record metadata)
# Data: data.xls, 948 Chongqing residents: background questions Q1-Q6, Likert blocks Q7-Q14 (1-5), and the depositor's
#   pinyin-coded composite sums. No codebook. Each composite equals the sum of exactly one block (checked for every row):
#   zfxr = Q7 (12 items; itself the sum of nl = Q7 R3-R6, rq = R7-R9, cs = R10-R14), jgxqd = Q8 (6), qwsxd = Q9 (6),
#   jhx = Q10 (4), swpj = Q11 (4), gxxsd = Q12 (4), gxppd = Q13 (4), zfgzmyd = Q14 (2).
# Tables, one per block, named by the depositor's composite code (the constructs are not expanded in the deposit and
#   the article's full text was not reachable): _zfxr (Q7), _jgxqd (Q8), _qwsxd (Q9), _jhx (Q10), _swpj (Q11),
#   _gxxsd (Q12), _gxppd (Q13), _zfgzmyd (Q14). item = the deposit's column name.
# id: the deposit's seq.
# Covariates: cov_residence (Q4: 1 = urban, 2 = rural, matching the article's 539 / 409).
# Not carried: Q1-Q3, Q5, Q6 (unlabelled codes) and the composites (nl, rq, cs, zfxr, jgxqd, qwsxd, jhx, swpj, gxxsd,
#   gxppd, jz, zfgzmyd).
# Screens: 8 rows repeat another row exactly (13 rows in those groups, all straightliners; 85 straightline in all),
#   scattered; kept.
#   Pinned below.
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
URL = 'https://zenodo.org/api/records/3490549/files/data.xls/content'
N_ROWS = 948
EXPECTED_DUP_ROWS = 8
ID_COL = 'seq'
WAVE_COL = None
COVS = {'Q4': 'cov_residence'}
COV_MAPS = {'cov_residence': {1: 'urban', 2: 'rural'}}
BLOCKS = {'zhu_2019_zfxr': ['Q7_R3_A1',
                   'Q7_R4_A1',
                   'Q7_R5_A1',
                   'Q7_R6_A1',
                   'Q7_R7_A1',
                   'Q7_R8_A1',
                   'Q7_R9_A1',
                   'Q7_R10_A1',
                   'Q7_R11_A1',
                   'Q7_R12_A1',
                   'Q7_R13_A1',
                   'Q7_R14_A1'],
 'zhu_2019_jgxqd': ['Q8_R41_A1', 'Q8_R42_A1', 'Q8_R43_A1', 'Q8_R44_A1', 'Q8_R45_A1', 'Q8_R46_A1'],
 'zhu_2019_qwsxd': ['Q9_R47_A1', 'Q9_R48_A1', 'Q9_R49_A1', 'Q9_R50_A1', 'Q9_R51_A1', 'Q9_R52_A1'],
 'zhu_2019_jhx': ['Q10_R53_A1', 'Q10_R54_A1', 'Q10_R55_A1', 'Q10_R56_A1'],
 'zhu_2019_swpj': ['Q11_R57_A1', 'Q11_R58_A1', 'Q11_R59_A1', 'Q11_R60_A1'],
 'zhu_2019_gxxsd': ['Q12_R61_A1', 'Q12_R62_A1', 'Q12_R63_A1', 'Q12_R64_A1'],
 'zhu_2019_gxppd': ['Q13_R65_A1', 'Q13_R66_A1', 'Q13_R67_A1', 'Q13_R68_A1'],
 'zhu_2019_zfgzmyd': ['Q14_R69_A1', 'Q14_R70_A1']}
# (lo, hi) response range per table
RANGES = {'zhu_2019_zfxr': (1, 5),
 'zhu_2019_jgxqd': (1, 5),
 'zhu_2019_qwsxd': (1, 5),
 'zhu_2019_jhx': (1, 5),
 'zhu_2019_swpj': (1, 5),
 'zhu_2019_gxxsd': (1, 5),
 'zhu_2019_gxppd': (1, 5),
 'zhu_2019_zfgzmyd': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Q1_A1_open': 'unlabelled background code',
 'Q2': 'unlabelled background code',
 'Q3': 'unlabelled background code',
 'Q5': 'unlabelled background code',
 'Q6': 'unlabelled background code',
 'cs': 'depositor composite',
 'gxppd': 'depositor composite',
 'gxxsd': 'depositor composite',
 'jgxqd': 'depositor composite',
 'jhx': 'depositor composite',
 'jz': 'depositor composite',
 'nl': 'depositor composite',
 'qwsxd': 'depositor composite',
 'rq': 'depositor composite',
 'swpj': 'depositor composite',
 'zfgzmyd': 'depositor composite',
 'zfxr': 'depositor composite'}

def load(content):
    return pd.read_excel(io.BytesIO(content))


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
