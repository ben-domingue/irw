#!/usr/bin/env python3
# Source: https://osf.io/qdjg2/ (data for Mori & Sugiyama 2026, "Item analyses of
#   the 20-item prosopagnosia index using classical test theory and item response
#   theory", Behavior Research Methods 58(9), 266,
#   doi:10.3758/s13428-026-03145-3).
# Licence: CC BY 4.0, stated in the deposit's ReadMe ("Data and scripts are shared
#   under a CC BY 4.0 license"). The OSF licence field is empty.
# Data: "MS_Oct20_2025_PI20_Data.csv", adults in Japan recruited on CrowdWorks,
#   July-August 2025, Japanese version of the PI20.
#
# Table: mori_2026_pi20, 20 items, 1 (strongly disagree) to 5 (strongly agree).
#
# Reverse-keyed items are ALREADY RECODED by the depositors: for Q08, Q09, Q13, Q17
#   and Q19 the file holds 6 minus the answer given (paper, Instruments; ReadMe,
#   "Reversed items corrected"). They ship as deposited, so a higher value means
#   more face-recognition difficulty on every item, and on those five it means
#   DISagreement with the printed wording.
# Q03 is not reverse-keyed. It correlates weakly or negatively with the others; the
#   paper reports the same and discusses why.
#
# Not shipped: the four rows with IDs A-D, which the authors excluded (three failed
#   a directed-question check, one did not accept the response instructions). Two of
#   them also hold values above 5.
# cov_sex: 1 female, 2 male, 3 "unknown" in the ReadMe and "nonbinary" in the paper
#   (3 people).

import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
URL = "https://osf.io/download/eafr5/"
NAME = "mori_2026_pi20"
ITEMS = [f"Q{i:02d}" for i in range(1, 21)]


def main() -> None:
    d = pd.read_csv(URL, dtype={"ID": str})
    assert d.shape == (603, 23) and d["ID"].is_unique and not d.isna().any(axis=None)
    d = d[~d["ID"].isin(list("ABCD"))].copy()
    assert len(d) == 599
    d["ID"] = d["ID"].astype(int)

    t = d.rename(columns={"ID": "id", "Age": "cov_age", "Sex": "cov_sex"}).melt(
        id_vars=["id", "cov_age", "cov_sex"], value_vars=ITEMS,
        var_name="item", value_name="resp")
    assert t["resp"].isin(range(1, 6)).all() and len(t) == 599 * 20
    t = t[["id", "item", "resp", "cov_age", "cov_sex"]].sort_values(["id", "item"])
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
