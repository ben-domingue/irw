#!/usr/bin/env python3
# Source: National Center for Health Statistics, National Health and Nutrition
#   Examination Survey (NHANES), Cognitive Functioning (CFQ) and Demographics
#   (DEMO) public-use files, 2011-2012 and 2013-2014.
#   https://wwwn.cdc.gov/nchs/nhanes/
# Terms: public domain, subject to the NCHS Data User Agreement
#   (https://www.cdc.gov/nchs/policy/data-user-agreement.html), as for nhanes_phq9:
#   statistical analysis or reporting only; make no attempt to learn the identity
#   of any participant; do not link to individually identifiable data.
#
# Count table for the `count` collection (irw#4135): the CERAD Word Learning
#   subtest, given to participants aged 60 and over. Ten unrelated words are
#   shown and recalled in three learning trials, and recalled once more after two
#   other tests. resp = words recalled; exposure_n = 10 (the CFQ documentation:
#   "The maximum score possible on each trial is 10").
#   item = CFDCST1, CFDCST2, CFDCST3 (learning trials) and CFDCSR (delayed recall).
# id = SEQN, unique across cycles and the same as in nhanes_phq9.
# SAS transport zeros read as about 5e-79; scores are rounded to integers.
# People with no score on any of the four are left out, and missing scores have
#   no row.
# Covariates: cov_cycle, cov_age (top-coded at 80), cov_gender (1 male, 2 female),
#   cov_test_language (CFALANG, as coded in the CFQ documentation).
# Survey weights are not included.
# Not shipped: intrusion counts; animal fluency and digit symbol, one score each.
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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "nhanes_word_recall"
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


BASE = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/"
CYCLES = {"2011-2012": (2011, "G"), "2013-2014": (2013, "H")}
ITEMS = ["CFDCST1", "CFDCST2", "CFDCST3", "CFDCSR"]


def main() -> None:
    parts = []
    for cycle, (year, letter) in CYCLES.items():
        read = lambda f: pd.read_sas(  # noqa: E731
            fetch(f"{BASE}{year}/DataFiles/{f}_{letter}.xpt", f"{f}_{letter}.xpt"))
        d = read("CFQ").merge(read("DEMO")[["SEQN", "RIDAGEYR", "RIAGENDR"]],
                              on="SEQN", how="left", validate="1:1")
        assert (d["RIDAGEYR"] >= 60).all()
        parts.append(d.assign(cov_cycle=cycle))
    d = pd.concat(parts, ignore_index=True)
    d["id"] = d["SEQN"].astype(int)
    d["cov_age"] = d["RIDAGEYR"].astype(int)
    d["cov_gender"] = d["RIAGENDR"].astype(int)
    d["cov_test_language"] = d["CFALANG"].round().astype("Int64")
    covs = ["cov_cycle", "cov_age", "cov_gender", "cov_test_language"]
    t = d.melt(id_vars=["id", *covs], value_vars=ITEMS, var_name="item",
               value_name="resp").dropna(subset=["resp"])
    assert ((t["resp"] - t["resp"].round()).abs() < 1e-9).all()
    t["resp"] = t["resp"].round().astype(int)
    t["exposure_n"] = 10
    assert t["id"].nunique() == 3149 and len(t) == 12547
    emit("nhanes_word_recall", t[["id", "item", "resp", "exposure_n", *covs]],
         ["id", "item"])


if __name__ == "__main__":
    main()
