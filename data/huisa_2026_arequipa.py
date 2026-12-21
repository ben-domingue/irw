#!/usr/bin/env python3
# Source: https://zenodo.org/records/25203841
# DOI: 10.5281/zenodo.25203841
# Data: base_actividad_fisica_autoestima_Arequipa_2026.csv (424 rows x 46
#   columns) with its data dictionary LEEME.md, same deposit.
# License: CC BY 4.0 (Zenodo record metadata and LEEME.md).
# Huisa Choque, M. A., & Quispe Asto, H. (2026). Base de datos: actividad
#   fisica y autoestima en estudiantes de secundaria de dos instituciones
#   educativas publicas de Arequipa, Peru. Undergraduate thesis data,
#   Universidad Nacional de San Agustin de Arequipa; paper-and-pencil
#   questionnaires, 19-30 October 2026, grades 2-5 of secondary school.
#
# Found by the repos monthly of 2026-12-16 (BATCH_LOG 2026-12-16g), `good`.
#
# TWO OUTPUT TABLES, both from the same 424 students:
#   huisa_2026_rosenberg          ros_01..ros_10, 1-4, AS ANSWERED. The file
#     also carries ros_01r..ros_10r with items 2, 5, 8, 9 and 10 reversed
#     (LEEME.md); those are a transformation of the same answers and are not
#     shipped. Verified: 5 - ros_k equals ros_kr on exactly the five listed
#     items and the reversed sum equals ros_total_10 on every row. Rosenberg
#     Self-Esteem Scale in the Peruvian version of Sanchez-Villena et al. (2021).
#   huisa_2026_physical_activity  af_01..af_11, the physical-activity
#     questionnaire of Gomez-Campos et al. (2012). These are ITEM SCORES
#     already converted with the 2016 scoring key (LEEME.md: "ya convertido
#     con la clave"), not the raw option chosen: ordinal, minimum 1, maximum
#     3-5 by item. Verified: the eleven scores sum to af_total on every row.
# Totals, dimension scores and level categories (af_tipo..nivel_af,
#   ros_total_*, nivel_autoestima) are derived and not shipped.
#
# id: `codigo` is the booklet code (IE1-001..IE2-263), unique on every row,
#   kept as id. Covariates: institucion, grado, edad, sexo, deporte_extra.
#
# Integrity: no duplicate rows (excluding codigo); 75 repeated Rosenberg answer
#   patterns over 424 students on a 4-point, 10-item scale (most often all
#   4s with the reversed items at 1), which is ordinary for adolescents.
#   Rosenberg alpha 0.82 after reversal; reversed items correlate negatively
#   with forward ones, item 8 weakly as is usual for Spanish versions.
#
# Item text: NOT SHIPPED. Both levels checked: a plain CSV has no variable or
#   value labels, and LEEME.md documents codes and ranges but no wording. The
#   Rosenberg wording is in Sanchez-Villena et al. (2021); the physical-activity
#   wording in Gomez-Campos et al. (2012), An Fac med 73(4):307-313,
#   10.15381/anales.v73i4.1029.
#
# PII: no names, document numbers, birth dates or contact data (LEEME.md, and
#   checked: the only string columns are codigo, institucion, sexo,
#   deporte_extra, nivel_af and nivel_autoestima).

import os
import sys

import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = os.path.join(REPO_ROOT, "automated_finding", "irw_output")
RAW = os.environ.get("HUISA_RAW",
                     "base_actividad_fisica_autoestima_Arequipa_2026.csv")

ROS = [f"ros_{i:02d}" for i in range(1, 11)]
AF = [f"af_{i:02d}" for i in range(1, 12)]
REV = [2, 5, 8, 9, 10]
COVS = {"institucion": "cov_school", "grado": "cov_grade", "edad": "cov_age",
        "sexo": "cov_sex", "deporte_extra": "cov_extracurricular_sport"}
DERIVED = ([f"{c}r" for c in ROS] + ["af_tipo", "af_frec", "af_dur", "af_int",
           "af_total", "nivel_af", "ros_total_10", "ros_total_09",
           "nivel_autoestima"])


def main():
    d = pd.read_csv(RAW)
    assert d.shape == (424, 46), d.shape
    assert d["codigo"].is_unique
    strings = [c for c in d.columns if pd.api.types.is_string_dtype(d[c])]
    print(f"PII screen: {len(strings)} string column(s): {strings}")
    assert set(strings) == {"codigo", "institucion", "sexo", "deporte_extra",
                            "nivel_af", "nivel_autoestima"}
    accounted = {"codigo"} | set(COVS) | set(ROS) | set(AF) | set(DERIVED)
    assert accounted == set(d.columns), set(d.columns) ^ accounted

    for i in range(1, 11):
        r = 5 - d[f"ros_{i:02d}"] if i in REV else d[f"ros_{i:02d}"]
        assert (r == d[f"ros_{i:02d}r"]).all(), i
    assert (d[[f"{c}r" for c in ROS]].sum(axis=1) == d["ros_total_10"]).all()
    assert (d[AF].sum(axis=1) == d["af_total"]).all()

    base = d.rename(columns={"codigo": "id", **COVS})
    covs = list(COVS.values())
    for table, items, lo, hi in [("huisa_2026_rosenberg", ROS, 1, 4),
                                 ("huisa_2026_physical_activity", AF, 1, 5)]:
        out = base.melt(id_vars=["id"] + covs, value_vars=items,
                        var_name="item", value_name="resp")
        out = out.dropna(subset=["resp"])
        out["resp"] = out["resp"].astype(int)
        assert out["resp"].between(lo, hi).all()
        out = out[["id", "item", "resp"] + covs]
        res = run_qc(out, permitted_values=list(range(lo, hi + 1)))
        print(table, out.shape, out["id"].nunique(), "ids")
        for c in res:
            if c.status != "pass":
                print("  QC", c.status, c.name, c.detail)
        assert not [c for c in res if c.status == "fail"]
        out.to_csv(os.path.join(OUT_DIR, f"{table}.csv"), index=False)


if __name__ == "__main__":
    main()
