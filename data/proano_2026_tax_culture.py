#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35236555
# DOI: 10.6084/m9.figshare.35236555 (data)
#   Proaño Chacha, S. A., Bastidas Jiménez, M. J., Jara Molina, M. R., & Zambrano Parrales, F. A. (2026). Trust in
#   the tax administration and tax culture: survey dataset of entrepreneurs and independent professionals in Ecuador
#   [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35236555
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: Datos para figshare - Cultura tributaria.xlsx: sheet "Datos" (411 respondents, 32 items, 1-5 agreement) and
#   sheet "Libro de codigos" (wording, value labels, names of the eight dimensions). Dimension and scale sums are
#   not carried.
# Covariates: labelled from the codebook, in English
# Screens: alpha .85-.93; 42 of 411 respondents gave one answer to all 32 items, kept
# PII: none; respondent ids are row numbers
# Item text: shipped from the codebook sheet (Spanish wording and value labels)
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

URL = "https://ndownloader.figshare.com/files/72304324"
LABELS = {
    "regimen": ("cov_tax_regime", {1: "RUC", 2: "RIMPE"}),
    "sexo": ("cov_gender", {1: "male", 2: "female"}),
    "edad": ("cov_age_group", {1: "18-24", 2: "25-34", 3: "35-44", 4: "45-54", 5: "55+"}),
    "timeRUC": ("cov_years_registered", {1: "under 1", 2: "1-3", 3: "4-6", 4: "7-10"}),
    "actividad": ("cov_activity", {1: "own business", 2: "independent professional"}),
}
SCALES = {"TI": "transparency",
          "ES": "efficiency",
          "II": "integrity",
          "AC": "service",
          "COT": "knowledge",
          "AHI": "attitude",
          "CUT": "compliance",
          "MT": "morale"}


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
    d = pd.read_excel(fetch(URL), sheet_name="Datos")
    assert len(d) == 411
    d["id"] = range(1, len(d) + 1)
    for c, (new, lab) in LABELS.items():
        d[new] = d[c].map(lab)
        assert d[new].notna().all(), c
    for p, name in SCALES.items():
        ship(f"proano_2026_tax_{name}", d, [f"{p}{i}" for i in range(1, 5)], 1, 5)


if __name__ == "__main__":
    main()
