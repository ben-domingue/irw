#!/usr/bin/env python3
# Source: https://osf.io/59jv2/ (data for Yang, Zhang, Sun & Hou 2024, "Automatic
#   assessment of divergent thinking in Chinese language with TransDis: A
#   transformer-based language model approach", Behavior Research Methods 56,
#   5798-5819, doi:10.3758/s13428-023-02313-z).
# Licence: CC0 1.0 (OSF node licence, checked 2026-12-23).
# Data: DATA/Study 1/s1_data_response_level.xlsx (one row per idea, 6,423 ideas
#   from 350 university students in China) and
#   s1_data_participant_level_agg.xlsx, sheet "external criteria" (Gender, Age).
#
# Count table for the `count` collection (irw#4079):
#
#   yang_2024_aut_fluency  Alternate Uses Task in Chinese, four objects: bedsheet,
#       chopsticks, slippers, toothbrush. resp = the number of ideas the person
#       gave for the object: the number of idea rows. The authors do not score
#       fluency, so this is a row count of the responses they released (6,423, the
#       paper's total); every person has at least one row for every object. Three
#       person-object pairs contain the same idea twice; the rows are counted as
#       they stand.
#       exposure_sec = 120, from the paper (Study 1 method: "four AUT items
#       (bedsheet, chopsticks, slippers, and toothbrush, 2 minutes per item)");
#       the deposit does not state it. Participants were told to think creatively,
#       with quality stressed over quantity.
#
# Covariates: cov_gender (f/m as stored), cov_age. The participant file lists
#   ages of 0 or 1 for five people; those are left empty. Participant 351 is in
#   the response file but not the participant file (which has a 133 the response
#   file lacks), so 351 has no covariates; the two are not assumed to be the same
#   person.
# Not shipped: originality and flexibility ratings and the model scores (rater
#   and derived data, not built here); Studies 2 and 3 (127 and 135 people, two
#   objects each: below the three-item floor).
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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "osf_59jv2"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://api.osf.io/v2/nodes/59jv2/files/osfstorage/"
FILES = ("s1_data_response_level.xlsx", "s1_data_participant_level_agg.xlsx")
ITEMS = {"床单": "aut_bedsheet", "筷子": "aut_chopsticks",
         "拖鞋": "aut_slippers", "牙刷": "aut_toothbrush"}
SECONDS = 120


def fetch() -> dict:
    """Download the two Study 1 files by name from the OSF node (cached)."""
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
    r = pd.read_excel(paths[FILES[0]])
    a = pd.read_excel(paths[FILES[1]], sheet_name="external criteria")
    assert len(r) == 6423 and r["ParticipantID"].nunique() == 350
    assert set(r["Item"]) == set(ITEMS) and r["Response"].notna().all()
    assert a["ParticipantID"].is_unique and set(a["Gender"]) == {"f", "m"}
    assert set(r["ParticipantID"]) - set(a["ParticipantID"]) == {351}

    cov = a.rename(columns={"ParticipantID": "id", "Gender": "cov_gender", "Age": "cov_age"})
    cov = cov[["id", "cov_gender", "cov_age"]].copy()
    bad_age = cov["cov_age"] < 16
    assert bad_age.sum() == 5 and set(cov.loc[bad_age, "cov_age"]) == {0, 1}
    cov.loc[bad_age, "cov_age"] = pd.NA
    assert (cov["cov_age"].dropna() % 1 == 0).all()
    cov["cov_age"] = cov["cov_age"].astype("Int64")

    t = r.groupby(["ParticipantID", "Item"]).size().rename("resp").reset_index()
    assert len(t) == 1400  # every person has ideas for all four objects
    t = t.rename(columns={"ParticipantID": "id"})
    t["item"] = t["Item"].map(ITEMS)
    t["exposure_sec"] = SECONDS
    t = t.merge(cov, on="id", how="left", validate="m:1")
    t = t[["id", "item", "resp", "exposure_sec", "cov_gender", "cov_age"]]
    assert t["resp"].between(1, 13).all()
    emit({"yang_2024_aut_fluency": t.sort_values(["id", "item"]).reset_index(drop=True)})


if __name__ == "__main__":
    main()
