#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.12574140 (data for Zielinska,
#   Organisciak, Dumas & Karwowski 2023, "Lost in translation? Not for large
#   language models: Automated divergent thinking scoring performance translates
#   to non-English contexts", Thinking Skills and Creativity 50, 101414,
#   doi:10.1016/j.tsc.2023.101414).
# Licence: CC BY 4.0 (Zenodo record, checked 2026-12-23).
# Data: the paper's Study 2, 404 Polish adults from an online panel.
#   Agnozja_uwazni_new.sav (one row per person) and Agnozja_USE1_new.sav,
#   Agnozja_USE2_new.sav, Agnozja_USE3_new.sav (one row per idea, with three
#   human judges' ratings).
#
# Count table for the `count` collection (irw#4079):
#
#   zielinska_2023_aut_fluency  Alternate Uses Task, three objects: brick (USE1,
#       "cegla"), can (USE2, "puszka") and string or rope (USE3, "sznurek").
#       resp = the number of ideas the person gave for the object that the authors
#       kept as adequate: idea rows with at least one judge's rating. The idea
#       files hold every response typed (they match the non-empty response slots
#       of the person file for all 404 people and all three objects); the authors
#       left "I don't know" variants and nonsense unrated, 4,974 rated ideas in
#       all, the paper's count for Study 2. A person with no adequate idea for an
#       object has resp = 0: everyone in the person file was given all three.
#       exposure_sec = 120, from the paper (section 2.1: "A 2-minute time limit
#       was set per each task in both studies"); the deposit does not state it.
#
# Covariates: cov_gender (female/male; `S1`, coded 1/2 in the codebook),
#   cov_age (`S2_1`), cov_education (`S3`, my translation of the five Polish
#   value labels podstawowe, gimnazjalne, zawodowe, srednie, wyzsze: primary,
#   lower secondary, vocational, secondary, higher), cov_condition (`WARUNEK`, A or B). The paper
#   says people were randomly assigned to a "be creative" or a "be fluent"
#   instruction; neither the paper nor the codebook says which letter is which,
#   so it ships as a labelled covariate, not as `treat`.
# Not shipped: the judges' ratings and the automated scores (rater data, not
#   built here); the questionnaire and reasoning items in the person file; the
#   paper's Study 1 (Prolific files: 194 people, one object).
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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "zenodo_12574140"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://zenodo.org/api/records/12574140"
PERSON = "Agnozja_uwazni_new.sav"
IDEAS = {"Agnozja_USE1_new.sav": "aut_brick", "Agnozja_USE2_new.sav": "aut_can",
         "Agnozja_USE3_new.sav": "aut_string"}
SECONDS = 120


def fetch() -> dict:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    want = {f: RAW_DIR / f for f in (PERSON, *IDEAS)}
    if not all(p.exists() for p in want.values()):
        rec = requests.get(API, headers=UA, timeout=120).json()
        for f in rec["files"]:
            if f["key"] in want and not want[f["key"]].exists():
                r = requests.get(f["links"]["self"], headers=UA, timeout=600)
                r.raise_for_status()
                want[f["key"]].write_bytes(r.content)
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
    p = pd.read_spss(paths[PERSON], convert_categoricals=False)
    assert p.shape[0] == 404 and p["ticket"].is_unique
    assert set(p["S1"]) == {1, 2} and set(p["WARUNEK"]) == {1, 2}
    age = pd.to_numeric(p["S2_1"])  # stored as text
    assert set(p["S3"]) <= {1, 2, 3, 4, 5} and age.between(18, 60).all()
    cov = pd.DataFrame({
        "id": p["ticket"],
        "cov_gender": p["S1"].map({1: "female", 2: "male"}),
        "cov_age": age.astype(int),
        "cov_education": p["S3"].map({1: "primary", 2: "lower secondary", 3: "vocational",
                                      4: "secondary", 5: "higher"}),
        "cov_condition": p["WARUNEK"].map({1: "A", 2: "B"}),
    })
    covs = [c for c in cov.columns if c != "id"]

    parts, rated_total = [], 0
    for k, (fname, item) in enumerate(IDEAS.items(), start=1):
        d = pd.read_spss(paths[fname], convert_categoricals=False)
        assert set(d["ticket"]) <= set(p["ticket"])
        # every typed response is a row: the rows match the person file's slots
        slots = p[[f"USE{k}_{j}_1" for j in range(1, 26)]].apply(
            lambda c: c.fillna("").astype(str).str.strip().ne("")).sum(axis=1)
        slots.index = p["ticket"]
        rows = d.groupby("ticket").size().reindex(p["ticket"]).fillna(0)
        assert (slots == rows).all()
        rated = d[d[["mk", "il", "az"]].notna().any(axis=1)]
        rated_total += len(rated)
        n = rated.groupby("ticket").size().reindex(p["ticket"]).fillna(0).astype(int)
        parts.append(pd.DataFrame({"id": n.index, "item": item, "resp": n.to_numpy()}))
    assert rated_total == 4974, rated_total

    t = pd.concat(parts, ignore_index=True)
    t["exposure_sec"] = SECONDS
    t = t.merge(cov, on="id", how="left", validate="m:1")
    t = t[["id", "item", "resp", "exposure_sec"] + covs]
    assert len(t) == 1212 and t["resp"].between(0, 25).all()
    emit({"zielinska_2023_aut_fluency": t.sort_values(["id", "item"]).reset_index(drop=True)})


if __name__ == "__main__":
    main()
