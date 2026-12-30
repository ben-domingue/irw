#!/usr/bin/env python3
# Source: https://osf.io/4jyxb/ (data for Double 2025, "Survey measures of
#   metacognitive monitoring are often false", Behavior Research Methods 57(3),
#   97, doi:10.3758/s13428-025-02621-6). Study 2.
# Licence: none on the OSF project. The author gave written permission by email
#   to modify and distribute the project's data under CC BY 4.0 (irw#850, 2025).
# Data: "ex2-self-reports-metacognition-clean-data.csv", 179 people recruited on
#   Prolific who completed both sessions. One of them has no answer to any of the
#   eight items, so the table has 178.
#
# Table: double_2025_metacog_monitoring_s2, the final eight-item metacognitive
#   monitoring scale, 1 (Strongly Disagree) to 6 (Strongly Agree). Items keep the
#   deposit's names, Q_1 to Q_8. Q_1-Q_4 are the online monitoring subscale and
#   Q_5-Q_8 metacognitive awareness: the deposit's `monitor` and `aware` totals are
#   the sums of those columns (asserted below).
#
# Study 1 is a separate table, metacogmonitoring_double2025: 300 other responses to
#   the 64-item pool the eight items were picked from. The two are NOT merged: its
#   item codes (Q1_1 ...) are different. The paper's Table 1 prints the four items
#   of each subscale, but nothing in the deposit ties a column to a wording.
#
# Covariates: age, sex, and four person-level results from the tasks done about
#   four weeks earlier: accuracy and mean confidence (1 Guessing - 6 Certain) on 12
#   Raven's matrices and on a dot-comparison task. Raven's confidence was asked of
#   a subset of 87 people by design. The deposit's other task indices
#   (metacognitive sensitivity and similar) are left out; the trials are not
#   deposited.

import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
URL = "https://osf.io/download/wajv3/"
NAME = "double_2025_metacog_monitoring_s2"
ITEMS = [f"Q_{i}" for i in range(1, 9)]
COVS = {"Age": "cov_age", "Sex": "cov_sex",
        "rpm_mean_acc": "cov_raven_accuracy", "rpm_mean_conf": "cov_raven_confidence",
        "dots_mean_acc": "cov_dots_accuracy", "dots_mean_conf": "cov_dots_confidence"}


def main() -> None:
    d = pd.read_csv(URL)
    assert d.shape == (179, 27) and d["ResponseId"].is_unique
    full = d.dropna(subset=ITEMS)
    assert len(full) == 178 and d.loc[~d.index.isin(full.index), ITEMS].isna().all(axis=None)
    assert (full[ITEMS[:4]].sum(axis=1) == full["monitor"]).all()
    assert (full[ITEMS[4:]].sum(axis=1) == full["aware"]).all()

    t = full.rename(columns={"ResponseId": "id", **COVS}).melt(
        id_vars=["id", *COVS.values()], value_vars=ITEMS, var_name="item", value_name="resp")
    t["resp"] = t["resp"].astype(int)
    assert t["resp"].between(1, 6).all()
    t = t[["id", "item", "resp", *COVS.values()]].sort_values(["id", "item"])
    report = irw_validate.validate_frame(t, label=NAME, profile="upload")
    for f in report.warnings:
        print(f"    [validate warn] {f.check}: {f.message[:200]}")
    assert report.conforms and not report.errors, [(f.check, f.message) for f in report.errors]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{NAME}.csv", index=False)
    print(f"{NAME}: rows={len(t)} ids={t['id'].nunique()} items={t['item'].nunique()} "
          f"resp={t['resp'].min()}-{t['resp'].max()}")


if __name__ == "__main__":
    main()
