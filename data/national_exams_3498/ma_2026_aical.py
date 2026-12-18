#!/usr/bin/env python3
# AI-CAL randomized trial, rural primary schools in Sichuan, China, 2021: grade 4, 5 and 6
# mathematics, baseline (March 2021) and endline (June 2021).
# Tables: ma_2026_aical_math_g4, ma_2026_aical_math_g5, ma_2026_aical_math_g6
#
# Source data: Ma, Yue (2026), "Replication Data for: Putting AI to the Test: Evidence from
#   a Large-Scale RCT in Rural China", Harvard Dataverse, V1,
#   https://doi.org/10.7910/DVN/GLCY7E, file analysis_deidentified.dta. Licence: CC0 1.0
#   (checked on the Dataverse API 2026-12-18: no terms of use or access, no restricted file).
#   The AEA registry entry (AEARCTR-0007888) says no public data, but predates the deposit.
# Paper: Ma, Feng, Fairlie, Liu, Loyalka, Rozelle & Zhang (2026), Economics of Education
#   Review, https://doi.org/10.1016/j.econedurev.2026.102850
# Built from: china_ai_rct_20261115.zip, national exams collection v1 by Santiago
#   Rivadeneira Quintero (irw#3498), which was rebuilt cell by cell from the .dta.
#
# Design (one table per grade; each grade took its own test, at both rounds):
#   wave       1 = baseline, 2 = endline. Same id = same student.
#   item       bl_qNN / el_qNN. Baseline and endline are different tests (35 and 47 items),
#              so items never link across waves. The grade 4 endline q01-q35 are the grade 5
#              baseline, and the grade 5 endline q01-q35 the grade 6 baseline (35 of 35 keys
#              identical, in order), but they sit in different tables and are not linked.
#              Endline grade 5 q39 is left out (two thirds marked several options; the
#              authors do not score it).
#   resp       1 if the chosen option equals the key. The key is the source's own: exactly
#              one letter scores 1 at each grade and position. No key is published.
#   resp_raw   option chosen (a-e), as the source has it; multiple marks (e.g. "b,c"),
#              stray codes and "otro" kept as they are, all scored 0. Blank = empty, scored
#              0 (the source does not separate omitted from not reached).
#   treat      1 = either computer-assisted-learning arm (adaptive AI-CAL or regular CAL),
#              0 = control. Empty for the 119 students with no arm in the source (75
#              joined after randomization, 44 mismatched follow-up records).
#   cov_arm    ai_cal, cal_regular or control (source arm, 1 / 2 / 0).
#   cluster_id class, the unit of randomization (315 classes; treat is constant within it).
#   block_id   randomization stratum (52).
#   cov_female 1 = female, 0 = male.
# Caveats (see PACKAGE.md): 8 item-tests have a key the data dispute (clearest: baseline
#   grade 6 q35); 34 groups of identical option vectors (70 student-tests), likely copying,
#   are kept. 102 wholly blank student-tests were left out by the package.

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
ZIP = os.path.join(PKG, "china_ai_rct_20261115.zip")
ZIP_SHA256 = "83c8cef3b54304fc7a352d25115104b919531e4a2d75dd895fd826c8e1498ec7"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "china_ai_rct/"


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
        grp = read_pkg(z, "extra/cn_aical_grupo.csv", dtype=str)
        tables = {}
        for test in man.test:
            _, rnd, _, grade, _, _ = test.split("_")
            d = read_pkg(z, f"data/{test}.csv.gz", dtype={"opcion": str, "item": str})
            p = read_pkg(z, f"data/{test}_personas.csv", dtype={"sexo": str})
            assert not d.duplicated(["id", "item"]).any()
            d["wave"] = {"aicalbl": 1, "aicalel": 2}[rnd]
            d["item"] = {"aicalbl": "bl_", "aicalel": "el_"}[rnd] + d["item"]
            d = d.merge(p[["id", "sexo"]], on="id", how="left", validate="many_to_one")
            tables.setdefault(grade, []).append(d)
    grp["id"] = grp["id"].astype(int)
    assert grp.id.is_unique
    assert (grp.dropna(subset=["grupo"]).groupby("clase").grupo.nunique() == 1).all()
    g = grp[["id", "grupo", "clase", "estrato"]]
    for grade, parts in sorted(tables.items()):
        name = f"ma_2026_aical_math_g{int(grade[1:])}"
        d = pd.concat(parts, ignore_index=True)
        d = d.merge(g, on="id", how="left", validate="many_to_one")
        assert not d.duplicated(["id", "item", "wave"]).any()
        out = pd.DataFrame({
            "id": d.id,
            "item": d.item,
            "resp": d.resp.astype(int),
            "resp_raw": d.opcion,
            "wave": d.wave,
            "treat": d.grupo.map({"ai_cal": 1, "cal_regular": 1, "control": 0}).astype("Int64"),
            "cluster_id": pd.to_numeric(d.clase).astype("Int64"),
            "block_id": pd.to_numeric(d.estrato).astype("Int64"),
            "cov_arm": d.grupo,
            "cov_female": d.sexo.map({"F": 1, "M": 0}).astype("Int64"),
        }).sort_values(["id", "wave", "item"])
        os.makedirs(OUT_DIR, exist_ok=True)
        qc(out, name)
        out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
        print(name, len(out), "rows", out.id.nunique(), "students", out.item.nunique(), "items",
              "treat NA:", out.treat.isna().sum())


if __name__ == "__main__":
    convert()
