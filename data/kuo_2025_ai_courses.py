#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/hx6m853xks
# DOI: 10.17632/hx6m853xks (data)
#   Kuo F-H, Chen T-C (2025). Factors Influencing Chinese University Students' Learning Attitudes and Intentions for
#   Continuous Use of Artificial Intelligence Courses [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley record)
# Data: 0308AI.xlsx. Sheet1 holds 301 students with the questionnaire wording as column headers; sheet 001 holds the
#   same 20 item columns under codes 1-1 .. 5-4 (part-item). The script asserts the two sheets agree cell for cell
#   and ships the codes as `item` ("3-1-" in the source is read as "3-1"). Five parts of four items, 1-5.
# Tables: one per part, named from the Sheet1 part headers: Part 1 Cognitive Usefulness, Part 2 Cognitive Ease of
#   Use, Part 3 Learning Attitude, Part 4 Intent to Use, Part 5 Continued Use.
# Covariates: Q1-Q4, Q6, Q7 as deposited codes (no value labels in the deposit); "Time spent" (e.g. "141秒") as
#   cov_completion_time_s. Dropped: submission timestamp; Q5 (screening, constant).
# Screens: whole-row duplicates over items + covariates pinned below. Timestamps span 2025-01-27, 301 rows.
# PII: none.
# Item text: not shipped this batch -- stems are the Sheet1 headers (English, item 1-2 in Chinese); the first item of
#   each part is fused with the part's instructions in its header.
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
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://data.mendeley.com/public-files/datasets/hx6m853xks/files/85564e7f-e78c-42c7-8a18-dcb7dc78ccab/file_downloaded"
N_ROWS = 301
EXPECTED_DUP_ROWS = 0
ID_COL = "serial number"
PARTS = {"perceived_usefulness": 1, "ease_of_use": 2, "learning_attitude": 3, "intention_to_use": 4, "continued_use": 5}
BLOCKS = {f"kuo_2025_ai_{k}": [f"{p}-{i}" for i in range(1, 5)] for k, p in PARTS.items()}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {"1. What is your gender?": "cov_gender", "2. What is your age?": "cov_age_group",
        "3. What is your stage of study?": "cov_study_stage", "4. What is your department?": "cov_department",
        "6. What are the main reasons for using artificial intelligence?": "cov_ai_use_reason",
        "7. How often do you use AI?": "cov_ai_use_frequency", "Time spent": "cov_completion_time_s"}
COV_FUNCS = {"cov_completion_time_s": lambda v: int(str(v).replace("秒", "").strip())}
NOT_CARRIED = {"Time to submit the answer sheet": "submission timestamp",
               "5. Have you ever used AI-related tools or technologies (such as bean bag, Deepseek, etc.)?":
               "screening question, every respondent answered 1"}


def load(content):
    x = pd.read_excel(io.BytesIO(content), sheet_name=None)
    d, codes = x["Sheet1"], x["001"]
    d.columns = [str(c).strip() for c in d.columns]
    codes.columns = [str(c).strip().rstrip("-") for c in codes.columns]  # "3-1-" -> "3-1"
    stems = list(d.columns[10:30])
    assert len(stems) == 20 and list(codes.columns) == [f"{p}-{i}" for p in range(1, 6) for i in range(1, 5)]
    for s, c in zip(stems, codes.columns):  # the coded sheet is the stem sheet column for column
        assert (d[s].values == codes[c].values).all(), (s, c)
    d = d.rename(columns=dict(zip(stems, codes.columns)))
    q5 = [c for c in d.columns if c.startswith("5. Have you ever used AI")]
    assert len(q5) == 1 and d[q5[0]].nunique() == 1
    return d.rename(columns={q5[0]: "5. Have you ever used AI-related tools or technologies (such as bean bag, Deepseek, etc.)?"})



def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load(get(URL))
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicate submissions, over the substantive columns (items + covariate sources)
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = list(COVS.values())
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs)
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
