#!/usr/bin/env python3
# Source: https://osf.io/95q3j/ ("Verbal Fluency Switching and Clustering in
#   Language Attrition", Kautto & Lehtinen, OSF, 2022).
# Licence: CC BY 4.0 (OSF node licence, checked 2026-12-23).
# Data: dataFIanon.csv and dataENanon.csv (one row per person and fluency task,
#   in Finnish and in English) and bgdataanon.csv (88 people: 38 Finnish-English
#   bilinguals and 50 controls).
# Sample: 88 people, under the general floor of 100 and within the 50-person
#   floor for count tables (datastandard.md; Ben, 2026-12-23).
#
# Count table for the `count` collection (irw#4079):
#
#   kautto_2022_fluency_segments  Verbal fluency scored in four consecutive
#       15-second segments. Finnish tasks, all 88 people: animals and the letters
#       K, A and P. English tasks, the 37 people with English data: animals and
#       the letters F, A and S. 32 items (fi_* and en_*). resp = words produced
#       in the segment (`X1_15s`, `X16_30s`, `X31_45s`, `X46_60s`).
#       exposure_sec = 15, from those column names.
#       item_family = the task: its four segments are one 60-second performance
#       and are not independent. The four segments sum to the file's
#       `total_score` in every row.
#
# Covariates: cov_group (biling / control), cov_age, cov_gender,
#   cov_education (`edu2`, low / high), cov_length_of_residence (`LOR`, years;
#   bilinguals only), cov_l1_use (`UseL1`, the authors' rating of first-language
#   use; bilinguals only).
# Not shipped: total_score (the sum of the segments), errors, and the cluster and
#   switch scores (derived from the word lists, which are not in the deposit).
# Item text: none. The items are task segments.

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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "osf_95q3j"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://api.osf.io/v2/nodes/95q3j/files/osfstorage/"
FILES = ("dataFIanon.csv", "dataENanon.csv", "bgdataanon.csv")
SEGMENTS = {"X1_15s": "s1", "X16_30s": "s2", "X31_45s": "s3", "X46_60s": "s4"}
SECONDS = 15
COVS = {"ATTCON": "cov_group", "age": "cov_age", "Gender": "cov_gender",
        "edu2": "cov_education", "LOR": "cov_length_of_residence", "UseL1": "cov_l1_use"}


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
    paths = fetch()
    bg = pd.read_csv(paths["bgdataanon.csv"], sep=None, engine="python")
    assert bg.shape[0] == 88 and bg["ID"].is_unique
    assert bg["ATTCON"].value_counts().to_dict() == {"control": 50, "biling": 38}
    cov = bg.rename(columns={"ID": "id", **COVS})[["id"] + list(COVS.values())]
    covs = list(COVS.values())

    parts = []
    for fname, lang, letters in (("dataFIanon.csv", "fi", {"K", "A", "P"}),
                                 ("dataENanon.csv", "en", {"F", "A", "S"})):
        e = pd.read_csv(paths[fname], sep=None, engine="python")
        assert set(e["taskLanguage"]) == {lang} and set(e["ID"]) == set(bg["ID"])
        assert set(e["category"]) == letters | {"animal"}
        assert not e.duplicated(["ID", "category"]).any()
        seg = list(SEGMENTS)
        given = e[seg].notna().all(axis=1)
        assert (e[seg].notna().any(axis=1) == given).all()
        e = e[given]
        assert (e[seg].sum(axis=1) == e["total_score"]).all()
        m = e.melt(id_vars=["ID", "category"], value_vars=seg, var_name="seg",
                   value_name="resp")
        m["item_family"] = lang + "_" + m["category"].map(
            lambda c: "animals" if c == "animal" else "letter_" + c.lower())
        m["item"] = m["item_family"] + "_" + m["seg"].map(SEGMENTS)
        parts.append(m)
    t = pd.concat(parts, ignore_index=True).rename(columns={"ID": "id"})
    assert (t["resp"] % 1 == 0).all() and (t["resp"] >= 0).all()
    t["resp"] = t["resp"].astype(int)
    t["exposure_sec"] = SECONDS
    t = t.merge(cov, on="id", how="left", validate="m:1")
    t = t[["id", "item", "resp", "exposure_sec"] + covs + ["item_family"]]
    assert t["id"].nunique() == 88 and t["item"].nunique() == 32
    assert len(t) == 88 * 16 + 37 * 16, len(t)
    emit({"kautto_2022_fluency_segments":
          t.sort_values(["id", "item"]).reset_index(drop=True)})


if __name__ == "__main__":
    main()
