#!/usr/bin/env python3
# Source: https://zenodo.org/records/24931851
# DOI: 10.5281/zenodo.24931851 (data)
#   Serpe, D. (2026). dataset for Living with a chronic gut-brain disorder: perceived stress, eating styles, and
#   food-related quality of life in irritable bowel syndrome [Data set]. Zenodo.
#   https://doi.org/10.5281/zenodo.24931851
# License: CC BY 4.0 (stated on the record)
# Data: Dataset_colon_irritabile.xlsx, 263 adults; its metadata sheet names the blocks. 999 is missing. Food-related
#   quality of life (QolIBS1-30 without 25, where an attention check stood), symptom severity (GraS1-4), eating
#   style (StileAli, 7 items), intuitive eating (IntuAli1-15), low-FODMAP adherence (Ade1-5).
# Not carried: Stress1-4 (PSS-4): all four items correlate positively, so the two positively worded ones were
#   already reversed, and the deposit does not say so. Scale scores.
# Covariates: age, gender (code) and the two attention checks. Other demographics are unexplained codes; region,
#   weight and height left out.
# Screens: alpha .62-.92; 1 respondent straightlined the 29-item scale. Whether any intuitive-eating item was
#   reversed is not documented; item 7 runs against the rest.
# PII: none; respondent ids are row numbers
# Item text: not shipped. The file gives codes only.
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

URL = "https://zenodo.org/api/records/24931851/files/Dataset_colon_irritabile.xlsx/content"
# item prefix: (table suffix, number of items)
SCALES = {"QolIBS": ("food_quality_of_life", 29), "GraS": ("ibs_severity", 4), "StileAli": ("eating_style", 7),
          "IntuAli": ("intuitive_eating", 15), "Ade": ("fodmap_adherence", 5)}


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
    d = pd.read_excel(fetch(URL), sheet_name="Dataset_ibs")
    assert len(d) == 263 and d["ID"].is_unique
    d["id"] = range(1, len(d) + 1)
    d = d.rename(columns={"Età": "cov_age", "Genere": "cov_gender", "ATTENTIONCHECK1": "cov_attention_check_1",
                          "ATTENTIONCHECK2": "cov_attention_check_2"})
    for p, (name, n) in SCALES.items():
        items = [c for c in d if c.startswith(p) and c[len(p):].isdigit()]
        assert len(items) == n, name
        d[items] = d[items].where(d[items] != 999)
        ship(f"serpe_2026_{name}", d, items, 1, 5)


if __name__ == "__main__":
    main()
