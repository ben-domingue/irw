#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.34961248
# DOI: 10.6084/m9.figshare.34961248 (data)
#   Brudek, P. (2026). Retrospectively Perceived Changes in Gerotranscendence and Attitudes Towards One's Own Ageing
#   Among Polish Older Adults: The Mediating Role of Social Support [Data set]. figshare.
#   https://doi.org/10.6084/m9.figshare.34961248
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: Research dataset.sav, 400 respondents, no missing values. Gerotranscendence Scale (GST1-10, 1-6), Berlin
#   Social Support Scales (BSSS1-38, 1-4), Attitudes to Ageing Questionnaire (AAQ1-24, 1-5). Raw items ship; the
#   reversed copies (_R), sums and means do not.
# Covariates: age and the dummies the .sav labels: gender (PLEC_TEST), education (EDU_*), residence (RES_*). Marital
#   status is an unlabelled code and is left out.
# Screens: alpha .92 and .96 for GST and BSSS; AAQ has three subscales in two directions; no straightlined
#   respondent on BSSS or AAQ
# PII: none; respondent ids are row numbers
# Item text: not shipped. The .sav has no labels on the raw items, variable or value; the AAQ is a register hold.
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

URL = "https://ndownloader.figshare.com/files/71972779"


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
    assert len(d) == 400
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["wiek"].astype(int)
    d["cov_gender"] = d["PLEC_TEST"].map({0: "female", 1: "male"})


    def from_dummies(row, labels, ref):
        hits = [lab for c, lab in labels.items() if row[c] == 1]
        assert len(hits) <= 1
        return hits[0] if hits else ref


    edu = {"EDU_ZAW": "vocational", "EDU_SRE": "secondary", "EDU_POL": "post-secondary", "EDU_WYZ": "higher"}
    res = {"RES_MALE": "small town", "RES_DUZE": "larger town"}
    d["cov_education"] = [from_dummies(r, edu, "primary") for _, r in d.iterrows()]
    d["cov_residence"] = [from_dummies(r, res, "village") for _, r in d.iterrows()]
    ship("brudek_2026_gerotranscendence", d, [f"GST{i}" for i in range(1, 11)], 1, 6)
    ship("brudek_2026_social_support", d, [f"BSSS{i}" for i in range(1, 39)], 1, 4)
    ship("brudek_2026_attitudes_ageing", d, [f"AAQ{i}" for i in range(1, 25)], 1, 5)


if __name__ == "__main__":
    main()
