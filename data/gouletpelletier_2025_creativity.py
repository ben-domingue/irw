#!/usr/bin/env python3
# Source: https://osf.io/94pb3/ (data for Goulet-Pelletier, Beaudin & Cousineau
#   2025, "Investigating the negative link between perfectionism and emotional
#   divergent thinking", Discover Psychology 5, 9,
#   doi:10.1007/s44202-025-00330-x).
# Licence: none on the OSF project. Written permission from the first author by
#   email, 2026-12-28, in reply to a request that proposed CC BY 4.0.
# Data: "Dataset_Investigating the Negative Link.sav", one row per person: 282
#   undergraduates at a French/English bilingual university in Ontario. This is
#   the authors' analysis sample; they had already removed 60 of 342 people
#   (missing data, repeat participation, under 20 minutes, outliers).
#
# Eight tables, linked by `id` (the deposit's ID):
#
#   gouletpelletier_2025_dt_fluency      number of answers to four divergent
#       thinking prompts. Count table for the `count` collection (irw#4135).
#       exposure_sec = 180: "Participants were given three minutes per items"
#       (paper, both the classic and the emotional prompts). item_family =
#       classic (brick, newspaper) or emotional (frustrating, self-esteem).
#       No zeros: a prompt with no score is missing in the deposit.
#   gouletpelletier_2025_dt_originality  the same four prompts, one row per judge
#       (`rater` 1, 2). Each judge gave "a single holistic rating of originality
#       to the entire set of responses" (snapshot scoring), 1 = not creative at
#       all to 4 = very creative. Both judges used half points on every prompt,
#       so 1.5, 2.5 and 3.5 are ratings, not averages over judges. Five ratings
#       of 0, all on the brick prompt, are off the published scale and dropped.
#   gouletpelletier_2025_iri             Interpersonal Reactivity Index, 28 items,
#       1-4. The deposit's Empathy_16 is an attention check ("Please select the
#       second choice"), not an IRI item: it ships as cov_attention_check (the
#       option chosen; 2 = passed). iri_1-iri_15 = Empathy_1-15 and
#       iri_16-iri_28 = Empathy_17-29. Reverse-keyed items are as answered.
#   gouletpelletier_2025_mistakes        Frost MPS concern over mistakes, 9 items,
#       1-5: com_1-com_9 = Doubts_1-9.
#   gouletpelletier_2025_doubts          Frost MPS doubts about actions, 4 items,
#       1-5: da_1-da_4 = Doubts_10-13. The deposit's README and its two composite
#       columns have these two names the wrong way round ("Doubts: average of
#       Doubts1-9"); the item wording and the paper (9 and 4 items) settle it.
#   gouletpelletier_2025_dt_emotions     23 emotion triads felt during the creative
#       tasks, 1-5: emotion_N = Emotions_During_DT_N.
#   gouletpelletier_2025_dt_strategies   how often each of 13 strategies was used,
#       strategy_N = Srategy_N (sic). Codes are the deposit's, 2 = never to
#       6 = very often; code 1 does not exist.
#   gouletpelletier_2025_dt_thoughts     8 statements about focus and feelings
#       during the tasks, 1-5: thought_N = Strategy_Focus_N.
#
# Covariates (the deposit's codes, value labels in the .sav): age, sex, gender,
#   language, cultural background, academic standing, program, family social
#   class, high-school and university grades (code 11 = no grade yet).
# Not shipped: Asso1/Asso2_Fluency (free association from "mountain" and "book",
#   one minute each: a different task, and 2 items is under the 3-item floor);
#   Srategy_14 ("Other", no text, answered by 93 people); every composite. The
#   SCOPE perfectionism items and the openness items are only in the deposit as
#   averages. Alcohol, cannabis and attentional-deficit questions are left out:
#   health information not needed to use these tables.

import os
import sys
from pathlib import Path

import pandas as pd
import pyreadstat
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "osf_94pb3"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://api.osf.io/v2/nodes/94pb3/files/osfstorage/"
FILE = "Dataset_Investigating the Negative Link.sav"
STEM = "gouletpelletier_2025_"
N = 282
EXPOSURE_SEC = 180
COVS = {
    "Age": "cov_age",
    "Sex": "cov_sex",
    "Gender": "cov_gender",
    "Language": "cov_language",
    "Culture": "cov_culture",
    "AcademicStanding": "cov_academic_standing",
    "Program": "cov_program",
    "SocialClass": "cov_social_class",
    "Grade_HighSchool": "cov_grade_highschool",
    "Grade_Uni": "cov_grade_university",
}
COV = list(COVS.values())
PROMPTS = {"Brick": "brick", "Journal": "newspaper",
           "Frustrate": "frustrating", "Esteem": "self_esteem"}
