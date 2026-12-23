#!/usr/bin/env python3
# Source: https://osf.io/a9qnc/ ("Analysis of a Divergent Thinking Dataset",
#   Forthmann & Myszkowski, 2024; the data set of the Journal of Intelligence
#   special issue of the same name).
# Licence: CC BY 4.0 (OSF node licence, checked 2026-12-23).
# Data: "Rating data/creative_quality_ratings.csv" (one row per idea, 4,763 ideas
#   from 202 people, with the authors' `fluency` per person and object) and
#   "Person-level covariates/covariates.csv" (202 people).
# The same deposit already feeds forthmann-2024-cleverness_ratings and
#   forthmann-2024-creative_quality (data/forthmann-2024.py), which hold rater
#   judgements. `id` here is the same subject_id, so the tables link.
#
# Count tables for the `count` collection (irw#4079): resp is the number of
# things a person produced in a task.
#
#   forthmann_2024_aut_fluency     Alternate Uses Task, three objects (paperclip,
#       garbage bag, rope). resp = number of ideas the person gave for the object:
#       the deposit's own `fluency` score. It equals the number of idea rows in
#       602 of the 604 person-object pairs and is one higher in two (1947LAJU166
#       garbage bag 7 vs 6 rows, 2102ESDE164 paperclip 16 vs 15); the authors'
#       score ships as given.
#       exposure_sec = 150. The deposit does not state the time limit; it is from
#       a published analysis of this data set, Journal of Intelligence special
#       issue, PMC12653488, section 2.2: "Participants had 2.5 min to work on the
#       tasks". A person-object pair with no idea rows has no row here (one person
#       for garbage bag, one for rope): the files cannot say whether that is zero
#       ideas or a task not taken.
#   forthmann_2024_verbal_fluency  Four verbal fluency tasks: words beginning with
#       F, words beginning with S, supermarket items, animals. resp = number of
#       words. NO exposure column: neither the deposit nor an open paper states
#       the time limit, and datastandard.md forbids filling in the usual one. Add
#       exposure_sec when the limit is confirmed with the authors.
#
# Covariates: cov_age, cov_sex (1/2 as stored; the csv carries no value labels),
#   cov_typing_speed (`ts`; the authors' typing-speed measure, a covariate in
#   Forthmann et al. 2017, doi:10.1080/10400419.2017.1360059).
# Not shipped: aggression, submission.r, conventionalism, rwa (scale means of a
#   right-wing authoritarianism questionnaire, composites) and vf.flu (the mean of
#   the four verbal fluency counts).
# Item text: none. The items are task prompts named by their object or category.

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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "osf_a9qnc"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://api.osf.io/v2/nodes/a9qnc/files/osfstorage/"
FILES = ("creative_quality_ratings.csv", "covariates.csv")
AUT = {"paperclip": "aut_paperclip", "garbagebag": "aut_garbage_bag", "rope": "aut_rope"}
AUT_SECONDS = 150
VF = {"flu.letterf": "vf_letter_f", "flu.letters": "vf_letter_s",
      "flu.super": "vf_supermarket", "flu.animals": "vf_animals"}
COVS = {"age": "cov_age", "sex": "cov_sex", "ts": "cov_typing_speed"}


def fetch() -> dict:
    """Download the two source files by name from the OSF node (cached)."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    want = {f: RAW_DIR / f for f in FILES}
    if all(p.exists() for p in want.values()):
        return want

    def walk(url):
        while url:
            j = requests.get(url, headers=UA, timeout=120).json()
            for f in j["data"]:
                a = f["attributes"]
                if a["kind"] == "folder":
                    walk(f["relationships"]["files"]["links"]["related"]["href"])
                elif a["name"] in want and not want[a["name"]].exists():
                    r = requests.get(f["links"]["download"], headers=UA, timeout=300)
                    r.raise_for_status()
                    want[a["name"]].write_bytes(r.content)
            url = j["links"].get("next")

    walk(API)
    assert all(p.exists() for p in want.values()), want
    return want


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
    paths = fetch()
    cq = pd.read_csv(paths["creative_quality_ratings.csv"], encoding="latin-1")
    cov = pd.read_csv(paths["covariates.csv"], encoding="latin-1")
    assert cq.shape[0] == 4763 and cov.shape[0] == 202 and cov["subject_id"].is_unique
    assert set(cq["subject_id"]) == set(cov["subject_id"])
    assert set(cq["obj_engl"]) == set(AUT), sorted(set(cq["obj_engl"]))
    cov = cov.rename(columns={"subject_id": "id", **COVS})
    covs = list(COVS.values())
    for c in ("cov_age", "cov_sex"):
        assert (cov[c].dropna() % 1 == 0).all()
        cov[c] = cov[c].astype("Int64")
    assert set(cov["cov_sex"].dropna()) == {1, 2}

    # Alternate Uses fluency: the authors' `fluency` is constant within a person
    # and object. It is the idea-row count in all but two pairs, where it is one
    # higher (see the header).
    g = cq.groupby(["subject_id", "obj_engl"])
    assert (g["fluency"].nunique() == 1).all()
    aut = g["fluency"].first().rename("resp").reset_index()
    gap = aut["resp"].to_numpy() - g.size().to_numpy()
    assert sorted(gap[gap != 0]) == [1, 1], sorted(gap[gap != 0])
    aut = aut.rename(columns={"subject_id": "id"})
    aut["item"] = aut["obj_engl"].map(AUT)
    aut["resp"] = aut["resp"].astype(int)
    aut["exposure_sec"] = AUT_SECONDS
    aut = aut.merge(cov[["id"] + covs], on="id", how="left", validate="m:1")
    aut = aut[["id", "item", "resp", "exposure_sec"] + covs]
    assert len(aut) == 604 and aut["resp"].between(1, 23).all()

    # Verbal fluency: four counts per person, straight from the covariates file.
    vf = cov.melt(id_vars=["id"] + covs, value_vars=list(VF), var_name="item",
                  value_name="resp").dropna(subset=["resp"])
    assert (vf["resp"] % 1 == 0).all() and (vf["resp"] >= 0).all()
    vf["resp"] = vf["resp"].astype(int)
    vf["item"] = vf["item"].map(VF)
    vf = vf[["id", "item", "resp"] + covs]
    assert len(vf) == 798

    emit({
        "forthmann_2024_aut_fluency":
            aut.sort_values(["id", "item"]).reset_index(drop=True),
        "forthmann_2024_verbal_fluency":
            vf.sort_values(["id", "item"]).reset_index(drop=True),
    })


if __name__ == "__main__":
    main()
