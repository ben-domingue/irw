#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35243911
# DOI: 10.6084/m9.figshare.35243911 (data)
#   Koç, Y., & Kuş, Y. (2026). Beyond Threat: Psychological Capital and the Relationship Between AI Acceptance and
#   Work Motivation [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35243911
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: BeyondThreat_raw_data_N503.csv, all 503 responses before any recoding; the .xlsx holds the codebook. AI
#   acceptance (AIA1-10, 1-5), work motivation (MWMS1-19, 1-6), psychological capital (PCQ1-24, 1-6). The five
#   study-specific single questions are not carried.
# Covariates: gender, age, work unit, degree, tenure and AI use frequency, the first five labelled from the
#   codebook; cov_longstring_flag is the authors' mark for long runs of one answer (42 respondents)
# Screens: alpha .90-.96; 5 of 503 gave one answer throughout each scale, kept
# PII: none; respondent ids are row numbers
# Item text: not shipped. The codebook prints English wording for the AI scale (Öztırak 2025, no reuse terms given).
#   MWMS is a register hold and PCQ-24 a register block.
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

URL = "https://ndownloader.figshare.com/files/72331060"
LABELS = {
    "gender": ("cov_gender", {1: "female", 2: "male"}),
    "education": ("cov_education", {1: "bachelor", 2: "master", 3: "doctorate"}),
    "tenure": ("cov_tenure_years", {1: "0-3", 2: "3-5", 3: "5-10", 4: "10-15", 5: "over 15"}),
}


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
    d = pd.read_csv(fetch(URL), encoding="utf-8-sig")
    assert len(d) == 503 and d["id"].is_unique
    d["id"] = range(1, len(d) + 1)
    for c, (new, lab) in LABELS.items():
        d[new] = d[c].map(lab)
        assert (d[new].isna() == d[c].isna()).all(), c
    d = d.rename(columns={"age": "cov_age", "department": "cov_work_unit", "ai_use_freq": "cov_ai_use_frequency",
                          "longstring_flag": "cov_longstring_flag"})
    ship("koc_2026_ai_acceptance", d, [f"AIA{i}" for i in range(1, 11)], 1, 5)
    ship("koc_2026_work_motivation", d, [f"MWMS{i}" for i in range(1, 20)], 1, 6)
    ship("koc_2026_psycap", d, [f"PCQ{i}" for i in range(1, 25)], 1, 6)


if __name__ == "__main__":
    main()
