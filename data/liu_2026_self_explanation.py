#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35126272
# DOI: 10.6084/m9.figshare.35126272 (data)
#   Liu, C., Xin, T., & Cai, Z. (2026). Additional file 1 of GenAI-supported self-explanation and its effects on
#   metacognitive monitoring and critical reading comprehension: evidence from two experimental studies [Data set].
#   figshare. https://doi.org/10.6084/m9.figshare.35126272
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: 41239_2026_645_MOESM1_ESM.xlsx, sheets "Study 1" and "Study 2"; blank footer rows dropped. The studies share
#   their instruments, so they are merged with cov_study; student numbers do not overlap.
# Tables: critical thinking disposition (CT1-17, 1-7; the file also holds reversed copies of items 1, 2, 7, 16 and
#   17, not used), prior knowledge test (pk1-12, 0/1), cognitive load (ICL 4, ECL 4, GCL 5 items, 0-10), and the
#   critical reading test of Study 2 (CP1-7, 0-2). Study 1 has only the reading total.
# Conditions: Condition is 1-3 and the file does not say which is which; shipped as cov_condition. It means
#   something different in each study.
# Screens: alpha .82-.89 for cognitive load, about .6 for critical thinking (mixed directions), .33 for the 12
#   knowledge questions
# PII: none; student numbers replaced by row numbers
# Item text: not shipped. The file gives codes only.
import io
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)

URL = "https://ndownloader.figshare.com/files/71902474"
COVS = {"Condition": "cov_condition", "Task duration": "cov_task_duration_min", "Gender": "cov_gender", "Age": "cov_age",
        "Grade": "cov_grade", "Major": "cov_major", "AI usage frequency": "cov_ai_use", "AI Usage frequency": "cov_ai_use"}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-batch/1.0 (research)"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def ship(name, d, items, lo, hi):
    """d: one row per respondent (and wave), with id and cov_*; items: source columns, or {source column: item}"""
    items = items if isinstance(items, dict) else {c: c for c in items}
    keep = [c for c in ("id", "wave", "treat", "cluster_id") if c in d] + [c for c in d if str(c).startswith("cov_")]
    t = d[keep + list(items)].rename(columns=items).melt(id_vars=keep, var_name="item", value_name="resp")
    t["resp"] = pd.to_numeric(t["resp"])
    t = t.dropna(subset=["resp"])
    assert (t["resp"] % 1 == 0).all() and t["resp"].between(lo, hi).all(), (name, sorted(t["resp"].unique()))
    t["resp"] = t["resp"].astype(int)
    key = [c for c in ("id", "wave", "item") if c in t]
    assert not t.duplicated(key).any() and t["id"].nunique() >= 100, name
    front = ["id", "item", "resp"] + [c for c in ("wave", "treat", "cluster_id") if c in t]
    t = t[front + [c for c in t if c.startswith("cov_")]].sort_values(key)
    fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
    assert not fails, (name, fails)
    t.to_csv(OUT / f"{name}.csv", index=False)
    print(name, len(t), t["id"].nunique(), t["item"].nunique())


def main():
    book = pd.read_excel(fetch(URL), sheet_name=None)
    parts = []
    for s, n in (("Study 1", 119), ("Study 2", 113)):
        d = book[s].dropna(subset=["Number"]).rename(columns=COVS).assign(cov_study=s)
        d = d[pd.to_numeric(d["cov_condition"], errors="coerce").notna()]
        assert len(d) == n and d["Number"].is_unique, (s, len(d))
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    d["id"] = range(1, len(d) + 1)
    d["cov_grade"] = d["cov_grade"].str.replace("\u2018", "'")
    for c in ("cov_condition", "cov_age", "cov_task_duration_min"):
        d[c] = d[c].astype(int)
    ship("liu_2026_critical_thinking", d, [f"CT{i}" for i in range(1, 18)], 1, 7)
    ship("liu_2026_reading_prior_knowledge", d, [f"pk{i}" for i in range(1, 13)], 0, 1)
    for name, p, n in (("intrinsic", "ICL", 4), ("extraneous", "ECL", 4), ("germane", "GCL", 5)):
        ship(f"liu_2026_{name}_load", d, [f"{p}{i}" for i in range(1, n + 1)], 0, 10)
    ship("liu_2026_critical_reading", d[d["cov_study"] == "Study 2"], [f"CP{i}" for i in range(1, 8)], 0, 2)


if __name__ == "__main__":
    main()
