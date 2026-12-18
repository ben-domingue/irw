#!/usr/bin/env python3
# Educator Incentives and Educational Triage, Uganda, 2016: grade 6 (P6) mathematics test of a
# randomized trial of teacher incentives in 299 rural public primary schools, baseline
# (March-April, 30 questions) and endline (October-December, 37 questions), on paper.
# Table: gilligan_2022_triage_math
#
# Source data: Gilligan, Karachiwalla, Kasirye, Lucas & Neal, replication package, J-PAL
#   collection, Harvard Dataverse, https://doi.org/10.7910/DVN/FJOL7N. Licence: CC0 1.0
#   (checked on the Dataverse API 2026-12-18: no terms of use or access, no restricted file).
# Paper: Gilligan et al. (2022), "Educator Incentives and Educational Triage in Rural
#   Primary Schools", Journal of Human Resources 57(1), 79-111,
#   https://doi.org/10.3368/jhr.57.1.1118-9871R2
# Built from: uganda_triage_20261113.zip, national exams collection v1 by Santiago
#   Rivadeneira Quintero (irw#3498), rebuilt cell by cell from the source Stata file.
#
# Design:
#   id         the source's pupil_id; the same id is the same pupil at both rounds.
#   wave       1 = baseline, 2 = endline.
#   item       bl_qNN / el_qNN, numbered as in form 1. The two rounds are different tests,
#              so items never link across waves.
#   resp       points, 0-2 as the source scores them. Partial credit (1) only at baseline,
#              in 604 cells of five questions; endline is 0 or 2.
#   cov_form   1 or 2: each round had two forms with the same questions in a different
#              order (aligned to form 1 by the package; the alignment reproduces the
#              authors' own aligned variables in every cell).
#   cov_female 1 = girl, 0 = boy (the authors' consolidated gender; missing for 1,175
#              endline pupils).
# Not included: treatment and school. They are in the deposit and join by pupil_id (= id).
# Missing answers (mostly whole booklet pages, 78 baseline and 170 endline pupils) have no
# row. 3 endline pupils recorded with both forms are left out by the package.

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
ZIP = os.path.join(PKG, "uganda_triage_20261113.zip")
ZIP_SHA256 = "4453a0d363e0a6f4b6ed7fd9be803c1c1c4a127f0a4e1a12afb1e21e46023716"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "uganda_triage/"
NAME = "gilligan_2022_triage_math"
WAVES = {"ug_triage1_2016_g06_mat_f1": (1, "bl_"), "ug_triage2_2016_g06_mat_f1": (2, "el_")}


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
    parts = []
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        assert set(man.test) == set(WAVES)
        for test, (wave, prefix) in WAVES.items():
            d = read_pkg(z, f"data/{test}.csv.gz", dtype={"opcion": str, "item": str})
            p = read_pkg(z, f"data/{test}_personas.csv", dtype={"sexo": str, "cuadernillo": str})
            assert not d.duplicated(["id", "item"]).any() and d.opcion.isna().all()
            assert set(p.cuadernillo) == {"1", "2"}
            d = d.merge(p[["id", "sexo", "cuadernillo"]], on="id", how="left",
                        validate="many_to_one")
            d["wave"] = wave
            d["item"] = prefix + d["item"]
            parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    out = pd.DataFrame({
        "id": d.id,
        "item": d.item,
        "resp": d.resp.astype(int),
        "wave": d.wave,
        "cov_form": d.cuadernillo.astype(int),
        "cov_female": d.sexo.map({"F": 1, "M": 0}).astype("Int64"),
    }).sort_values(["id", "wave", "item"])
    os.makedirs(OUT_DIR, exist_ok=True)
    qc(out, NAME)
    out.to_csv(os.path.join(OUT_DIR, NAME + ".csv"), index=False)
    print(NAME, len(out), "rows", out.id.nunique(), "pupils", out.item.nunique(), "items")


if __name__ == "__main__":
    convert()
