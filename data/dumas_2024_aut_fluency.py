#!/usr/bin/env python3
# Source: https://osf.io/ew92m/ (data for Dumas, Dong, Kagan & Campbell 2024,
#   "Exploring the creative personality: Using machine learning to predict fluency
#   and originality in divergent thinking", Creativity Research Journal,
#   doi:10.1080/10400419.2024.2371725).
#   and https://osf.io/gq3f9/ (data for Dumas, Dong & Leveling 2021, "The zone of
#   proximal creativity: What dynamic assessment of divergent thinking reveals
#   about students' latent class membership", Contemporary Educational Psychology
#   67, 102013, doi:10.1016/j.cedpsych.2021.102013). Same people, same ids; the
#   2024 paper re-analyses the second half of the 2021 assessment.
# Licence: CC BY 4.0 on both (OSF node licences, checked 2026-12-23 and 2026-12-28).
# Data: "creative personality data.xlsx" (ew92m), one row per person (334 people);
#   "OSF_Originality scored.xlsx" (gq3f9), one row per scored person (326).
#
# Count table for the `count` collection (irw#4079, irw#4135):
#
#   dumas_2024_aut_fluency  Alternate Uses Task, ten objects. resp = the authors'
#       fluency score per object (the `*fluency` columns). For every person and
#       object it equals the number of non-empty lines typed in the raw responses
#       ("OSF_AUT ICA.csv" in gq3f9), checked 2026-12-28. The five scores that
#       both files carry are identical (asserted below). 326 of the 334 people
#       have scores; the other eight have none for any object.
#   exposure_sec = 120: two minutes per object, for all ten. Neither deposit
#       states it; confirmed by the first author (D. Dumas, personal
#       communication, 2026-12-28).
#   itemcov_instruction: the assessment was dynamic, and the instruction changed
#       halfway (same source).
#         useful    book, rope, fork, brick, pants (first half): "think of as many
#                   useful, practical, or helpful ways to use the object presented
#                   as you can"
#         original  bottle, table, tire, shovel, shoe (second half): "think of as
#                   many surprising, eccentric, unusual, or original ways to use
#                   the object presented as you can"
#       Instruction is tied to object and to order: each object was given under
#       one instruction only, and "useful" always came first. A difference between
#       the halves is not a clean instruction effect.
# Covariates: cov_gender (`Gender`, as answered: Female, Male, Non-binary/ third
#   gender, Prefer not to respond), cov_age, cov_race_ethnicity (`raceethnicity`,
#   as answered; more than one category is comma-separated).
# Not shipped: Top_Ori, Top_Flu, the PCA scores, Flu_Mean, Ori_Mean and the
#   *_Orig originality scores (composites or derived scores); `Sex` (a 0/1 recode
#   of Gender); the 100 Big Five Aspects Scale items in the same file, which
#   would make an ordinary core table and are not built here.
# Item text: none. The items are task prompts named by their object.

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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "osf_ew92m"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://api.osf.io/v2/nodes/{}/files/osfstorage/"
FILE = "creative personality data.xlsx"   # ew92m
FILE_2021 = "OSF_Originality scored.xlsx"  # gq3f9
USEFUL = ["book", "rope", "fork", "brick", "pants"]
ORIGINAL = ["bottle", "table", "tire", "shovel", "shoe"]
INSTRUCTION = {**{f"aut_{o}": "useful" for o in USEFUL},
               **{f"aut_{o}": "original" for o in ORIGINAL}}
EXPOSURE_SEC = 120
COVS = {"Gender": "cov_gender", "age": "cov_age", "raceethnicity": "cov_race_ethnicity"}


def fetch(node: str, name: str) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / name
    if not path.exists():
        j = requests.get(API.format(node), headers=UA, timeout=120).json()
        url = next(f["links"]["download"] for f in j["data"]
                   if f["attributes"]["name"] == name)
        r = requests.get(url, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def emit(tables: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        assert len(name) <= 40 and not t.duplicated(["id", "item"]).any()
        assert t["id"].nunique() >= 100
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


def main() -> None:
    w = pd.read_excel(fetch("ew92m", FILE))
    assert w.shape[0] == 334 and w["ParticipantID"].is_unique
    second = [f"{o}fluency" for o in ORIGINAL]
    scored = w[second].notna()
    assert set(scored.sum(axis=1)) == {0, 5} and scored.all(axis=1).sum() == 326
    assert (w["age"].dropna() % 1 == 0).all() and w["age"].dropna().between(18, 40).all()
    w = w.rename(columns={"ParticipantID": "id", **COVS})
    w["cov_age"] = w["cov_age"].astype("Int64")
    covs = list(COVS.values())

    # The 2021 file scores all ten objects for the same 326 people.
    f = pd.read_excel(fetch("gq3f9", FILE_2021)).rename(columns={"participant": "id"})
    cols = [f"{o}fluency" for o in USEFUL + ORIGINAL]
    assert f["id"].is_unique and f[cols].notna().all().all()
    assert set(f["id"]) == set(w.loc[scored.all(axis=1), "id"])
    m = f[["id"] + cols].merge(w[["id"] + second + covs], on="id", validate="one_to_one",
                               suffixes=("", "_2024"))
    assert len(m) == 326
    for c in second:
        assert (m[c] == m[f"{c}_2024"]).all(), c

    t = m.melt(id_vars=["id"] + covs, value_vars=cols, var_name="item", value_name="resp")
    assert (t["resp"] % 1 == 0).all() and (t["resp"] >= 0).all()
    t["resp"] = t["resp"].astype(int)
    t["item"] = "aut_" + t["item"].str.removesuffix("fluency")
    t["exposure_sec"] = EXPOSURE_SEC
    t["itemcov_instruction"] = t["item"].map(INSTRUCTION)
    t = t[["id", "item", "resp", "exposure_sec"] + covs + ["itemcov_instruction"]]
    assert len(t) == 3260 and t["resp"].between(0, 26).all()
    assert t["itemcov_instruction"].notna().all()
    emit({"dumas_2024_aut_fluency": t.sort_values(["id", "item"]).reset_index(drop=True)})


if __name__ == "__main__":
    main()
