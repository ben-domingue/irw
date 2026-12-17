#!/usr/bin/env python3
# Source: OSF project "French Adaptation of the Brief Irritability Test: Factor
#   Structure, Psychometric Properties and Relationship with Depressive
#   Symptoms", https://osf.io/vs8gr/ (file Open_Data_FrenchValidation.xlsx,
#   sheets "Data" and "Variables").
# Data DOI: 10.17605/OSF.IO/VS8GR
# Paper: Bellaert N, Blekic W, Kandana Arachchige K, Lefebvre L, Rossignol M
#   (2022). Psychologica Belgica, 62(1), 47-61. https://doi.org/10.5334/pb.1070
# License: CC BY-NC 4.0 on the OSF node (OSF API, checked 2026-12-16).
#
# Sample: all 538 French-speaking Belgian respondents in the deposit. The paper
#   analysed 413 after excluding 121 for non-native French, drug/alcohol
#   dependence, medical or psychiatric condition, plus 4 MAD outliers. Those
#   exclusions cannot be reproduced from the IRW tables, because the health
#   flag columns are NOT carried (see below).
#
# Instruments (one table each; item names are the deposit's):
#   bellaert_2022_bite        BITe (French "TCI"), 5 items, 1-6
#   bellaert_2022_bdi13       Beck Depression Inventory short form, 13 items, 0-3
#   bellaert_2022_swls        Satisfaction With Life Scale, 5 items, 1-7
#   bellaert_2022_cas         Clinical Anger Scale, 21 items, 0-3
#   bellaert_2022_neo_hostility NEO PI-R angry hostility facet (N2), 8 items, 1-5
#   bellaert_2022_ssq6_number SSQ-6 availability: number of support persons, 0-9
#                             (a self-reported count, which is a response)
#   bellaert_2022_ssq6_satisfaction SSQ-6 satisfaction, 6 items, 1-6
#   bellaert_2022_aq12        Buss-Perry Aggression Questionnaire short form,
#                             12 items; the deposit codes 1-5
# Every deposited *_total column equals the plain sum of its items, so any
#   reverse-keyed item (NEO PI-R N2 has some) is either already recoded in the
#   deposit or the totals ignore keying; items ship as deposited. Totals and the
#   AQ subscale sums are not carried.
#
# Covariates: gender (1 men, 2 women), age, education level (1-6), professional
#   status (INSEE category 1-9). NOT carried: Brain_injury,
#   Attentional_disorder, Psychiatric_disorder, Substance_dependence (health
#   information about identifiable-by-demographics respondents). Subject is id.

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
URL = "https://osf.io/download/mf9sc/"
UA = {"User-Agent": "IRW-Finder/1.0"}

COVS = {"Gender": "cov_gender", "Age": "cov_age",
        "Education_level": "cov_education", "Professional_status": "cov_professional_status"}
DROP = ["Brain_injury", "Attentional_disorder", "Psychiatric_disorder", "Substance_dependence"]

SCALES = {
    "bellaert_2022_bite": ([f"BITe_item{i}" for i in range(1, 6)], range(1, 7)),
    "bellaert_2022_bdi13": ([f"BDI{i}" for i in range(1, 14)], range(0, 4)),
    "bellaert_2022_swls": ([f"SWLS{i}" for i in range(1, 6)], range(1, 8)),
    "bellaert_2022_cas": ([f"CAS{i}" for i in range(1, 22)], range(0, 4)),
    "bellaert_2022_neo_hostility": ([f"NEOPIR{i}" for i in range(1, 9)], range(1, 6)),
    "bellaert_2022_ssq6_number": ([f"AvailabilitySSQ{i}" for i in range(1, 7)], range(0, 10)),
    "bellaert_2022_ssq6_satisfaction": ([f"SatisfactionSSQ{i}" for i in range(1, 7)], range(1, 7)),
    "bellaert_2022_aq12": ([f"AQ{i}" for i in range(1, 13)], range(1, 6)),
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
    df = df.drop(columns=DROP)
    assert df["Subject"].is_unique
    df = df.rename(columns={"Subject": "id", **COVS})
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
