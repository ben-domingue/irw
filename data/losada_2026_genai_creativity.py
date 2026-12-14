#!/usr/bin/env python3
# Source: https://zenodo.org/records/24830828
# DOI: 10.5281/zenodo.24830828 (data)
#   Losada Iglesias, D., Sainz De La Maza, M., Campo Carrasco, L., & Delgado De Frutos, N. (2026). Dataset:
#   creativity, self-efficacy, problem-solving and generative AI dependency in university students [Data set].
#   Zenodo. https://doi.org/10.5281/zenodo.24830828
# License: CC BY 4.0 (stated on the record)
# Data: datos.sav, 404 students, no missing values; libro-de-codigos.md documents every variable. Four scales, 1 =
#   never to 5 = always. Scale means not carried.
# Covariates: sex from the two dummies C1_M and C1_O, self-reported grade average (0-10), frequency of generative AI
#   use (1-5)
# Screens: alpha .79 or higher; 1 respondent gave one answer throughout
# PII: none; respondent ids are row numbers
# Item text: not shipped. libro-de-codigos.md prints the Spanish wording, but all four are adaptations of named
#   published scales (SSCS, GSE-6, an Andalusian health-service scale, Ye et al. 2025) and the deposit gives no
#   terms for them.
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

URL = "https://zenodo.org/api/records/24830828/files/datos.sav/content"
CREATIVITY = [f"CRE_PER{i}" for i in range(1, 6)] + [f"CRE_EFI{i}" for i in range(1, 7)]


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
    assert len(d) == 404
    d["id"] = range(1, len(d) + 1)
    d["cov_gender"] = [("female" if m else "other" if o else "male") for m, o in zip(d["C1_M"], d["C1_O"])]
    d["cov_grade_average"] = d["C2_RA"].round(4)
    d["cov_genai_use"] = d["C3_UDC"].astype(int)
    ship("losada_2026_creativity", d, CREATIVITY, 1, 5)
    ship("losada_2026_general_self_efficacy", d, [f"EF{i}" for i in range(1, 7)], 1, 5)
    ship("losada_2026_problem_solving", d, [f"PS{i}" for i in range(1, 9)], 1, 5)
    ship("losada_2026_genai_dependency", d, [f"DIA{i}" for i in range(1, 7)], 1, 5)


if __name__ == "__main__":
    main()
