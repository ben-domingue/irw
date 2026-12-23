#!/usr/bin/env python3
# Source: https://zenodo.org/records/24653444
# DOI: 10.5281/zenodo.24653444 (data, version 2; version 1 is 10.5281/zenodo.23732937)
#   Casas AJ (2026). Escala de Ansiedad Matematica para Preuniversitarios [Data set]. Zenodo.
#   (No article located, 2026-12-22.)
# License: CC BY 4.0 (Zenodo record)
# Data: EAMP_datos_2.csv, 484 pre-university students (ages 17-19) in six schools. Version 2 removes seven repeat
#   submissions that version 1 held (491 rows) and leaves their ids absent. Two tables: AM_01-AM_20, the author's
#   mathematics anxiety scale for pre-university students (EAMP), 1-5; AE_1-AE_5, mathematics self-efficacy, 1-4.
#   `item` is the source column name. Some AM items are worded in the non-anxious direction (item correlations
#   run from -.04 up); responses ship as stored.
# Covariates: school (anonymised C1-C6), school type, gender, age, expected grade (1-10), final course grade.
#   Not carried: AG_1-AG_2 (two general-anxiety items, fewer than three), the three scale means, teacher and class
#   codes, and the columns describing the written evaluation.
# Screens: 2 straightliners (one answering 2 throughout, one 3); no repeated answer rows over the 25 items.
# PII: none; 7 text columns examined, all anonymised codes or closed categories.
# Item text: not shipped -- the deposit holds codes only.
import io
import json
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://zenodo.org/api/records/24653444/files/EAMP_datos_2.csv/content"
N_ROWS = 484
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 2
ID_COL = "id"
BLOCKS = {"casas_2026_math_anxiety": [f"AM_{i:02d}" for i in range(1, 21)],
          "casas_2026_math_self_efficacy": [f"AE_{i}" for i in range(1, 6)]}
PERMITTED = {"casas_2026_math_anxiety": [1, 2, 3, 4, 5], "casas_2026_math_self_efficacy": [1, 2, 3, 4]}
RECODE = {}
COVS = {"centro": ("cov_school", None),
        "tipo_centro": ("cov_school_type", {"media_general": "general_secondary",
                                            "tecnico_profesional": "technical_vocational"}),
        "genero": ("cov_gender", {"femenino": "female", "masculino": "male", "no_binario": "non_binary"}),
        "edad": ("cov_age", None),
        "expectativa": ("cov_expected_grade", None),
        "cal_final": ("cov_final_grade", None)}
DERIVED = {}
NOT_CARRIED = {"AG_1": "general anxiety item (two items only)", "AG_2": "general anxiety item (two items only)",
               "ans_mat": "scale mean", "autoeficacia": "scale mean", "ans_general": "scale mean",
               "docente": "teacher code", "grupo": "class code", "cal_evaluacion": "grade on the last written test",
               "eval_semana": "week of the written test", "eval_peso": "weight of the written test",
               "eval_tarea_directa": "test content flag", "eval_tarea_conceptual": "test content flag",
               "eval_tarea_aplicada": "test content flag", "eval_tarea_pasos": "test content flag"}


def load():
    return pd.read_csv(io.BytesIO(get(URL)))




WAVE_COL = None


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    # whole-row duplicates over the item columns; every one was examined (see header)
    dups = int(num.duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("repeated answer rows", dups)
    straight = int((num.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any(), "missing ids"
        assert not d.duplicated([ID_COL] + ([WAVE_COL] if WAVE_COL else [])).any(), "duplicate ids"
        d["id"] = d[ID_COL].astype(int)
    else:
        d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        if mapping is None:
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(mapping)
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
        covs.append(cov)
    if WAVE_COL:
        d["wave"] = d[WAVE_COL].astype(int)
        covs = ["wave"] + covs
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, WAVE_COL, "id", "wave"} | set(covs) | set(DERIVED)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert len(items) >= 3, (name, "fewer than three items")
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        if name in RECODE:
            t["resp"] = t["resp"].map(RECODE[name])
            assert t["resp"].notna().all(), (name, "unmapped response")
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
