#!/usr/bin/env python3
# Source: https://zenodo.org/records/24765761
# DOI: 10.5281/zenodo.24765761 (data)
#   Alexseev, N. (2026). Authenticity, Psychological Well-being and Self-esteem [Data set]. Zenodo.
#   https://doi.org/10.5281/zenodo.24765761
# License: CC BY 4.0 (stated on the record)
# Data: Authenticity Research Project_Data.csv, 226 respondents; the .docx is the Qualtrics questionnaire. treat 1 =
#   recalled behaving authentically, 0 = inauthentically.
# Items left out: SSES1_8 and SSES2_9 are attention checks ("please select ..."), constant in the file. SSES2_2 is
#   in the questionnaire but not in the data. The state self-esteem table has the other 20 items.
# Covariates: age and gender (codes as stored; the questionnaire order was not used to label them). Ethnicity is a
#   multi-answer field with free text, left out.
# Screens: alpha .92 (authenticity) and .89 (thriving); no straightlined respondent
# PII: none; respondent ids are row numbers
# Item text: not shipped. The questionnaire .docx prints everything, but the scales are published third-party
#   instruments (Brief Inventory of Thriving, State Self-Esteem Scale, a state authenticity scale) with no reuse
#   terms in the deposit.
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

URL = "https://zenodo.org/api/records/24765761/files/Authenticity%20Research%20Project_Data.csv/content"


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
    assert len(d) == 226 and (d["SSES1_8"] == 1).all() and (d["SSES2_9"] == 3).all()
    d["id"] = range(1, len(d) + 1)
    d["treat"] = d["ConditionAssigned"].map({"Authenticity": 1, "Inauthenticity": 0})
    assert d["treat"].notna().all()
    d["cov_age"] = d["Age"].astype("Int64")
    d["cov_gender"] = d["Gender"]
    ship("alexseev_2026_state_authenticity", d, [f"SAS_{i}" for i in range(1, 5)], 1, 7)
    ship("alexseev_2026_thriving", d, [f"BIT_{i}" for i in range(1, 11)], 1, 5)
    sses = [c for c in d if c.startswith("SSES") and c not in ("SSES1_8", "SSES2_9")]
    assert len(sses) == 20
    ship("alexseev_2026_state_self_esteem", d, sses, 1, 5)


if __name__ == "__main__":
    main()
