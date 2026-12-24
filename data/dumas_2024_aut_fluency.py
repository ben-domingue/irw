#!/usr/bin/env python3
# Source: https://osf.io/ew92m/ (data for Dumas, Dong, Kagan & Campbell 2024,
#   "Exploring the creative personality: Using machine learning to predict fluency
#   and originality in divergent thinking", Creativity Research Journal,
#   doi:10.1080/10400419.2024.2371725).
# Licence: CC BY 4.0 (OSF node licence, checked 2026-12-23).
# Data: "creative personality data.xlsx", one row per person (334 people).
#
# Count table for the `count` collection (irw#4079):
#
#   dumas_2024_aut_fluency  Alternate Uses Task, five objects: bottle, table,
#       tire, shovel, shoe. resp = the authors' fluency score per object (the
#       `*fluency` columns). It equals the number of non-empty lines the person
#       typed for the object in the raw responses of the sister deposit
#       (https://osf.io/gq3f9/, same participant ids), checked for bottle and
#       shoe on 2026-12-23. 326 of the 334 people have scores; the other eight
#       have none for any object.
#       NO exposure column: the deposit does not state the time allowed per
#       object and no open copy of the paper was found. Add exposure_sec when the
#       limit is confirmed.
#
# The sister deposit holds raw responses for five more objects (book, rope, fork,
#   brick, pants) from the same session, a dynamic assessment (Dumas, Dong &
#   Leveling 2021, doi:10.1016/j.cedpsych.2021.102013). They are not scored here:
#   the authors give no fluency score for them, and the two sets of five may have
#   been given under different instructions.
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
API = "https://api.osf.io/v2/nodes/ew92m/files/osfstorage/"
FILE = "creative personality data.xlsx"
ITEMS = {"bottlefluency": "aut_bottle", "tablefluency": "aut_table",
         "tirefluency": "aut_tire", "shovelfluency": "aut_shovel",
         "shoefluency": "aut_shoe"}
COVS = {"Gender": "cov_gender", "age": "cov_age", "raceethnicity": "cov_race_ethnicity"}


def fetch() -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / FILE
    if not path.exists():
        j = requests.get(API, headers=UA, timeout=120).json()
        url = next(f["links"]["download"] for f in j["data"]
                   if f["attributes"]["name"] == FILE)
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
    w = pd.read_excel(fetch())
    assert w.shape[0] == 334 and w["ParticipantID"].is_unique
    scored = w[list(ITEMS)].notna()
    assert set(scored.sum(axis=1)) == {0, 5} and scored.all(axis=1).sum() == 326
    assert (w["age"].dropna() % 1 == 0).all() and w["age"].dropna().between(18, 40).all()
    w = w.rename(columns={"ParticipantID": "id", **COVS})
    w["cov_age"] = w["cov_age"].astype("Int64")
    covs = list(COVS.values())

    t = w.melt(id_vars=["id"] + covs, value_vars=list(ITEMS), var_name="item",
               value_name="resp").dropna(subset=["resp"])
    assert (t["resp"] % 1 == 0).all() and (t["resp"] >= 0).all()
    t["resp"] = t["resp"].astype(int)
    t["item"] = t["item"].map(ITEMS)
    t = t[["id", "item", "resp"] + covs]
    assert len(t) == 1630 and t["resp"].between(0, 24).all()
    emit({"dumas_2024_aut_fluency": t.sort_values(["id", "item"]).reset_index(drop=True)})


if __name__ == "__main__":
    main()
