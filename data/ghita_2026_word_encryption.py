#!/usr/bin/env python3
# Source: Ghita & Maas (2026). The effects of reporting frequency and reporting
#   structure on employee effort. Accounting Open, 2, 100008.
# DOI: 10.1016/j.accop.2026.100008
# Data: https://doi.org/10.21942/uva.30384886.v1 (University of Amsterdam figshare)
# License: CC BY 4.0 (figshare record, checked 2026-12-26)
#
# Count table for the `count` collection (irw#4135): a real-effort task in which
#   the 122 participants in the employee role encrypt three-letter words with a
#   code table, in four periods. resp = words correctly encrypted in the period.
#   exposure_sec = 320, the length of a period (deposit description).
#   rt = seconds worked. After 20 seconds a stop button appears, and stopping
#   early earns points, so a low count can be a choice to stop: use rt with resp.
# item = period_1 ... period_4.
# Design (between persons): cov_high_reporting_frequency (1 high, 0 low) and
#   cov_wide_span (span of control: 1 wide, 0 small), as coded in the file.
#   cluster_id = the group of employees under one manager (GroupID).
# Left out: the managers (role = 1), who do not do the task.
# Not shipped: the date and time of the session; incorrect encryptions; the
#   practice period; questionnaires.
# Item text: none. The items are work periods.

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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "ghita_2026_word_encryption"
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


URL = "https://ndownloader.figshare.com/files/58834882"


def main() -> None:
    d = pd.read_excel(fetch(URL, "effort.xlsx"), sheet_name="Data")
    d = d[d["role"] == 0]
    assert len(d) == 122 and d["SubjectID"].is_unique
    scores = d[[f"q{i}score" for i in range(1, 5)]]
    assert (scores.sum(axis=1) == d["annualscore"]).all()
    parts = [pd.DataFrame({
        "id": d["SubjectID"].astype(int), "item": f"period_{i}",
        "resp": d[f"q{i}score"].astype(int), "rt": d[f"q{i}secondsused"],
        "exposure_sec": 320, "cluster_id": d["GroupID"].astype(int),
        "cov_age": d["Age"].astype(int), "cov_gender": d["Gender"].map({1: "male", 2: "female"}),
        "cov_high_reporting_frequency": d["freqcondition"].astype(int),
        "cov_wide_span": d["widespan"].astype(int)}) for i in range(1, 5)]
    t = pd.concat(parts, ignore_index=True)
    assert t.notna().all().all() and (t["rt"] <= 320).all()
    emit("ghita_2026_word_encryption", t, ["id", "item"])


if __name__ == "__main__":
    main()
