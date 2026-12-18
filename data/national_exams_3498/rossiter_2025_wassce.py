#!/usr/bin/env python3
# Real items from Ghana's West African Senior School Certificate Examination (WASSCE, WAEC),
# 2011-2019, reassembled into hybrid booklets and given in a low-stakes research
# administration to Form 3 (grade 12) students in public senior high schools of the Western,
# Central and Greater Accra regions, 18-19 December 2019. Not the official exam.
# Tables: rossiter_2025_wassce_english, rossiter_2025_wassce_math
#
# Source data: Rossiter, Abreh, Ali & Sandefur, "Replication Data for: The High Stakes of Bad
#   Exams", Harvard Dataverse, https://doi.org/10.7910/DVN/VM5BOQ. Licence: CC0 1.0 (checked
#   on the Dataverse API 2026-12-18: no terms of use or access, no restricted file). No item
#   text is in the deposit or here.
# Paper: Rossiter, Abreh, Ali & Sandefur (2025), "The High Stakes of Bad Exams", Journal of
#   Human Resources 60(6), 2008-2037, https://doi.org/10.3368/jhr.0621-11739R1
# Built from: ghana_wassce_20261113.zip, national exams collection v1 by Santiago
#   Rivadeneira Quintero (irw#3498), rebuilt cell by cell from the raw Stata files.
#
# Design:
#   id         row of the source file. The source person id (pid) repeats for some different
#              students, and English and mathematics sheets cannot be linked to one student,
#              so ids do not link across the two tables.
#   item       the source code obj_<year>_<position>: the WASSCE year and the position in that
#              year's multiple-choice paper (English "SC3021 Part A, Lexis and Structure";
#              mathematics "SC4021", objective part). It links an item across booklets.
#              Mathematics obj_2020_1 to obj_2020_30 are TIMSS items, not WASSCE ("2020" is
#              not a year); which TIMSS cycle and grade is unknown.
#   resp       1 if the chosen option equals the authors' published key.
#   resp_raw   option chosen, 1-4 (A-D); 99 = the TIMSS omitted code (blank or double mark),
#              scored 0 as in the source. Not-reached items (blanks after the last answer)
#              have no row.
#   cov_booklet  booklet taken (English 18 booklets of 60 items; mathematics 30 booklets of
#              32, 30 WASSCE + 2 TIMSS). Booklets are linked by common items, spiralled
#              across students; no item is in every booklet.
# Left out by the package: 9 mathematics items with a stem error introduced when the item
#   bank was built (unscored by the source, omitted in the paper), and the constructed-
#   response part of mathematics. No sex variable.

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
ZIP = os.path.join(PKG, "ghana_wassce_20261113.zip")
ZIP_SHA256 = "402137ba431bb650f32679c5f3dd14f4fb14290223f20426c1e3f5d240d44af4"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "ghana_wassce/"
NAMES = {"gh_wasscehib_2019_g12_eng_f1": "rossiter_2025_wassce_english",
         "gh_wasscehib_2019_g12_mat_f1": "rossiter_2025_wassce_math"}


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
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        assert set(man.test) == set(NAMES)
        for test, name in NAMES.items():
            d = read_pkg(z, f"data/{test}.csv.gz", dtype={"opcion": str, "item": str})
            p = read_pkg(z, f"data/{test}_personas.csv", dtype={"cuadernillo": str})
            assert not d.duplicated(["id", "item"]).any() and d.opcion.notna().all()
            assert set(d.opcion) <= {"1", "2", "3", "4", "99"}
            assert (d.loc[d.opcion == "99", "resp"] == 0).all()
            assert p.cuadernillo.notna().all()
            d = d.merge(p[["id", "cuadernillo"]], on="id", how="left", validate="many_to_one")
            out = pd.DataFrame({
                "id": d.id,
                "item": d.item,
                "resp": d.resp.astype(int),
                "resp_raw": d.opcion,
                "cov_booklet": d.cuadernillo,
            }).sort_values(["id", "item"])
            os.makedirs(OUT_DIR, exist_ok=True)
            qc(out, name)
            out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
            print(name, len(out), "rows", out.id.nunique(), "students", out.item.nunique(), "items")


if __name__ == "__main__":
    convert()
