#!/usr/bin/env python3
# Source: Sandkuehler et al. (2023). The effects of creatine supplementation on
#   cognitive performance - a randomised controlled study. BMC Medicine, 21, 440.
# DOI: 10.1186/s12916-023-03146-5
# Data: https://osf.io/xpwkc/, "VLMT final data for osf.xlsx"
# License: CC BY 4.0 (OSF licence on the node, checked 2026-12-26)
#
# Count table for the `count` collection (irw#4135): the German Auditory Verbal
#   Learning Test (VLMT), given at three appointments. resp = words recalled.
#   item, from the deposit's codebook: A1-A5, five immediate recalls of list A;
#   B1, recall of a second list; A6, list A again straight after B1; A7, list A
#   after about 40 minutes of other tests.
#   exposure_n = 15 for the list A items: the codebook scores recognition of list A
#   as CorrectA/15. It does not state the length of list B, so B1 has none.
#   No exposure_sec: no limit is stated.
# Design: randomised double-blind cross-over trial, 6 weeks on each supplement.
#   wave = 1 baseline, 2 after the first supplement, 3 after the second.
#   treat = 1 after creatine, 0 after placebo, empty at baseline.
# The file's sum over A1-A5 equals the sum of the five items wherever all are given.
# id = participant_code, the study's own code.
# Covariates: cov_diet (vegetarian or omnivore), cov_supplement_order.
# Not shipped: recognition scores; tester; the other tests, which have one score per
#   appointment.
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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "sandkuhler_2023_word_recall"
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

ITEMS = ["A1", "A2", "A3", "A4", "A5", "B1", "A6", "A7"]


def main() -> None:
    d = pd.read_excel(osf("xpwkc", "642c261a9192063035eef881", "vlmt.xlsx"))
    assert len(d) == 147 and d["participant_code"].is_unique
    order = d["order_supplement"].map({"creatine_first": 2, "placebo_first": 3})
    parts = []
    for wave, visit in enumerate("ABC", start=1):
        x = d[[f"{visit}_{i}" for i in ITEMS]].apply(pd.to_numeric)
        five = x.iloc[:, :5]
        full = five.notna().all(axis=1)
        assert (five.sum(axis=1)[full] == d.loc[full, f"{visit}_SumA1toA5"]).all()
        for i in ITEMS:
            parts.append(pd.DataFrame({
                "id": d["participant_code"], "item": i, "resp": x[f"{visit}_{i}"],
                "wave": wave,
                "treat": None if wave == 1 else (order == wave).where(order.notna()),
                "exposure_n": None if i == "B1" else 15,
                "cov_diet": d["diet"].map({"V": "vegetarian", "O": "omnivore"}),
                "cov_supplement_order": d["order_supplement"]}))
    t = pd.concat(parts, ignore_index=True).dropna(subset=["resp"])
    assert (t["resp"] % 1 == 0).all()
    t["resp"] = t["resp"].astype(int)
    for c in ("treat", "exposure_n"):
        t[c] = pd.to_numeric(t[c].astype("float")).astype("Int64")
    emit("sandkuhler_2023_word_recall", t, ["id", "wave", "item"])


if __name__ == "__main__":
    main()
