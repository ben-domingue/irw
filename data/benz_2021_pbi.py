#!/usr/bin/env python3
# Source: OSF project "COALA - Psychometric Characteristics of a German
#   Translation of the Parental Bonding Instrument (PBI)", https://osf.io/4396u/
#   (file "Results: Data, Tables, and Figures/COALA_Datensatz_rekodiert.xlsx").
# Data DOI: 10.17605/OSF.IO/4396U
# Paper: Benz A, Kloker L, Kuhlmann T, Meier M, Unternaehrer E, Bentele U,
#   Dimitroff S, Denk B (2021). Psychometrische Kennwerte einer deutschen
#   Uebersetzung des Parental Bonding Instrument (PBI-dt). PPmP -
#   Psychotherapie Psychosomatik Medizinische Psychologie.
#   https://doi.org/10.1055/a-1503-5328
# License: CC BY 4.0 on the OSF node (OSF API, checked 2026-12-16).
#
# Online survey, 791 German-speaking adults. Tables:
#   benz_2021_pbi_mother  PBI-dt, 25 items about the mother (pbi_m_1..25), 0-3
#   benz_2021_pbi_father  PBI-dt, 25 items about the father (pbi_f_1..25), 0-3
#   benz_2021_ctq_sf      Childhood Trauma Questionnaire short form, 28 items
#                         (ctq_1..28) incl. the 3 minimisation/denial items, 1-5
# Same id = same person across the three tables (the deposit's ID).
#
# KEYING: the file is the authors' RECODED data set ("rekodiert"). Every
#   reverse-keyed PBI item (care 2,4,14,16,18,24; overprotection
#   3,7,15,21,22,25) and every positively worded CTQ neglect item correlates
#   positively (r = .37-.78) with the unreversed items of its own subscale, so
#   reverse-keyed items arrive ALREADY FLIPPED. They ship as deposited
#   (IRW does not re-recode), and the dictionary row says so.
#   The deposit's 0/1 ctq_10_value / ctq_16_value / ctq_22_value are the
#   minimisation dichotomies derived from ctq_10/16/22 (value 1 iff item = 5)
#   and are not carried. exploratory_m/f_1-2 (two items per parent), happy
#   (single item) are not built (below the 3-item floor).
#
# Covariates: age, sex (deposit codes 0/1/2; 1 is the 647-person majority the
#   paper reports as women; the codebook is not deposited, so codes ship raw).
#   NOT carried: citizenship/ethnicity/language and their free text, height,
#   weight, family structure, who the person grew up with, marital status,
#   attachment figure, ages at parental separation/death/divorce, mental-health
#   status, education, student/work status, income, survey duration,
#   recruitment source and every *_text column.

import io
import sys
import urllib.request
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
URL = "https://osf.io/download/h29ck/"
UA = {"User-Agent": "IRW-Finder/1.0"}

COVS = {"age": "cov_age", "sex": "cov_sex"}
SCALES = {
    "benz_2021_pbi_mother": ([f"pbi_m_{i}" for i in range(1, 26)], range(0, 4)),
    "benz_2021_pbi_father": ([f"pbi_f_{i}" for i in range(1, 26)], range(0, 4)),
    "benz_2021_ctq_sf": ([f"ctq_{i}" for i in range(1, 29)], range(1, 6)),
}


def load(local=None):
    if local:
        raw = Path(local).read_bytes()
    else:
        with urllib.request.urlopen(urllib.request.Request(URL, headers=UA)) as r:
            raw = r.read()
    return pd.read_excel(io.BytesIO(raw), sheet_name="Data")


def finish(name, t, pv):
    t = t.sort_values(["id", "item"]).reset_index(drop=True)
    assert not t.duplicated(["id", "item"]).any(), name
    assert t["id"].nunique() >= 100, name
    checks = run_qc(t, permitted_values=pv)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(t, label=name, profile="upload",
                                         context={"permitted_values": pv})
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.findings:
        print(f"    [{f.severity}] {name} {f.check}: {f.message}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
          f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g}")


def convert(argv):
    df = load(*argv[:1])
    assert df["ID"].is_unique
    df = df.rename(columns={"ID": "id", **COVS})
    covs = list(COVS.values())
    for name, (items, codes) in SCALES.items():
        long = df.melt(id_vars=["id"] + covs, value_vars=items,
                       var_name="item", value_name="resp")
        long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
        long = long.dropna(subset=["resp"])
        assert long["resp"].isin(list(codes)).all(), name
        finish(name, long[["id", "item", "resp"] + covs], list(codes))


if __name__ == "__main__":
    convert(sys.argv[1:])
