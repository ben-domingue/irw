#!/usr/bin/env python3
# Source: Poldrack et al. (2016). A phenome-wide examination of neural and
#   cognitive function. Scientific Data, 3, 160110. (UCLA Consortium for
#   Neuropsychiatric Phenomics LA5c study.)
# DOI: 10.1038/sdata.2016.110
# Data: https://openneuro.org/datasets/ds000030, phenotype/cvlt.tsv and participants.tsv
# License: CC0 (OpenNeuro dataset record, checked 2026-12-26)
#
# Count table for the `count` collection (irw#4135): the eight free recalls of the
#   California Verbal Learning Test (CVLT-II). resp = words recalled.
#   exposure_n = 16: cvlt.json gives each of these variables the range 0 to 16.
#   item = the file's column names: cvlt_cor1-cvlt_cor5 (five learning trials of
#   list A), cvlt_bf (list B), cvlt_sdf and cvlt_ldf (list A after a short and a
#   long delay).
# The five trials add up to the file's trials 1-5 total for everyone.
# Sample: 272 adults aged 21-50, as in poldrack_2016_letter_fluency (same ids).
# Not shipped: cued recall, recognition, intrusions, derived and standard scores.
# Item text: none. The items are trials.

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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "poldrack_2016_word_recall"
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
TRIALS = [f"cvlt_cor{i}" for i in range(1, 6)]
ITEMS = TRIALS + ["cvlt_bf", "cvlt_sdf", "cvlt_ldf"]


def main() -> None:
    d = pd.read_csv(fetch(S3 + "phenotype/cvlt.tsv", "cvlt.tsv"), sep="\t")
    p = pd.read_csv(fetch(S3 + "participants.tsv", "participants.tsv"), sep="\t")
    assert len(d) == 272 and d[ITEMS].notna().all().all()
    assert (d[TRIALS].sum(axis=1) == d["cvlt_totcor"]).all()
    p = p.rename(columns={"age": "cov_age", "gender": "cov_gender",
                          "diagnosis": "cov_diagnosis"})
    covs = ["cov_age", "cov_gender", "cov_diagnosis"]
    d = d.merge(p[["participant_id", *covs]], on="participant_id", validate="1:1")
    t = d.rename(columns={"participant_id": "id"}).melt(
        id_vars=["id", *covs], value_vars=ITEMS, var_name="item", value_name="resp")
    t["exposure_n"] = 16
    emit("poldrack_2016_word_recall", t[["id", "item", "resp", "exposure_n", *covs]],
         ["id", "item"])


if __name__ == "__main__":
    main()
