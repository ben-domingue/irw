#!/usr/bin/env python3
# RISE Tanzania RCT, 2019-2021: the one-to-one oral student assessment of a randomized trial
# of school inspections (Whole School Visits) in 397 public primary schools in six regions
# of Tanzania. Four rounds, level P1-P4 tests, four subjects. Not a national assessment.
# Tables: tate_2023_rise_tz_kiswahili, tate_2023_rise_tz_english, tate_2023_rise_tz_math,
#         tate_2023_rise_tz_other_subjects
#
# Source data: Tate, Whitney (2023), "RISE Tanzania RCT Data", University of Oxford, Dataset,
#   https://doi.org/10.25446/oxford.21737873.v1, file Tz_RISE_RCT_Data_AllRounds.zip.
#   Licence: CC BY 4.0 (figshare API and DataCite record, checked 2026-12-18; no other terms
#   in the API metadata). Cite the dataset, link the licence, and note the data were recoded.
# Trial: Cilliers & Habyarimana (RISE Tanzania team); the 6,991 baseline students match
#   their 2021 working paper.
# Built from: rise_tanzania_20261113.zip, national exams collection v1 by Santiago
#   Rivadeneira Quintero (irw#3498), rebuilt cell by cell from the four Stata files.
#
# Design (one table per subject; the source's subject codes kis, eng, his, oth):
#   id         the source's StudentID; the same id is the same student across rounds.
#   wave       1 = baseline 2019, 2 = midline 2020 (the 2019 tests, students a grade up),
#              3 = endline Nov 2020 - Apr 2021, 4 = endline follow-up, 200 schools, late 2021.
#   item       r<wave>_<source column>. The source reuses column names for different
#              questions across rounds, so items never link across waves; within a round
#              the column name already carries the test level (e.g. kissyl2_1, kissyl3_1).
#   resp       as the enumerator recorded it: managed the item 1 / not 0; sentence and
#              story reading rated 0-3, dictation 0-2.
#   resp_raw   3 where the enumerator marked "Did not attempt" (scored 0, as the source
#              does), empty otherwise. It mostly closes a subtask or the test, goes to weaker
#              students and varies a lot by enumerator (0% to 32%); worth a sensitivity run
#              without those rows.
#   cov_level  test level taken, 1-4 (P1-P4).
#   cov_female 1 = girl, 0 = boy, as recorded in each round (86 students change sex
#              between baseline and midline).
# Items not presented (the test skips items depending on earlier answers in a subtask)
# have no row. English is tested at levels 3-4 only. Treatment and school are not in the
# package; they are in the deposit. Item labels (cut at 80 characters by the source) are in
# the package's preguntas_etiquetas.csv.

import hashlib
import os
import sys
import zipfile

import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO_ROOT)
from irw_validate._checks import run_qc  # noqa: E402


def qc(df, name):
    """Refuse to write a table that fails any validator check; print the warnings."""
    checks = run_qc(df)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    for c in checks:
        if c.status == "warn":
            print(f"  [qc warn] {name} {c.name}: {c.detail[:160]}")


PKG = os.environ.get(
    "IRW_NATEXAMS_DIR",
    os.path.expanduser("~/Dropbox/projects/irw/oneoff/national-exams-3498/raw"))
ZIP = os.path.join(PKG, "rise_tanzania_20261113.zip")
ZIP_SHA256 = "bdfe58cdecacc2ba03f90f9137e82576fd06114014e982028c1082230ba01b5f"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "rise_tanzania/"
NAMES = {"kis": "tate_2023_rise_tz_kiswahili", "eng": "tate_2023_rise_tz_english",
         "his": "tate_2023_rise_tz_math", "oth": "tate_2023_rise_tz_other_subjects"}


def read_pkg(z, name, **kw):
    with z.open(ROOT + name) as fh:
        return pd.read_csv(fh, compression="gzip" if name.endswith(".gz") else None, **kw)


def check_sums(z):
    for line in filter(None, z.read(ROOT + "SHA256SUMS").decode().split("\n")):
        h, f = line.split(maxsplit=1)
        f = f.lstrip("*")
        assert hashlib.sha256(z.read(ROOT + f)).hexdigest() == h, f"checksum fails: {f}"


def convert():
    with open(ZIP, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == ZIP_SHA256, "not the reviewed package"
    tables = {s: [] for s in NAMES}
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        for test in man.test:
            _, rnd, _, level, subj, _ = test.split("_")
            wave = int(rnd[-1])
            d = read_pkg(z, f"data/{test}.csv.gz", dtype={"opcion": str, "item": str})
            p = read_pkg(z, f"data/{test}_personas.csv", dtype={"sexo": str})
            assert not d.duplicated(["id", "item"]).any()
            assert set(d.opcion.dropna()) <= {"3"} and (d.loc[d.opcion == "3", "resp"] == 0).all()
            d = d.merge(p[["id", "sexo"]], on="id", how="left", validate="many_to_one")
            d["wave"], d["level"] = wave, int(level[1:])
            d["item"] = f"r{wave}_" + d["item"]
            tables[subj].append(d)
    for subj, name in NAMES.items():
        d = pd.concat(tables[subj], ignore_index=True)
        ## a student takes one level per round and subject
        assert not d.duplicated(["id", "item", "wave"]).any()
        assert (d.groupby(["id", "wave"])["level"].nunique() == 1).all()
        out = pd.DataFrame({
            "id": d.id,
            "item": d.item,
            "resp": d.resp.astype(int),
            "resp_raw": d.opcion,
            "wave": d.wave,
            "cov_level": d.level,
            "cov_female": d.sexo.map({"F": 1, "M": 0}).astype("Int64"),
        }).sort_values(["id", "wave", "item"])
        os.makedirs(OUT_DIR, exist_ok=True)
        qc(out, name)
        out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
        print(name, len(out), "rows", out.id.nunique(), "students", out.item.nunique(), "items")


if __name__ == "__main__":
    convert()
