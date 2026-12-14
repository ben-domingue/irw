#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35214520
# DOI: 10.6084/m9.figshare.35214520 (data)
#   Li, Y. (2026). Anonymized-Do Effort and Interest Relate Differently to Self-Perceived English Proficiency: A
#   Study of L2 Grit and Classroom Anxiety [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35214520
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: one workbook: sheet1 (sample A, N=379), sheet2 (sample B, N=349), sheet3 (bilingual codebook with codes and
#   wording). The two samples answered the same items and are merged with cov_study; ids run on from sample A to B.
# Scoring: the file holds raw (_raw) and reversed copies of CI1-CI4, FLCA4 and FLCA5. The raw copies ship, under the
#   plain code.
# Tables: L2 grit (PE1-5 perseverance, CI1-4 consistency of interest), classroom anxiety (FLCA1-8), teacher support
#   (TS01-25), self-rated proficiency in four skills
# Screens: alpha .85-.97 outside CI; teacher support has 60 of 728 respondents with one answer throughout, kept
# PII: none; respondent ids are row numbers
# Item text: not shipped. sheet3 prints the Chinese stems with English. Classroom anxiety is the FLCAS short form
#   (register: hold); the L2 grit and teacher support stems come from published scales whose reuse terms the deposit
#   does not give.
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

URL = "https://ndownloader.figshare.com/files/72207712"
SEX = {1: "male", 2: "female"}
MAJOR = {0: "non-English major", 1: "English major"}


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
    d = pd.concat([book["sheet1"].assign(cov_study="A"), book["sheet2"].assign(cov_study="B")], ignore_index=True)
    assert len(d) == 728 and d["participant_id"].is_unique
    d["id"] = range(1, len(d) + 1)
    d["cov_year"] = d["year"]
    d["cov_gender"] = d["sex"].map(SEX)
    d["cov_major"] = d["english_major"].map(MAJOR)
    for c in ("CI1", "CI2", "CI3", "CI4", "FLCA4", "FLCA5"):
        assert (d[c] + d[c + "_raw"] == 6).all()
    grit = {f"PE{i}": f"PE{i}" for i in range(1, 6)} | {f"CI{i}_raw": f"CI{i}" for i in range(1, 5)}
    flca = {f"FLCA{i}_raw" if i in (4, 5) else f"FLCA{i}": f"FLCA{i}" for i in range(1, 9)}
    ship("li_2026_l2_grit", d, grit, 1, 5)
    ship("li_2026_l2_classroom_anxiety", d, flca, 1, 5)
    ship("li_2026_l2_teacher_support", d, {f"TS{i:02d}_raw": f"TS{i:02d}" for i in range(1, 26)}, 1, 5)
    ship("li_2026_l2_self_rating", d, ["Reading", "Writing", "Speaking", "Listening"], 1, 5)


if __name__ == "__main__":
    main()
