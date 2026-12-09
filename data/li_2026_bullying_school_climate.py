#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.31938261.v2
# DOI: 10.6084/m9.figshare.31938261.v2 (data)
#   Li C (2026). bully and school climate [Data set]. figshare. https://doi.org/10.6084/m9.figshare.31938261.v2
# License: CC BY 4.0 (figshare record)
# Data: 欺凌校园氛围数据库R.sav, 2,753 students. Victimization D1-D8 and perpetration E1-E8 (1-4), bystander K1-K10
#   (0/1), Delaware School Climate Scale M items (1-4), per the Chinese headers and the record description; the
#   questionnaire is in the deposit (docx).
# Covariates: gender (0/1 as deposited; the .sav labels say 1/2), grade, only child, family type, family economy, parental education, school (codes).
# Screens: row 1163 repeats row 1162 (adjacent, same respondent number 271305, same answers): dropped. 8 further whole-row
#   duplicates over items + covariates remain, all three-valued floor patterns (never bullied / never bullying,
#   one climate value); kept, pinned.
# PII: household-registration (urban/rural) dropped.
# Item text: not shipped -- cheap later: the .sav headers carry the Chinese item wording.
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
URL = 'https://ndownloader.figshare.com/files/63442716'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 2752
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 8
ID_COL = None
COVS = {'性别': 'cov_gender',
 '年级': 'cov_grade',
 '独生子女': 'cov_only_child',
 'A6家庭类型': 'cov_family_type',
 '家庭经济': 'cov_family_economy',
 '母亲文化': 'cov_mother_education',
 '父亲文化': 'cov_father_education',
 '学校': 'cov_school'}
COV_MAPS = {}
RENAME = {}
BLOCKS = {'li_2026_bullying_victimization': ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8'],
 'li_2026_bullying_perpetration': ['E1', 'E2', 'E3', 'E4', 'E5', 'E6', 'E7', 'E8'],
 'li_2026_bullying_bystander': ['K1', 'K2', 'K3', 'K4', 'K5', 'K6', 'K7', 'K8', 'K9', 'K10'],
 'li_2026_bullying_school_climate': ['M1',
                                     'M2',
                                     'M3',
                                     'M4',
                                     'M5',
                                     'M6',
                                     'M7',
                                     'M8',
                                     'M9',
                                     'M10',
                                     'M11',
                                     'M12',
                                     'M13',
                                     'M14',
                                     'M15',
                                     'M16',
                                     'M17',
                                     'M18',
                                     'M19',
                                     'M20',
                                     'M21',
                                     'M22',
                                     'M23',
                                     'M24',
                                     'M25',
                                     'M26',
                                     'M27',
                                     'M28',
                                     'M29',
                                     'M30',
                                     'M31',
                                     'M32',
                                     'M33',
                                     'M34',
                                     'M35']}
# (lo, hi) response range per table
RANGES = {'li_2026_bullying_victimization': (1, 4),
 'li_2026_bullying_perpetration': (1, 4),
 'li_2026_bullying_bystander': (0, 1),
 'li_2026_bullying_school_climate': (1, 4)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'言语被欺凌得分': 'composite score',
 '躯体被欺凌得分': 'composite score',
 '关系被欺凌得分': 'composite score',
 '网络被欺凌得分': 'composite score',
 '被欺凌总得分': 'composite score',
 '言语欺凌他人得分': 'composite score',
 '躯体欺凌他人得分': 'composite score',
 '关系欺凌他人得分': 'composite score',
 '网络欺凌他人得分': 'composite score',
 '欺凌他人总得分': 'composite score',
 '防御型得分': 'composite score',
 '被动型得分': 'composite score',
 '支持欺凌型得分': 'composite score',
 '师生关系': 'composite score',
 '同学关系（校园氛围）': 'composite score',
 '对多样性的尊重': 'composite score',
 '学生全校范围的参与度': 'composite score',
 '期望的清晰度': 'composite score',
 '规则的公平度': 'composite score',
 '校园安全': 'composite score',
 '校园内欺负行为': 'composite score',
 '特拉华州校园氛围量表总分': 'composite score',
 '编号': 'respondent number (6 values repeat; row index used)',
 'honesty_item': 'response-honesty item',
 '户籍地': 'household registration urban/rural (geographic, dropped)',
 '母亲关系': 'single relationship rating',
 '父亲关系': 'single relationship rating',
 '老师关系': 'single relationship rating',
 '同学关系': 'single relationship rating',
 'L吸烟': 'single yes/no (smoking)',
 'L喝酒': 'single yes/no (drinking)'}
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
    """the item headers are 'D1<wording>' .. 'D8...', 'E1..', 'K1..', and 'M<wording>' (36 M columns, no number);
    renamed to D1-D8, E1-E8, K1-K10 and M1-M35 by position. The 36th M column ('M表达了我的真实想法', 'I expressed my
    true thoughts') is a response-honesty item and is not carried."""
    cols = list(d.columns)
    ren = {}
    for p in ["D", "E", "K"]:
        cs = [c for c in cols if re.match(p + r"\d", c)]
        ren.update({c: f"{p}{i}" for i, c in enumerate(cs, 1)})
    ms = [c for c in cols if c.startswith("M") and not c[1:2].isascii()]
    assert len(ms) == 36 and ms[-1] == "M表达了我的真实想法"
    ren.update({c: f"M{i}" for i, c in enumerate(ms[:35], 1)})
    ren[ms[-1]] = "honesty_item"
    d = d.rename(columns=ren)
    # rows 1161 and 1162 (0-based) are adjacent, share respondent number 271305 and every item and covariate answer:
    # one record entered twice; the second is dropped
    assert d.loc[1161, "编号"] == d.loc[1162, "编号"] == 271305
    return d.drop(index=1162).reset_index(drop=True)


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
