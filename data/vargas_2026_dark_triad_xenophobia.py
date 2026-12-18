#!/usr/bin/env python3
# Source: https://zenodo.org/records/24961544
# DOI: 10.5281/zenodo.24961544 (data)
#   Vargas-Rodríguez, D., Quiroz-Quispe, A., & Okumura-Clark, A. (2026). Datos y sintaxis en R del artículo "Rasgos
#   de la tríada oscura de la personalidad, validación e invalidación emocional percibidas en la infancia y
#   actitudes xenófobas hacia personas venezolanas en adultos residentes en Lima" [Data set]. Zenodo.
#   https://doi.org/10.5281/zenodo.24961544
# License: CC BY 4.0 (stated on the record)
# Data: Data_original.xlsx, 235 adults, no missing values; README.txt is the variable dictionary. Dark Triad Dirty
#   Dozen (p01-p12), Invalidating Childhood Environment Scale about the mother (m01-m14) and the father (pa01-pa14,
#   the same 14 items), and attitudes to Venezuelans in two scales: social preference (pref01-10, high = less
#   rejection) and stereotyped thinking (est01-08, high = more prejudice).
# Covariates: as stored, in Spanish
# Screens: alpha .86-.96 outside the ICES, whose items run in two directions and ship as answered; no respondent
#   gave one answer throughout
# PII: none; the file number is replaced by a row number
# Item text: not shipped. README.txt gives codes and scale names, not wording.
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

URL = "https://zenodo.org/api/records/24961544/files/Data_original.xlsx/content"
COVS = {"genero": "cov_gender", "edad": "cov_age", "instrucción": "cov_education", "estado_civil": "cov_relationship_status"}
SCALES = {"dirty_dozen": ("p", 12), "ices_mother": ("m", 14), "ices_father": ("pa", 14),
          "xenophobia_preference": ("pref", 10), "xenophobia_stereotype": ("est", 8)}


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
    d = pd.read_excel(fetch(URL), sheet_name="Hoja1")
    assert len(d) == 235 and d["numero"].is_unique
    d["id"] = range(1, len(d) + 1)
    d = d.rename(columns=COVS)
    for name, (p, n) in SCALES.items():
        ship(f"vargas_2026_{name}", d, [f"{p}{i:02d}" for i in range(1, n + 1)], 1, 5)


if __name__ == "__main__":
    main()
