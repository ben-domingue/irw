#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35235559
# DOI: 10.6084/m9.figshare.35235559 (data)
#   Talavera-Velasco, B., García-Barja, P., & Luceño-Moreno, L. (2026). Burnout and coping strategies HCPs [Data
#   set]. figshare. https://doi.org/10.6084/m9.figshare.35235559
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: bbdd_burnoutHCP_Database.sav, 682 respondents. Columns are named after the item wording with the item number
#   in front (@1Mesiento...); items ship as mbi_k and cae_k, k being that number. Maslach Burnout Inventory, 22
#   items 0-6, and the coping questionnaire CAE, 42 items 0-4. Subscale sums not carried.
# Covariates: role, ICU work, gender, age, years in the profession, children, on-call work; labelled from the .sav.
#   Region left out.
# Screens: 1 respondent gave one answer throughout
# PII: none; respondent ids are row numbers
# Item text: not shipped. Column names hold the Spanish wording, cut off at the SPSS name length; the MBI is a
#   register block and the CAE is a published third-party test.
import io
import re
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

URL = "https://ndownloader.figshare.com/files/72296362"
ROLE = {1: "physician", 2: "nurse or midwife", 3: "nursing assistant"}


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
    d, meta = read_sav(URL)
    assert len(d) == 682 and len(meta.variable_value_labels["Puestoquedesempeñaenlaactualidad"]) == 3
    d["id"] = range(1, len(d) + 1)
    d["cov_role"] = d["Puestoquedesempeñaenlaactualidad"].map(ROLE)
    d["cov_gender"] = d["Género"].map({0: "female", 1: "male or other"})
    d["cov_age"] = d["Edad"].astype(int)
    d["cov_years_in_health_care"] = (d["Antiguedad_Total_Como_Sanitario_MESES"] / 12).round(2)
    d["cov_has_children"] = d["NUMERO_HIJOS_SI_NO"].map({0: "no", 1: "yes"})
    d["cov_on_call"] = d["GUARDIAS_SI_NO"].map({0: "no", 1: "yes"})
    cols = [c for c in d if re.match(r"@\d", c)]
    assert len(cols) == 64
    for name, code, block, hi in (("mbi", "mbi", cols[:22], 6), ("coping_cae", "cae", cols[22:], 4)):
        nums = [int(re.match(r"@(\d+)", c).group(1)) for c in block]
        assert nums == list(range(1, len(block) + 1)), name
        ship(f"talavera_2026_{name}", d, {c: f"{code}_{n}" for c, n in zip(block, nums)}, 0, hi)


if __name__ == "__main__":
    main()
