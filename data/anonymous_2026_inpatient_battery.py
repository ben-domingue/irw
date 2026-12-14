#!/usr/bin/env python3
# Source: https://zenodo.org/records/24990847
# DOI: 10.5281/zenodo.24990847 (data)
#   Anonymous. (2026). Self-Compassion, Emotion Regulation, and Mental Health: Mediation and Validation of the
#   Sussex-Oxford Compassion Scale-Self in a Clinical Sample Dataset [Data set]. Zenodo.
#   https://doi.org/10.5281/zenodo.24990847
# License: CC BY 4.0 (stated on the record)
# Data: PLOS_SOCS-S_deidentified.sav, the de-identified release; COLUMNS.md logs every kept and removed column.
#   Emotion regulation skills (ERSQ, 27 items), difficulties in emotion regulation (DERS, 36 items, wave 1 =
#   admission, 2 = discharge), self-compassion (SOCS-S, 20 items), PHQ-9 (stored 1-4, not 0-3), well-being
#   (HEALTH-49 module B, 5 items, 0-4). The T1_/T2_ prefix is removed from item codes. DERS item 8 is missing at
#   admission.
# Scoring: raw responses; reversed copies (_R) and totals not carried. One 99 in T2_DERS_13 set to missing.
# Covariates: age, gender and the main diagnosis as a three-character ICD-10 category, as released
# Screens: alpha .80-.95; 2 patients gave one answer throughout
# PII: none; the depositors replaced patient ids with row numbers
# Item text: not shipped. The .sav labels hold English versions of every item and of the answers, but the patients
#   answered in German; ERSQ, DERS, SOCS-S and HEALTH-49 are published third-party instruments with no reuse terms
#   in the deposit.
import io
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pyreadstat
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)

URL = "https://zenodo.org/api/records/24990847/files/PLOS_SOCS-S_deidentified.sav/content"


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-batch/1.0 (research)"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def read_sav(url, ext=".sav"):
    with tempfile.NamedTemporaryFile(suffix=ext) as f:
        f.write(fetch(url).getvalue())
        f.flush()
        return pyreadstat.read_sav(f.name)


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
    d, _ = read_sav(URL)
    assert len(d) == 645 and d["ID"].is_unique
    d["id"] = d["ID"].astype(int)
    d["cov_age"] = d["Age_yrs"].astype("Int64")
    d["cov_gender"] = d["Gender"].map({0: "male", 1: "female", 2: "other"})
    d["cov_icd10"] = d["T1_ICD_P"].replace("", pd.NA)
    d["T2_DERS_13"] = d["T2_DERS_13"].where(d["T2_DERS_13"] != 99)
    ship("anonymous_2026_ersq", d, {f"T1_ERSQ_{i}": f"ERSQ_{i}" for i in range(1, 28)}, 1, 5)
    ship("anonymous_2026_socs_s", d, {f"T1_SOCS_S_{i}": f"SOCS_S_{i}" for i in range(1, 21)}, 1, 5)
    ship("anonymous_2026_phq9", d, {f"T1_PAT_3.2.2.{i}": f"PHQ9_{i}" for i in range(1, 10)}, 1, 4)
    ship("anonymous_2026_wellbeing", d, {f"T1_PAT_3.4.B.{i}": f"H49_B{i}" for i in range(1, 6)}, 0, 4)
    waves = []
    covs = ["id", "cov_age", "cov_gender", "cov_icd10"]
    for w in (1, 2):
        src = {f"T{w}_DERS_{i}": f"DERS_{i}" for i in range(1, 37) if f"T{w}_DERS_{i}" in d}
        assert len(src) == (35 if w == 1 else 36)
        waves.append(d[covs + list(src)].rename(columns=src).assign(wave=w))
    ship("anonymous_2026_ders", pd.concat(waves), [f"DERS_{i}" for i in range(1, 37)], 1, 5)


if __name__ == "__main__":
    main()
