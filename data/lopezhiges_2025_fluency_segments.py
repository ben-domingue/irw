#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.17077488 ("Verbal fluency with high
#   executive load for early dementia risk detection", Lopez-Higes, Zenodo, 2025;
#   the same files are at https://osf.io/tbrgm/).
# Licence: CC BY 4.0 (Zenodo record, checked 2026-12-23).
# Data: "Data_file_Verbal Fluency tasks variying in executive load.sav", one row
#   per person: 92 older adults in three groups (cognitively healthy, subjective
#   cognitive decline, mild cognitive impairment).
# Sample: 92 people, under the general floor of 100 and within the 50-person
#   floor for count tables (datastandard.md; Ben, 2026-12-23).
#
# Count table for the `count` collection (irw#4079):
#
#   lopezhiges_2025_fluency_segments  Six verbal fluency tasks, each scored in
#       three consecutive 30-second segments (18 items): letter A, letter S,
#       animals, clothes, alternating between words beginning with M and fruits,
#       and body parts that do not contain the letter R. resp = words produced in
#       the segment.
#       exposure_sec = 30, from the variable labels of the file itself
#       ("segment: 0 - 30 sec", "31 - 60 sec.", "61 - 90 sec").
#       item_family = the task: the three segments of a task are one 90-second
#       performance and are not independent.
#
# Covariates: cov_group (control / SCD / MCI, from the value labels of
#   `Grupo_diagnostico`), cov_sex (man / woman, from the value labels of `Sexo`),
#   cov_age (`Idade`), cov_education_years.
# Not shipped: the MEAN* and *_TOT columns and the interval totals (sums and
#   means of the 18 counts); MoCA, Stroop, STAI, GDS, EMQ and IADL scores (test
#   totals); the memory-test trials (TEM evocation 1-5, AVLT trials 1 and 5),
#   left for a later pass; medical history and medication.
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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "zenodo_17077488"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://zenodo.org/api/records/17077488"
FILE = "Data_file_Verbal Fluency tasks variying in executive load.sav"
SECONDS = 30
TASKS = {"VF_A": "letter_a", "VF_S": "letter_s", "SVF_animales": "animals",
         "SVF_prendas_vestir": "clothes", "VF_alterna_MyFruta": "alternating_m_fruit",
         "VF_restricción_partescuerpo_sinR": "body_parts_no_r"}
SEGMENTS = {"0a30": "s1", "31a60": "s2", "61a90": "s3"}
GROUP = {1: "control", 2: "SCD", 3: "MCI"}
SEX = {1: "man", 2: "woman"}


def fetch() -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / "fluency_executive_load.sav"
    if not path.exists():
        rec = requests.get(API, headers=UA, timeout=120).json()
        url = next(f["links"]["self"] for f in rec["files"] if f["key"] == FILE)
        r = requests.get(url, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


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
    b = pd.read_spss(fetch(), convert_categoricals=False)
    assert b.shape[0] == 92 and b["Código_participante"].is_unique
    assert set(b["Grupo_diagnóstico"]) == set(GROUP) and set(b["Sexo"]) == set(SEX)
    cols = {f"{src}_{seg}": (task, f"vf_{task}_{tag}")
            for src, task in TASKS.items() for seg, tag in SEGMENTS.items()}
    assert set(cols) <= set(b.columns) and b[list(cols)].notna().all().all()
    cov = pd.DataFrame({
        "id": b["Código_participante"],
        "cov_group": b["Grupo_diagnóstico"].map(GROUP),
        "cov_sex": b["Sexo"].map(SEX),
        "cov_age": b["Idade"].astype(int),
        "cov_education_years": b["nº_años_escolaridad"].astype(int),
    })
    covs = [c for c in cov.columns if c != "id"]
    t = b.rename(columns={"Código_participante": "id"}).melt(
        id_vars="id", value_vars=list(cols), var_name="src", value_name="resp")
    assert (t["resp"] % 1 == 0).all() and t["resp"].between(0, 13).all()
    t["resp"] = t["resp"].astype(int)
    t["item"] = t["src"].map(lambda c: cols[c][1])
    t["item_family"] = t["src"].map(lambda c: cols[c][0])
    t["exposure_sec"] = SECONDS
    t = t.merge(cov, on="id", how="left", validate="m:1")
    t = t[["id", "item", "resp", "exposure_sec"] + covs + ["item_family"]]
    assert len(t) == 92 * 18
    emit({"lopezhiges_2025_fluency_segments":
          t.sort_values(["id", "item"]).reset_index(drop=True)})


if __name__ == "__main__":
    main()
