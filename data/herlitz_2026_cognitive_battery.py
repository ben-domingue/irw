#!/usr/bin/env python3
# Source: Herlitz et al. (2026). The power of many small sex differences in cognition,
#   personality, and interests. Scientific Reports, 16, 16572.
# DOI: 10.1038/s41598-026-53824-6
# Data: https://osf.io/kfxp3/, data and scripts/data.csv; variables_spreadsheet.xlsx,
#   readme.txt and testenvironment.pdf (screenshots of the test) document it.
# License: CC BY 4.0 (OSF licence on the project, checked 2026-12-26)
#
# 2,766 Swedish adults aged 35-46 who took an online battery in Swedish. One table
#   per task or questionnaire; the same id is the same person in all of them.
#
#   herlitz_2026_verbal_fluency    count table (irw#4135): correct words typed for the
#       letters F, A and S. exposure_sec = 60 (codebook: "after 60 seconds").
#   herlitz_2026_line_angle        20 line angle judgments, 0/1.
#   herlitz_2026_mental_rotation   10 trials, each with two rotations to find: 0-2.
#   herlitz_2026_face_memory       40 faces, old or new. 1 = correct answer: the item
#       sum equals hits plus correct rejections for all 2,680 complete cases.
#   herlitz_2026_emotion_eyes      Reading the Mind in the Eyes Test, 36 items, 0/1.
#   herlitz_2026_bfi2              Big Five Inventory-2, 60 items, 1-5, all higher =
#       more of the domain. The authors had already reversed the 30 items that need it
#       (paper); in the file all item pairs within a domain correlate positively and
#       the item means equal the domain scores. Items keep the file's names: letter =
#       domain, e.g. c1.1; "." becomes "_".
#   herlitz_2026_interest_people, herlitz_2026_interest_things
#       Person-Thing Orientation Scale, short adapted version, 1-6. The paper and the
#       codebook say 1-5, but the test screenshots show six options (inte alls, lite,
#       maattligt, ganska mycket, vaeldigt mycket, extremt mycket) and the data hold six.
#
# The item sums equal the file's own scores (asserted below). Partial records are kept.
# Not shipped: word recall and recognition (person totals only), occupation, year of
#   birth, years of education.
# Item text: not shipped. The Swedish wording is in variables_spreadsheet.xlsx (BFI-2,
#   interests), but BFI-2 and RMET are blocked in instrument_rights_register.csv and
#   the interest items adapt a named scale (Graziano et al.) with no grant found.
#   The other tasks have pictures or letters as items.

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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "herlitz_2026_cognitive_battery"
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
    floor, items = (50, 3) if {"exposure_sec", "exposure_n"} & set(t) else (100, 2)
    assert t["id"].nunique() >= floor and t["item"].nunique() >= items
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


URL = "https://osf.io/download/2s6q5/"
COVS = ["cov_age", "cov_gender"]


def main() -> None:
    d = pd.read_csv(fetch(URL, "data.csv"), low_memory=False)
    assert len(d) == 2766
    d["id"] = d["Unnamed: 0"]  # the file's row number; Subject_id is empty or not numeric
    assert d["id"].is_unique
    d["cov_age"] = (d["Days_of_age_at_experiment_start"] // 365.25).astype(int)
    d["cov_gender"] = d["Q_Misc_Legal_sex_birth"].map({"Man": "male", "Woman": "female"})
    assert d["cov_gender"].notna().all()

    def table(name, items, exposure=None):
        t = d.melt(id_vars=["id", *COVS], value_vars=list(items), var_name="col",
                   value_name="resp").dropna(subset=["resp"])
        t["item"] = t["col"].map(items)
        assert (t["resp"] % 1 == 0).all()
        t["resp"] = t["resp"].astype(int)
        cols = ["id", "item", "resp"]
        if exposure:
            t["exposure_sec"] = exposure
            cols.append("exposure_sec")
        emit(name, t[[*cols, *COVS]], ["id", "item"])

    def check(items, score, mean=False):
        full = d[list(items)].notna().all(axis=1) & d[score].notna()
        total = d.loc[full, list(items)].agg("mean" if mean else "sum", axis=1)
        assert full.sum() > 2500 and ((total - d.loc[full, score]).abs() < 1e-9).all(), score

    table("herlitz_2026_verbal_fluency",
          {f"Verbal_flow_{x}_after_60_approved_number": f"letter_{x}" for x in "FAS"}, 60)

    def numbered(prefix, n):
        return {f"{prefix}{i}": f"{prefix}{i}" for i in range(1, n + 1)}

    for name, prefix, n, score in [
            ("line_angle", "lines_", 20, "Lines_raw_score"),
            ("mental_rotation", "rotation_", 10, "Rotation_score"),
            ("emotion_eyes", "Eyes_item_", 36, "Eyes_raw_score")]:
        check(numbered(prefix, n), score)
        table(f"herlitz_2026_{name}", numbered(prefix, n))

    faces = numbered("Fm_recog_", 40)
    full = d[list(faces)].notna().all(axis=1)
    right = 20 * d["Fm_recognition_hit_rate"] + 20 * (1 - d["Fm_recognition_false_alarm_rate"])
    assert ((d[list(faces)].sum(axis=1) - right)[full].abs() < 1e-6).all()
    table("herlitz_2026_face_memory", faces)

    domains = {"e": "extraversion", "a": "agreeableness", "c": "conscientiousness",
               "n": "neuroticism", "o": "openness"}
    bfi = {}
    for x, score in domains.items():
        cols = {f"{x}{i}.{j}": f"{x}{i}_{j}" for j in range(1, 5) for i in range(1, 4)}
        assert (d[list(cols)].corr() > 0).all().all()
        check(cols, score, mean=True)
        bfi.update(cols)
    table("herlitz_2026_bfi2", bfi)

    q = "Q_Interests_question_"
    things = {f"{q}{i}": f"interests_{i}" for i in (1, 3, 6, 8, 11)}
    people = {f"{q}{i}": f"interests_{i}" for i in (2, 4, 5, 7, 9, 10, 12, 13)}
    check(things, "thingsscore", mean=True)
    check(people, "peoplescore", mean=True)
    table("herlitz_2026_interest_things", things)
    table("herlitz_2026_interest_people", people)


if __name__ == "__main__":
    main()
