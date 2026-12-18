#!/usr/bin/env python3
# Parent mobilization trial in 126 primary schools of Cuanza Sul, Angola: the researchers'
# Portuguese and mathematics tests, baseline 2015 (grades 3 and 4) and endline 2018
# (grades 3, 4 and 5). All multiple choice, 4 options (one item with 3).
# Tables: dimaro_2024_angola_portuguese, dimaro_2024_angola_math
#
# Source data: Di Maro, Leeffers, Serra & Vicente, "Replication Data for: Mobilizing Parents
#   at Home and at School: An Experiment on Primary Education in Angola", Harvard Dataverse,
#   https://doi.org/10.7910/DVN/RFYUGR. Licence: CC0 1.0 (checked on the Dataverse API
#   2026-12-18: no terms of use or access, no restricted file).
# Paper: Di Maro et al. (2024), Economic Development and Cultural Change 72(3), 1069-1116,
#   https://doi.org/10.1086/722616
# Built from: angola_pais_20261113.zip, national exams collection v1 by Santiago
#   Rivadeneira Quintero (irw#3498), rebuilt cell by cell from the raw files; the authors'
#   do-file reproduced.
#
# Design (one table per subject; 2015 and 2018 are different children and different tests):
#   id         test code x 100,000 + the package's id within its test, test code 1 = 2015
#              grade 3, 2 = 2015 grade 4, 3 = 2018 grade 3, 4 = 2018 grade 4, 5 = 2018 grade 5.
#              The deposit has no student identifier common to Portuguese and mathematics,
#              so ids never link across the two tables, nor across years.
#   item       y<year>_g<grade>_<source item>: every year-grade test is its own set of items.
#   resp       1 if the chosen option equals the key. Key: 2018 from the authors' scoring
#              do-file; 2015 recovered from the source's own item scores (exactly one option
#              scores per item). Four 2015 keys are questioned by the data (grade 3 maths P4
#              and P10, grade 4 maths P7, grade 4 Portuguese G2P1); kept as scored.
#   resp_raw   option chosen (1-4), 0 = blank; 2015 also 9 = invalid ("Invalido"), and one
#              stray 22 and one stray 11 in mathematics. All scored 0, as the authors do.
#   treat      1 = any of the three parent-mobilization arms, 0 = control.
#   cov_arm    control, information, meetings or combined (source treatment 0-3; labels from
#              the deposit's dofile_variables.do: "T1: Information", "T2 Meetings",
#              "T3: Combined").
#   cluster_id school, the unit of randomization (treat is constant within it). Empty, with
#              treat, for 196 student-tests coded school 999, which pools children of
#              different schools.
#   cov_year   2015 or 2018.  cov_grade  3, 4 or 5.
# Kept as in the source (see PACKAGE.md): 275 neighbour pairs on a class roll with the same
#   response vector; two pairs of class sheets in school 999 that look entered twice (at
#   most 49 student-tests); 5,936 student-tests on 164 class sheets where data entry coded
#   blanks as 5 (recoded to 0, as the authors did). No sex variable.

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
ZIP = os.path.join(PKG, "angola_pais_20261113.zip")
ZIP_SHA256 = "b32abe719b07092a8f5da2427b90b7e0ef29116511158243b632027b985d1b47"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "angola_pais/"
NAMES = {"por": "dimaro_2024_angola_portuguese", "mat": "dimaro_2024_angola_math"}
TEST_CODE = {("2015", "g03"): 1, ("2015", "g04"): 2,
             ("2018", "g03"): 3, ("2018", "g04"): 4, ("2018", "g05"): 5}
ARMS = {"0": "control", "1": "information", "2": "meetings", "3": "combined"}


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
    tables = {"por": [], "mat": []}
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        al = read_pkg(z, "extra/ao_pais_alumnos.csv", dtype=str)
        al["id"] = al["id"].astype(int)
        assert not al.duplicated(["test", "id"]).any()
        assert set(al.treatment.dropna()) == set(ARMS)
        assert (al[al.school_id != "999"].groupby("school_id").treatment.nunique() == 1).all()
        assert al[al.school_id == "999"].treatment.isna().all()
        assert al[al.school_id != "999"].treatment.notna().all()
        for test in man.test:
            _, _, year, grade, subj, _ = test.split("_")
            d = read_pkg(z, f"data/{test}.csv.gz", dtype={"opcion": str, "item": str})
            assert not d.duplicated(["id", "item"]).any() and d.opcion.notna().all()
            assert d.id.max() < 100_000
            d = d.merge(al[al.test == test][["id", "school_id", "treatment"]], on="id",
                        how="left", validate="many_to_one")
            assert d.school_id.notna().all()
            d["id"] = TEST_CODE[(year, grade)] * 100_000 + d["id"]
            d["item"] = f"y{year}_g{int(grade[1:])}_" + d["item"]
            d["year"], d["grade"] = int(year), int(grade[1:])
            tables[subj].append(d)
    for subj, name in NAMES.items():
        d = pd.concat(tables[subj], ignore_index=True)
        assert not d.duplicated(["id", "item"]).any()
        school = d.school_id.where(d.school_id != "999")
        out = pd.DataFrame({
            "id": d.id,
            "item": d.item,
            "resp": d.resp.astype(int),
            "resp_raw": d.opcion,
            "treat": d.treatment.map(lambda t: pd.NA if pd.isna(t) else int(t != "0")).astype("Int64"),
            "cluster_id": pd.to_numeric(school).astype("Int64"),
            "cov_arm": d.treatment.map(ARMS),
            "cov_year": d.year,
            "cov_grade": d.grade,
        }).sort_values(["id", "item"])
        os.makedirs(OUT_DIR, exist_ok=True)
        qc(out, name)
        out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
        print(name, len(out), "rows", out.id.nunique(), "student-tests", out.item.nunique(),
              "items", "treat NA:", out.treat.isna().sum())


if __name__ == "__main__":
    convert()
