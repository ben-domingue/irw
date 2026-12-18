#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Untitled_Item/35303794
# DOI: 10.6084/m9.figshare.35303794 (data)
#   Liu, K. (2026). De-identified survey data supporting Human-Generative AI Interaction and Cognitive Resilience
#   [Data set]. figshare. (Manuscript under review at International Journal of Human-Computer Interaction; no
#   article located.)
# License: CC BY 4.0 (DataCite record for the figshare DOI; the figshare API returns no licence)
# Data: "P2_Deidentified_Survey_Data_801.xlsx", sheet Data, 801 first-cohort master's students at one Chinese
#   university; responses stored as Chinese anchor text, coded here from the Codebook sheet. Seven scales, one table
#   each: generative-AI use in study (B1-B8, never/rarely/occasionally/sometimes/often/always = 1-6), AI literacy
#   (C1-C12, completely disagree - completely agree = 1-5), digital literacy (D1.1-D3.5, three five-item parts, 1-5),
#   institutional AI support (E1-E4, 1-5), conversational-AI dependence (F1.1-F4.6, four parts, completely disagree -
#   completely agree = 1-6), algorithmic echo chamber (H1-H6, 1-5), independent judgment (I1-I6, 1-5). Items keep
#   their questionnaire codes; C2, C5 and C11 are negatively worded and are left as answered.
# Covariates: gender, grade, discipline, length of generative-AI use, days per week, hours per day, AI course taken.
# Screens: none found (no straightliners, no repeated answer rows).
# PII: none (the depositor removed platform fields and timestamps).
# Item text: not shipped -- held. The Chinese wording is in the Codebook sheet; C is the AI literacy scale of Wang,
#   Rau & Yuan (2022) and B follows a published generative-AI usage scale, both named third-party instruments
#   (register LIU-2026-GENAI-BATTERY).
import io
import json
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
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://ndownloader.figshare.com/files/72509095"
N_ROWS = 801
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "liu_2026_genai_"
BLOCKS = {P + "use": [f"B{i}" for i in range(1, 9)],
          P + "ai_literacy": [f"C{i}" for i in range(1, 13)],
          P + "digital_literacy": [f"D{a}_{b}" for a in (1, 2, 3) for b in range(1, 6)],
          P + "institutional_support": [f"E{i}" for i in range(1, 5)],
          P + "dependence": [f"F1_{b}" for b in range(1, 6)] + [f"F2_{b}" for b in range(1, 6)]
          + [f"F3_{b}" for b in range(1, 5)] + [f"F4_{b}" for b in range(1, 7)],
          P + "echo_chamber": [f"H{i}" for i in range(1, 7)],
          P + "independent_judgment": [f"I{i}" for i in range(1, 7)]}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
PERMITTED[P + "use"] = [1, 2, 3, 4, 5, 6]
PERMITTED[P + "dependence"] = [1, 2, 3, 4, 5, 6]
RECODE = {}
COVS = {"A1": ("cov_gender", {"男": "male", "女": "female"}),
        "A3": ("cov_grade", {"二年级": "second year", "三年级及以上": "third year or above"}),
        "A4": ("cov_discipline", {"工学（计算机/通信/材料等）": "engineering",
                                  "人文社科（文学/法学/教育学等）": "humanities and social sciences",
                                  "管理学（工商管理/公共管理等）": "management", "理学（数学/物理/统计等）": "science",
                                  "经济学（应用经济学/金融等）": "economics"}),
        "A6": ("cov_genai_use_length", {"3个月以内": "under 3 months", "3–6个月": "3-6 months",
                                        "6–12个月": "6-12 months", "1年以上": "over 1 year"}),
        "A7": ("cov_genai_days_per_week", {"每周1天及以下": "1 day or less", "每周2–3天": "2-3 days",
                                           "每周4–5天": "4-5 days", "几乎每天": "almost every day"}),
        "A8": ("cov_genai_hours_per_day", {"少于30分钟": "under 30 minutes", "30分钟–1小时": "30 minutes-1 hour",
                                           "1–2小时": "1-2 hours", "2–4小时": "2-4 hours", "4小时以上": "over 4 hours"}),
        "A9": ("cov_ai_course", {"是": "yes", "否": "no"})}
DERIVED = {}
NOT_CARRIED = {"respondent_id": "depositor's anonymous id (row number used)",
               "A2": "degree level (all master's students)", "A5": "multi-select list of AI tools used",
               **{f"G{i}": "true/false judgment of a news item (no answer key in the deposit)" for i in range(1, 9)}}


AGREE5 = {"完全不同意": 1, "比较不同意": 2, "不确定": 3, "比较同意": 4, "完全同意": 5}
AGREE6 = {"完全不同意": 1, "基本不同意": 2, "有点不同意": 3, "有点同意": 4, "基本同意": 5, "完全同意": 6}
FREQ6 = {"从不": 1, "很少": 2, "偶尔": 3, "有时": 4, "经常": 5, "总是": 6}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), sheet_name="Data")
    # headers read "<code> <question>", e.g. "D1.2 我能够..."; keep the code
    d.columns = [c if c == "respondent_id" else c.split(" ")[0].replace(".", "_") for c in d.columns]
    for c in d.columns:
        if c[0] in "BCDEFHI":
            m = FREQ6 if c[0] == "B" else AGREE6 if c[0] == "F" else AGREE5
            v = d[c].map(m)
            assert v.notna().all(), (c, sorted(d.loc[v.isna(), c].unique()))
            d[c] = v
    return d


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    # whole-row duplicates over the item columns; every one was examined (see header)
    dups = int(num.duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("repeated answer rows", dups)
    straight = int((num.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL].astype(int)
    else:
        d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        if mapping is None:
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(mapping)
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
        covs.append(cov)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs) | set(DERIVED)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert len(items) >= 3, (name, "fewer than three items")
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        if name in RECODE:
            t["resp"] = t["resp"].map(RECODE[name])
            assert t["resp"].notna().all(), (name, "unmapped response")
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
