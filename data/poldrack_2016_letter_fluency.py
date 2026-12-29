#!/usr/bin/env python3
# Source: Poldrack et al. (2016). A phenome-wide examination of neural and
#   cognitive function. Scientific Data, 3, 160110. (UCLA Consortium for
#   Neuropsychiatric Phenomics LA5c study.)
# DOI: 10.1038/sdata.2016.110
# Data: https://openneuro.org/datasets/ds000030, phenotype/dkefs.tsv and participants.tsv
# License: CC0 (OpenNeuro dataset record, checked 2026-12-26)
#
# Count table for the `count` collection (irw#4135): D-KEFS letter fluency, with
#   the letters F, A and S each scored in four consecutive 15-second intervals.
#   resp = correct words in the interval. exposure_sec = 15, from the variable
#   descriptions in dkefs.json ("LETTER F: First Interval (1 - 15 seconds)").
#   item = the file's column names (f_one ... s_four). item_family = the letter:
#   its four intervals are one 60-second performance and are not independent.
# The intervals add up to the file's letter totals for everyone.
# Sample: 272 adults aged 21-50: 130 healthy controls and people with
#   schizophrenia (50), bipolar disorder (49) or ADHD (43): cov_diagnosis.
# Not shipped: totals, set-loss and repetition errors, scaled scores.
# Item text: none. The items are task intervals.

import os
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "poldrack_2016_letter_fluency"
UA = {"User-Agent": "irw-pipeline/1.0"}


def fetch(url: str, name: str) -> Path:
    """Download a file once and return its path."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / name
    if not path.exists():
        r = requests.get(url, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def emit(name: str, t: pd.DataFrame, keys: list) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert len(name) <= 40 and not t.duplicated(keys).any()
    assert t["id"].nunique() >= 50 and t["item"].nunique() >= 3  # count-table floor
    assert t["resp"].notna().all() and (t["resp"] >= 0).all()
    t = t.sort_values(keys).reset_index(drop=True)
    fails = [(c.name, c.detail) for c in run_qc(t) if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:160]}")
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
          f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g}")


S3 = "https://s3.amazonaws.com/openneuro.org/ds000030/"
INTERVALS = ("one", "two", "three", "four")


def main() -> None:
    d = pd.read_csv(fetch(S3 + "phenotype/dkefs.tsv", "dkefs.tsv"), sep="\t")
    p = pd.read_csv(fetch(S3 + "participants.tsv", "participants.tsv"), sep="\t")
    items = {f"{l}_{i}": f"letter_{l}" for l in "fas" for i in INTERVALS}
    assert len(d) == 272 and d[list(items)].notna().all().all()
    for l in "fas":
        assert (d[[f"{l}_{i}" for i in INTERVALS]].sum(axis=1) == d[f"{l}_total"]).all()
    p = p.rename(columns={"age": "cov_age", "gender": "cov_gender",
                          "diagnosis": "cov_diagnosis"})
    covs = ["cov_age", "cov_gender", "cov_diagnosis"]
    d = d.merge(p[["participant_id", *covs]], on="participant_id", validate="1:1")
    t = d.rename(columns={"participant_id": "id"}).melt(
        id_vars=["id", *covs], value_vars=list(items), var_name="item", value_name="resp")
    assert len(t) == 272 * 12
    t["resp"] = t["resp"].astype(int)
    t["exposure_sec"] = 15
    t["item_family"] = t["item"].map(items)
    emit("poldrack_2016_letter_fluency",
         t[["id", "item", "resp", "exposure_sec", *covs, "item_family"]], ["id", "item"])


if __name__ == "__main__":
    main()
