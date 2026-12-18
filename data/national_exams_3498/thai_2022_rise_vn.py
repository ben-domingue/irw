#!/usr/bin/env python3
# RISE Vietnam student tests, 2017-2021: literature (Vietnamese) and mathematics, a sample of
# 140 primary schools in 23 provinces, two primary cohorts followed from grade 2 to grade 4
# over six rounds, plus a lower secondary cohort (grade 7) in round 1. Not a national
# assessment (RISE programme; University of Minnesota and CAF-VASS).
# Tables: thai_2022_rise_vn_literature, thai_2022_rise_vn_math
#
# Source data: Thai, Giang (2022), RISE Vietnam test-score deposits, one per round, University
#   of Oxford / figshare, e.g. "Round 1 - Test scores", https://doi.org/10.25446/oxford.21632654
#   (rounds 2-6: oxford.21632663, .21636749, .21636752, .21636884, .21637232). Licence: CC BY
#   4.0 on every round's DataCite record (checked 2026-12-18). Cite each round used, link the
#   licence, and note the data were transformed (recoded, key recovered, four unscored items
#   and seven copied row pairs removed, cohort prefixed to the student id).
# Built from: rise_vietnam_20261113.zip, national exams collection v1 by Santiago
#   Rivadeneira Quintero (irw#3498), rebuilt cell by cell from the raw Stata files (twice).
#
# Design (one table per subject):
#   id         cohort x 1,000,000 + the source's studentid; the same id is the same student
#              across rounds (19 round 6 ids aligned with round 5 by the package).
#   wave       round, 1 = 2017, 2 and 3 = 2018, 4 = 2019, 5 = 2020, 6 = 2021.
#   item       r<round>_g<grade>_q<n>: every round-grade test is its own set of items. Some
#              tests look repeated (literature grade 2 in rounds 2 and 3, grade 4 in rounds 5
#              and 6, 28 common grade 4 maths items in 2020 and 2021 have identical keys), but
#              without booklets this is not confirmed, so they are not linked.
#   resp       1 if the chosen option equals the key. The key is recovered from the source's
#              scoring (the only option scored 1). Round 1 has right/wrong only.
#   resp_raw   option chosen, A-D; 88 = unclear or ambiguous mark, 99 = no answer (source
#              codes, scored 0). Empty in round 1 (no option in the source).
#   cov_grade  grade of the test (2, 3, 4, or 7 for the lower secondary cohort in round 1).
#   cov_female 1 = girl, 0 = boy; recorded in round 3 only.
# Caveats (see PACKAGE.md and claves_dudosas.csv): nine doubtful keys kept as the source
#   scored them (round 2 maths q16, q19, q21; round 4 grade 2 maths q5; round 4 grade 3 maths
#   q12, q20, q25, q28; round 5 grade 3 literature q2); 250 groups of identical option vectors
#   within a class and session (likely copying) kept; 212 student-tests mark one letter
#   throughout. Left out by the package: four 2020 maths items unscored in every row, four
#   secondary tests with no scoring and no key, and both rows of seven copied row pairs.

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
ZIP = os.path.join(PKG, "rise_vietnam_20261113.zip")
ZIP_SHA256 = "d01996e8ffdae3dbec894c10a4162bbae8d143e5af0f640dce45ba9954bedc43"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "rise_vietnam/"
NAMES = {"lit": "thai_2022_rise_vn_literature", "mat": "thai_2022_rise_vn_math"}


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
    sex = []
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        for test in man.test:
            _, rnd, _, grade, subj, _ = test.split("_")
            wave = int(rnd[-1])
            d = read_pkg(z, f"data/{test}.csv.gz", dtype={"opcion": str, "item": str})
            p = read_pkg(z, f"data/{test}_personas.csv", dtype={"sexo": str})
            assert not d.duplicated(["id", "item"]).any()
            if wave == 1:
                assert d.opcion.isna().all()
            else:
                assert d.opcion.notna().all()
                assert set(d.opcion) <= {"A", "B", "C", "D", "88", "99"}
                assert (d.loc[d.opcion.isin(["88", "99"]), "resp"] == 0).all()
            sex.append(p[["id", "sexo"]].dropna())
            d["wave"], d["grade"] = wave, int(grade[1:])
            d["item"] = f"r{wave}_g{int(grade[1:])}_" + d["item"]
            tables[subj].append(d)
    ## sex is recorded in round 3 only: one value per student
    sex = pd.concat(sex).drop_duplicates()
    assert sex.id.is_unique
    for subj, name in NAMES.items():
        d = pd.concat(tables[subj], ignore_index=True)
        assert not d.duplicated(["id", "item", "wave"]).any()
        d = d.merge(sex, on="id", how="left", validate="many_to_one")
        out = pd.DataFrame({
            "id": d.id,
            "item": d.item,
            "resp": d.resp.astype(int),
            "resp_raw": d.opcion,
            "wave": d.wave,
            "cov_grade": d.grade,
            "cov_female": d.sexo.map({"F": 1, "M": 0}).astype("Int64"),
        }).sort_values(["id", "wave", "item"])
        os.makedirs(OUT_DIR, exist_ok=True)
        qc(out, name)
        out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
        print(name, len(out), "rows", out.id.nunique(), "students", out.item.nunique(), "items")


if __name__ == "__main__":
    convert()