FAMILY = {"brick": "classic", "newspaper": "classic",
          "frustrating": "emotional", "self_esteem": "emotional"}
# table suffix: ({source column: item}, lowest code, highest code)
SCALES = {
    "iri": ({f"Empathy_{i}": f"iri_{i if i < 16 else i - 1}"
             for i in range(1, 30) if i != 16}, 1, 4),
    "mistakes": ({f"Doubts_{i}": f"com_{i}" for i in range(1, 10)}, 1, 5),
    "doubts": ({f"Doubts_{i}": f"da_{i - 9}" for i in range(10, 14)}, 1, 5),
    "dt_emotions": ({f"Emotions_During_DT_{i}": f"emotion_{i}" for i in range(1, 24)}, 1, 5),
    "dt_strategies": ({f"Srategy_{i}": f"strategy_{i}" for i in range(1, 14)}, 2, 6),
    "dt_thoughts": ({f"Strategy_Focus_{i}": f"thought_{i}" for i in range(1, 9)}, 1, 5),
}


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


def melt(d: pd.DataFrame, cols: dict, extra: tuple = ()) -> pd.DataFrame:
    t = d.melt(id_vars=["id"] + COV + list(extra), value_vars=list(cols),
               var_name="item", value_name="resp").dropna(subset=["resp"])
    t["item"] = t["item"].map(cols)
    assert t["item"].notna().all()
    return t


def whole(s: pd.Series) -> pd.Series:
    assert (s % 1 == 0).all()
    return s.astype(int)


def emit(name: str, t: pd.DataFrame, keys: list) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t = t.sort_values(keys).reset_index(drop=True)
    assert len(name) <= 40 and not t.duplicated(keys).any()
    assert t["id"].nunique() >= 100 and t["item"].nunique() >= 3
    fails = [(c.name, c.detail) for c in run_qc(t) if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:200]}")
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
          f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g}")


def main() -> None:
    d, _ = pyreadstat.read_sav(str(fetch()))
    assert d.shape == (N, 134) and d["ID"].is_unique and d["ID"].notna().all()
    # The deposit's two composites carry each other's names (see header).
    com = d[[f"Doubts_{i}" for i in range(1, 10)]].mean(axis=1)
    assert ((com - d["Doubts"]).abs().dropna() < 1e-9).all()

    d = d.rename(columns={"ID": "id", "Empathy_16": "cov_attention_check", **COVS})
    d["id"] = whole(d["id"])
    for c in COV + ["cov_attention_check"]:
        assert (d[c].dropna() % 1 == 0).all()
        d[c] = d[c].astype("Int64")

    # Fluency counts
    t = melt(d, {f"DT_{k}_Fluency": v for k, v in PROMPTS.items()})
    t["resp"] = whole(t["resp"])
    assert t["resp"].between(1, 40).all()
    t["exposure_sec"] = EXPOSURE_SEC
    t["item_family"] = t["item"].map(FAMILY)
    emit(STEM + "dt_fluency",
         t[["id", "item", "resp", "exposure_sec"] + COV + ["item_family"]], ["id", "item"])

    # Originality, one row per judge
    parts = []
    for j in (1, 2):
        p = melt(d, {f"DT_{k}_Origin_J{j}": v for k, v in PROMPTS.items()})
        p["rater"] = j
        parts.append(p)
    t = pd.concat(parts)
    zero = t["resp"] == 0
    assert zero.sum() == 5 and set(t.loc[zero, "item"]) == {"brick"}
    t = t[~zero].copy()
    assert t["resp"].between(1, 4).all() and (t["resp"] * 2 % 1 == 0).all()
    t["item_family"] = t["item"].map(FAMILY)
    emit(STEM + "dt_originality",
         t[["id", "item", "resp"] + COV + ["rater", "item_family"]], ["id", "item", "rater"])

    # Questionnaires
    for suffix, (cols, lo, hi) in SCALES.items():
        extra = ("cov_attention_check",) if suffix == "iri" else ()
        t = melt(d, cols, extra)
        t["resp"] = whole(t["resp"])
        assert t["resp"].between(lo, hi).all() and t["item"].nunique() == len(cols)
        emit(STEM + suffix, t[["id", "item", "resp"] + COV + list(extra)], ["id", "item"])


if __name__ == "__main__":
    main()
