#!/usr/bin/env python3
# Source: Martini, Mercer, Gutmann, Dahm, Marhenke & Sachse (2025). Resting after
#   learning or repeating the learned? Psychonomic Bulletin & Review, 33(1).
# DOI: 10.3758/s13423-025-02820-4
# Data: https://osf.io/pa9qy/, Raw data/OSF_Rep_Rest_Analyses.csv
# License: CC BY 4.0 (OSF licence on the node, checked 2026-12-26)
#
# Count table for the `count` collection (irw#4135). Each participant heard three
#   lists of 30 words and recalled each one 12 minutes later. resp = words recalled;
#   exposure_n = 30 (paper: "maximum = 30 words").
#   item = the file's column: what the participant did between learning and recall.
#     Recall1_WakefulResting   quiet rest
#     Recall1_WM_SocialMedia   a working memory task (cov_experiment = 1) or social
#                              media (cov_experiment = 2)
#     Recall1_Repetition       the words were played again
#   The order of the three was counterbalanced.
# Not shipped: recall after one day (Recall2_*). 11 of the participants missed that
#   session and the authors filled in their scores by predictive mean matching. The
#   filled values are whole numbers and the file does not mark them. Immediate recall
#   was complete. Also not shipped: ratings of thinking about the words.
# id is a row index; the file has none. The two experiments had different people.
# Item text: none. The items are conditions.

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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "martini_2025_word_recall"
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


def osf(node: str, path: str, name: str) -> Path:
    return fetch(f"https://files.osf.io/v1/resources/{node}/providers/osfstorage/{path}", name)

ITEMS = ["Recall1_WakefulResting", "Recall1_WM_SocialMedia", "Recall1_Repetition"]


def main() -> None:
    d = pd.read_csv(osf("pa9qy", "68628b935cf820e04ce98f74", "recall.csv"),
                    encoding="utf-8-sig", sep=None, engine="python")
    assert d["Experiment"].value_counts().to_dict() == {1: 43, 2: 65}
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["Age"].astype(int)
    d["cov_gender"] = d["Sex"].map({"W": "female", "M": "male"})
    d["cov_experiment"] = d["Experiment"].astype(int)
    covs = ["cov_age", "cov_gender", "cov_experiment"]
    t = d.melt(id_vars=["id", *covs], value_vars=ITEMS, var_name="item", value_name="resp")
    assert t.notna().all().all() and (t["resp"] % 1 == 0).all()
    t["resp"] = t["resp"].astype(int)
    t["exposure_n"] = 30
    emit("martini_2025_word_recall", t[["id", "item", "resp", "exposure_n", *covs]], ["id", "item"])


if __name__ == "__main__":
    main()
