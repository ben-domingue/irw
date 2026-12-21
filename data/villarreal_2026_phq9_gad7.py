#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35214541
# DOI: 10.6084/m9.figshare.35214541 (data)
#   Villarreal-Zegarra, D. (2026). Predictive Performance and Incremental Value of Multimodal Text, Voice, and
#   Facial Features Beyond Psychometric Scales for Depression and Anxiety [Data set]. figshare.
#   https://doi.org/10.6084/m9.figshare.35214541
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: BASE DE DATOS OFICIAL.xlsx, 1,182 adults, PHQ-9 and GAD-7 items 0-3. The stored sum scores agree with the
#   items on every row; not carried.
# Covariates: sex, age, marital status, education, site and the two MINI interview outcomes, as stored. The other
#   clinical and life-event columns (diagnoses, medication, pregnancy, drug use) are left out.
# Screens: alpha .86 and .87; 44 respondents answered 0 or one value throughout, plausible here
# PII: none; the patient code is replaced by a row number
# Item text: shipped, from the official "Spanish for Peru" PHQ-9 and GAD-7 forms (phqscreeners.com). The deposit has codes
#   only and does not say which Spanish wording was used.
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

URL = "https://ndownloader.figshare.com/files/72207760"
COVS = {"Origen": "cov_site", "Sexo": "cov_gender", "Edad": "cov_age", "Estado_Civil": "cov_marital_status",
        "Nivel_Educativo": "cov_education", "RESULTADO MINI EDM": "cov_mini_depression", "RESULTADO MINI TAG": "cov_mini_anxiety"}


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
    d = pd.read_excel(fetch(URL), sheet_name="Sheet1")
    assert len(d) == 1182 and d["Código_Paciente"].is_unique
    d["id"] = range(1, len(d) + 1)
    d = d.rename(columns=COVS)
    for c in ("cov_mini_depression", "cov_mini_anxiety"):
        d[c] = d[c].replace("NO REALIZADO", pd.NA)
    phq, gad = [f"PHQ9_P{i}" for i in range(1, 10)], [f"GAD7_P{i}" for i in range(1, 8)]
    assert (d[phq].sum(axis=1) == d["PHQ9_Puntaje"]).all() and (d[gad].sum(axis=1) == d["GAD7_Puntaje"]).all()
    ship("villarreal_2026_phq9", d, phq, 0, 3)
    ship("villarreal_2026_gad7", d, gad, 0, 3)


if __name__ == "__main__":
    main()
