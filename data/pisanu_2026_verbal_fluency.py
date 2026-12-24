#!/usr/bin/env python3
# Source: https://osf.io/d54up/ ("Verbal Fluency across the Lifespan: The Role of
#   Cognitive Reserve and Expression Suppression in the first 10-seconds
#   performance", Pisanu, Monachesi, Lucia, Fornaro & Rumiati, OSF, 2026).
# Licence: CC0 1.0 (OSF node licence, checked 2026-12-23).
# Data: dataset.xlsx, long format: one row per person and fluency category, 85
#   Italian-speaking adults (a younger and an older group) x 48 categories.
# Sample: 82 people, under the general floor of 100 and within the 50-person
#   floor for count tables (datastandard.md; Ben, 2026-12-23).
#
# Count table for the `count` collection (irw#4079):
#
#   pisanu_2026_verbal_fluency  48 verbal fluency categories per person: 16
#       letters (phon_*), 16 semantic categories (sem_*) and 16 emotion words
#       (emo_*, e.g. words associated with "rabbia"). resp = `acc`, the number of
#       accepted words; the README calls the scores "accuracy for each fluency
#       type". `tot`, the total words produced, is never below it and is not
#       shipped.
#       NO exposure column. The deposit's title speaks of the first 10 seconds of
#       performance, but neither the README nor the file says how long each
#       category ran or whether `acc` covers only those 10 seconds, and no paper
#       was found. Add exposure_sec when that is confirmed.
#
# People 36, 39 and 113 are dropped: the README says they "were found not to
#   meet the inclusion criteria" and were excluded from the analyses.
# Two semantic categories appear under two labels, each label used by a disjoint
#   set of people: ALBERI / TIPI DI ALBERI (trees) and QUOTIDIANI / NOMI DI
#   QUOTIDIANI (newspapers). Each pair is one item here (sem_alberi,
#   sem_quotidiani).
# trial_number = `trials`, the position of the category in the person's session.
# itemcov_valence = `emo_cond` (pos / neg) for the emotion categories, empty
#   otherwise.
# Covariates: cov_age_group (YA younger adults, EL older adults), cov_sex (F/M),
#   cov_age, cov_education_years (`edu`).
# Not shipped: Vocabulary, digit span, MoCA, Cognitive Reserve Index and ERQ
#   scores (test totals and scale scores).
# Item text: none. The items are category prompts.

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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "osf_d54up"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://api.osf.io/v2/nodes/d54up/files/osfstorage/"
FILES = ("dataset.xlsx",)
EXCLUDED = {36, 39, 113}
SAME = {"TIPI DI ALBERI": "ALBERI", "NOMI DI QUOTIDIANI": "QUOTIDIANI"}
PREFIX = {"phonemic": "phon", "semantic": "sem", "emotion": "emo"}


def fetch() -> dict:
    """Download the source files by name from the OSF node (cached)."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    want = {f: RAW_DIR / f for f in FILES}
    if not all(p.exists() for p in want.values()):
        j = requests.get(API, headers=UA, timeout=120).json()
        for f in j["data"]:
            name = f["attributes"]["name"]
            if name in want and not want[name].exists():
                r = requests.get(f["links"]["download"], headers=UA, timeout=300)
                r.raise_for_status()
                want[name].write_bytes(r.content)
    assert all(p.exists() for p in want.values()), want
    return want


def emit(tables: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        assert len(name) <= 40 and not t.duplicated(["id", "item"]).any()
        assert t["id"].nunique() >= 50  # count-table floor, datastandard.md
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
    d = pd.read_excel(fetch()["dataset.xlsx"])
    assert d.shape[0] == 4078 and d["sub"].nunique() == 85 and EXCLUDED <= set(d["sub"])
    assert not d.duplicated(["sub", "category"]).any()
    assert set(d["task"]) == set(PREFIX) and (d["acc"] <= d["tot"]).all()
    assert d[["acc", "tot", "trials"]].notna().all().all()
    for a, b in SAME.items():  # the two labels are never used for the same person
        assert not set(d.loc[d["category"] == a, "sub"]) & set(d.loc[d["category"] == b, "sub"])
    assert (d.groupby("sub")[["sex", "age", "edu", "group"]].nunique() == 1).all().all()

    d = d[~d["sub"].isin(EXCLUDED)].copy()
    cat = d["category"].replace(SAME).str.lower().str.replace("'", "", regex=False)
    d["item"] = d["task"].map(PREFIX) + "_" + cat.str.replace(" ", "_", regex=False)
    assert d["item"].nunique() == 48 and d.groupby("item")["task"].nunique().max() == 1
    assert (d["acc"] % 1 == 0).all() and (d["acc"] >= 0).all()
    assert set(d["emo_cond"].dropna()) == {"pos", "neg"}
    assert (d["emo_cond"].notna() == (d["task"] == "emotion")).all()
    t = pd.DataFrame({
        "id": d["sub"].astype(int),
        "item": d["item"],
        "resp": d["acc"].astype(int),
        "cov_age_group": d["group"],
        "cov_sex": d["sex"],
        "cov_age": d["age"].astype(int),
        "cov_education_years": d["edu"],
        "itemcov_valence": d["emo_cond"],
        "trial_number": d["trials"].astype(int),
    })
    assert t["id"].nunique() == 82 and len(t) == 3934, (t["id"].nunique(), len(t))
    emit({"pisanu_2026_verbal_fluency": t.sort_values(["id", "item"]).reset_index(drop=True)})


if __name__ == "__main__":
    main()
