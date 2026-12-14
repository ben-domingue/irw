#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/16MSPL
# DOI: 10.7910/DVN/16MSPL (data)
#   Choi, D., & Jayanti, R. (2026). Replication Data for: Disclosure of Pharmaceutical Industry Payments and Patient
#   Trust in Physician [Data set]. Harvard Dataverse. https://doi.org/10.7910/DVN/16MSPL
# License: CC0 1.0 (stated on the record)
# Data: nine SPSS files, one per study, merged with cov_study since the scales are the same. "Web Appendix C.tab" is
#   left out: its 804 rows are study 3_2 and supplementary study 4 again.
# Tables: trust in own physician (4 semantic-differential items, 1-9, all studies); motives attributed to a
#   physician who takes payments (4 items, 1-7, four studies; 1 and 3 self-serving, 2 and 4 patient-serving);
#   perceived conflict of interest (4 items) and objectivity (4 items), supplementary study 3 only
# Scoring: the columns att2r and att4r carry the answer labels and are the raw ones; att2 and att4 are reversed
#   copies, not used. Items are named att1, att2r, att3, att4r in every study.
# Covariates: study, age, gender, and the disclosed payment where a study varied it (cov_payment)
# Screens: alpha .95-.98 for trust in every study
# PII: none; respondent ids are row numbers
# Item text: shipped for the motives, conflict and objectivity tables (SPSS variable and value labels). Not shipped for trust:
#   its four stems follow the trust scale of Morgan & Hunt (1994), a published instrument.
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

URL = "https://dataverse.harvard.edu/api/access/datafile/{}?format=original"
# study: (file id, N, {payment code: label})
LOWHIGH = {0: "low", 1: "high"}
STUDIES = {
    "pilot": (14510126, 150, None),
    "study 1": (14510118, 145, LOWHIGH),
    "study 2": (14510122, 202, {0: "neutral disclosure", 1: "specific disclosure"}),
    "study 3_1": (14510124, 200, None),
    "study 3_2": (14510121, 404, LOWHIGH),
    "supplementary 1": (14510117, 202, LOWHIGH),
    "supplementary 2": (14510123, 300, None),
    "supplementary 3": (14510125, 301, None),
    "supplementary 4": (14510120, 400, LOWHIGH),
}
TRUST = [f"trust{i}" for i in range(1, 5)]
ATT = ["att1", "att2r", "att3", "att4r"]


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
    parts = []
    for study, (fid, n, pay) in STUDIES.items():
        d, meta = read_sav(URL.format(fid))
        assert len(d) == n, (study, len(d))
        d = d.rename(columns={f"self_{c}": c for c in ATT if f"self_{c}" in d})
        out = d[[c for c in TRUST + ATT + [f"{p}{i}" for p in ("con", "obj") for i in range(1, 5)] if c in d]].copy()
        age = next((c for c in ("age", "Q6") if c in d), None)
        sex = next((c for c in ("gender", "Q7") if c in d), None)
        out["cov_study"] = study
        out["cov_age"] = d[age] if age else pd.NA
        labels = meta.variable_value_labels.get(sex, {})
        out["cov_gender"] = d[sex].map({k: v.lower() for k, v in labels.items()}) if labels else pd.NA
        out["cov_payment"] = d["payment"].map(pay) if pay else pd.NA
        parts.append(out)
    d = pd.concat(parts, ignore_index=True)
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["cov_age"].astype("Int64")
    ship("choi_2026_physician_trust", d, TRUST, 1, 9)
    ship("choi_2026_payment_motives", d[d["att1"].notna()], ATT, 1, 7)
    s3 = d[d["cov_study"] == "supplementary 3"].drop(columns=["cov_study", "cov_payment"])
    ship("choi_2026_conflict_of_interest", s3, [f"con{i}" for i in range(1, 5)], 1, 7)
    ship("choi_2026_physician_objectivity", s3, [f"obj{i}" for i in range(1, 5)], 1, 7)


if __name__ == "__main__":
    main()
