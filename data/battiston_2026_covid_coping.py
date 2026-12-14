#!/usr/bin/env python3
# Source: https://doi.org/10.25916/sut.35139238
# DOI: 10.25916/sut.35139238 (data)
#   Battiston, S., & Alexander, D. (2026). Coping with COVID-19: Social networks and resilience in Australia's
#   Italian-background community (Dataset). Swinburne University of Technology.
#   https://doi.org/10.25916/sut.35139238
# License: CC BY 4.0 (stated on the record)
# Data: 2026-battison-coping_with_covid.csv, 483 records, 72 of them unfinished; the .xlsx holds the field labels.
#   Blanks are missing. Impact of COVID-19 (10 items, 1 = not at all, 5 = a great deal), trust and reciprocity (13
#   statements, 1 = strongly agree, 5 = strongly disagree), satisfaction with state policy (8) and federal policy
#   (3), 1 = extremely satisfied, 5 = extremely dissatisfied.
# Not carried: the who-helped tick-boxes of section 4 and all free-text boxes
# Covariates: age, gender, country of birth, state, survey mode and language form
# Screens: alpha .78-.92
# PII: none shipped; response ids and timestamps dropped
# Item text: not shipped. The label file describes the blocks and answer options, not the individual statements.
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

URL = "https://ndownloader.figshare.com/files/72027391"
LABELS = {
    "Q7.2": ("cov_gender", {1: "male", 2: "female", 3: "non-binary"}),
    "Q7.3": ("cov_birth_country", {1: "Italy", 2: "Australia", 3: "other"}),
    "Q7.9": ("cov_state", {1: "ACT", 2: "NSW", 3: "NT", 4: "QLD", 5: "SA", 6: "Tas", 7: "Vic", 8: "WA"}),
    "Survey_platform_type": ("cov_survey_mode", {1: "online", 2: "paper"}),
}
SCALES = {"covid_impact": ("Q3.1_", 10), "trust_reciprocity": ("Q5.1_", 13), "state_covid_policy": ("Q6.1_", 8),
          "federal_covid_policy": ("Q6.2_", 3)}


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
    d = pd.read_csv(fetch(URL), encoding="utf-8-sig", na_values=[" ", ""])
    assert len(d) == 483 and d["ResponseId"].is_unique
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = pd.to_numeric(d["Q7.1"], errors="coerce").astype("Int64")
    for c, (new, lab) in LABELS.items():
        d[new] = pd.to_numeric(d[c], errors="coerce").map(lab)
    for name, (p, n) in SCALES.items():
        ship(f"battiston_2026_{name}", d, [f"{p}{i}" for i in range(1, n + 1)], 1, 5)


if __name__ == "__main__":
    main()
