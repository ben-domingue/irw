#!/usr/bin/env python3
# Source: OSF project "Psychometrics Chinese Highly Sensitive Child Scale",
#   https://osf.io/rgan7/ (file "PCHSCS_raw SPSS data .sav"; the deposit's
#   SPSS syntax "1. From raw to analyzed SPSS datasets.sps" documents the
#   reverse-item recodes and scale means applied AFTER this raw file).
# Paper: Liu D, van Dijk A, Lin S, Wang Z, Dekovic M, Dubas JS (2023).
#   Psychometric Properties of the Chinese Version of the Highly Sensitive
#   Child Scale Across Age Groups, Gender, Reporters, and Regions. Child
#   Indicators Research. https://doi.org/10.1007/s12187-023-10032-2
# License: CC BY 4.0 on the OSF node (OSF API, checked 2026-12-16).
#
# 2,925 Chinese schoolchildren, grades 3-9 (Study 1 = the whole file; the
#   deposit's study_2_ele/study_2_mid files are subsets of these same rows
#   with derived means, so they are not read). Tables (same id = same child):
#   liu_2023_hsc            HSC-12 child report, HSC1-12, 1-7
#   liu_2023_hsc_caregiver  HSC-12 caregiver report about the child,
#                           C_HSC1-12, 1-7 (493 children)
#   liu_2023_eatq           EATQ-R items (36 items, numbered as in the
#                           deposit, EATQ1..42), 1-5
#   liu_2023_bisbas         child BIS/BAS scales, BISBAS1-20, 1-4
#   liu_2023_big_five       Chinese Big Five inventory for children,
#                           BIGFIVE1-60, 1-5 (middle-school children only;
#                           the agreeableness/conscientiousness items were
#                           answered by a subset, ~357)
# Responses are RAW: the reverse-worded items (EATQ11, EATQ18, EATQ34,
#   BISBAS5, BISBAS7) are NOT recoded in this file -- the authors' syntax
#   recodes them afterwards. They ship as administered.
#
# id is row position (the deposit's ID is only unique within a classroom).
# Covariates: age (years, as deposited), gender (0 female, 1 male), grade
#   (3-9), father/mother education (1 no schooling ... 7 graduate). For the
#   caregiver table also which caregiver answered (1 dad, 2 mom, 3 other) and
#   the authors' two validity flags (time_valid: >= 2 s per item; control
#   item answered correctly), 1 = valid. NOT carried: classroom number,
#   within-classroom ID, region of data collection, school type (= grade
#   band), the caregiver's raw time and control-item answer, scale means.

import io
import sys
import tempfile
import urllib.request
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
URL = "https://osf.io/download/jhyr7/"
UA = {"User-Agent": "IRW-Finder/1.0"}

COVS = {"age": "cov_age", "gender": "cov_gender", "grade": "cov_grade",
        "father_education": "cov_father_education",
        "mother_education": "cov_mother_education"}
CG_COVS = {"which_caregiver": "cov_caregiver_reporter",
           "time_valid": "cov_caregiver_time_valid",
           "control_item_valid": "cov_caregiver_control_valid"}
EATQ = [1, 2, 3, 4, 6, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 21, 22, 23,
        24, 25, 27, 28, 29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 41, 42]
SCALES = {
    "liu_2023_hsc": ([f"HSC{i}" for i in range(1, 13)], range(1, 8), False),
    "liu_2023_hsc_caregiver": ([f"C_HSC{i}" for i in range(1, 13)], range(1, 8), True),
    "liu_2023_eatq": ([f"EATQ{i}" for i in EATQ], range(1, 6), False),
    "liu_2023_bisbas": ([f"BISBAS{i}" for i in range(1, 21)], range(1, 5), False),
    "liu_2023_big_five": ([f"BIGFIVE{i}" for i in range(1, 61)], range(1, 6), False),
}


def load(local=None):
    if not local:
        with urllib.request.urlopen(urllib.request.Request(URL, headers=UA)) as r:
            raw = r.read()
        tmp = tempfile.NamedTemporaryFile(suffix=".sav", delete=False)
        tmp.write(raw)
        tmp.close()
        local = tmp.name
    df, _ = pyreadstat.read_sav(local)
    return df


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
    df = load(*argv[:1]).reset_index(drop=True)
    df.insert(0, "id", df.index + 1)
    df = df.rename(columns={**COVS, **CG_COVS})
    for name, (items, codes, caregiver) in SCALES.items():
        covs = list(COVS.values()) + (list(CG_COVS.values()) if caregiver else [])
        long = df.melt(id_vars=["id"] + covs, value_vars=items,
                       var_name="item", value_name="resp")
        long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
        long = long.dropna(subset=["resp"])
        assert long["resp"].isin(list(codes)).all(), name
        for c in covs:
            if c != "cov_age":
                long[c] = long[c].astype("Int64")
        finish(name, long[["id", "item", "resp"] + covs], list(codes))


if __name__ == "__main__":
    convert(sys.argv[1:])
