#!/usr/bin/env python3
# Source: Loenneker et al. (2025). Math4Speed: A freely available measure of
#   arithmetic fluency. Canadian Journal of Experimental Psychology, 79(2), 212-220.
# DOI: 10.1037/cep0000347
# Data: https://osf.io/ze8gh/, component https://osf.io/54wfq/, file
#   Math4Speed_dat_all_results_per_item.txt
# License: CC BY 4.0 (OSF licence on the component, checked 2026-12-26)
#
# Count tables for the `count` collection (irw#4135):
#
#   loenneker_2025_math4speed  Problems solved correctly in each of the four
#       Math4Speed subtests. exposure_sec = 120 and exposure_n = 50 (manuscript,
#       version 3 on the OSF page: 50 problems per operation, 2 min per subtest).
#       Six countries. wave = test occasion; the second was about a week later in
#       Belgium and 6 months later in Spain.
#   loenneker_2025_ttr         Problems solved correctly in the five subtests of
#       the Tempo Test Rekenen (De Vos, 1992), Belgian sample. exposure_n = 45.
#       exposure_sec = 40: the authors shortened it from the usual minute.
#
# The subtest scores equal a recount of the correct answers in the file's 200
#   item columns, for every person (asserted below).
# Repeated sample: all 437 rows labelled study = "Yao" are the "de_Smedt" rows
#   again (same ids, occasions and scores). The Yao copy is dropped.
# id = the file's ID, with the study name in front where it lacks one: the Spanish and Greek samples both use 101-202.
# Dropped: 11 people with zero on all four subtests, whom the authors exclude
#   as not having completed any item. A zero on one or two subtests is kept.
# Kept: the 41 Belgian participants with a self-reported learning disorder, whom
#   the paper excludes; cov_dyscalculia, cov_dyslexia and cov_adhd mark them.
# The authors report that the Greek scores (102 people) are higher and much less
#   variable than elsewhere, without an explanation, and leave them out of their
#   validity analyses. They are kept here; cov_country identifies them.
# Two Polish participants of different age and gender (RL2_E1_P_001, RL2_E1_P_039)
#   gave the same answers to all 200 problems. Both are kept.
# Not shipped: the item-level answers, LPS, AMAS, FrenchKit, spelling and IQ.
# Item text: none. The items are subtests.

import os
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "loenneker_2025_arithmetic_fluency"
UA = {"User-Agent": "irw-pipeline/1.0"}


def fetch(url: str, name: str) -> Path:
    """Download a file once and return its path."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / name
    if not path.exists():
        r = requests.get(url, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def emit(name: str, t: pd.DataFrame, keys: list) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert len(name) <= 40 and not t.duplicated(keys).any()
    assert t["id"].nunique() >= 50 and t["item"].nunique() >= 3  # count-table floor
    assert t["resp"].notna().all() and (t["resp"] >= 0).all()
    t = t.sort_values(keys).reset_index(drop=True)
    fails = [(c.name, c.detail) for c in run_qc(t) if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:160]}")
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
          f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g}")


URL = "https://osf.io/download/vyh6z/"
M4S = {"add_sum_score": "addition", "sub_sum_score": "subtraction",
       "mult_sum_score": "multiplication", "div_sum_score": "division"}
TTR = {"TTR_Add": "addition", "TTR_Sub": "subtraction", "TTR_Mult": "multiplication",
       "TTR_Div": "division", "TTR_Mix": "mixed"}
COUNTRY = {"B": "Belgium", "E": "England", "G": "Germany", "P": "Poland"}
OPS = {"plus": lambda x, y: x + y, "minus": lambda x, y: x - y,
       "times": lambda x, y: x * y, "by": lambda x, y: x / y}
COVS = ["cov_age", "cov_gender", "cov_country", "cov_study",
        "cov_dyscalculia", "cov_dyslexia", "cov_adhd"]


def load() -> pd.DataFrame:
    d = pd.read_csv(fetch(URL, "math4speed.txt"), sep="\t", encoding="latin1",
                    low_memory=False)
    assert len(d) == 1709
    key, scores = ["ID", "Time"], list(M4S) + list(TTR)
    yao = d[d["study"] == "Yao"].set_index(key)[scores].astype(str).sort_index()
    bel = d[d["study"] == "de_Smedt"].set_index(key)[scores].astype(str).sort_index()
    assert len(yao) == 437 and yao.equals(bel)
    d = d[d["study"] != "Yao"].copy()
    assert not d.duplicated(["study", "ID", "Time"]).any()

    for (op, f), score in zip(OPS.items(), M4S):
        right = 0
        cols = [m for m in (re.match(rf"[asmd](\d+){op}(\d+)$", c) for c in d) if m]
        assert len(cols) == 50
        for m in cols:
            answer = f(int(m[1]), int(m[2]))
            right = right + (pd.to_numeric(d[m[0]], errors="coerce") == answer)
        assert (right == d[score]).all(), op

    none = (d[list(M4S)] == 0).all(axis=1)
    assert none.sum() == 11
    d = d[~none].copy()
    d["id"] = [i if i.startswith(s + "_") else f"{s}_{i}"
               for s, i in zip(d["study"], d["ID"].astype(str))]
    d["wave"] = d["Time"].astype(int)
    d["cov_age"] = pd.to_numeric(d["Age"], errors="coerce").round(1)
    d["cov_gender"] = d["Gender"]
    d["cov_country"] = d["nation"].replace(COUNTRY)
    d["cov_study"] = d["study"]
    for new, old in {"cov_dyscalculia": "Dyscalculia", "cov_dyslexia": "Dyslexia",
                     "cov_adhd": "ADHD_ADD"}.items():
        d[new] = pd.to_numeric(d[old], errors="coerce").astype("Int64")  # "#NV" = missing
    # a person's covariates, where one occasion lacks them
    d[COVS] = d.groupby("id")[COVS].transform("first")
    return d


def long(d, items, seconds, n, covs, front) -> pd.DataFrame:
    t = d.melt(id_vars=["id", "wave", *covs], value_vars=list(items),
               var_name="col", value_name="resp")
    t["item"] = t["col"].map(items)
    t["resp"] = pd.to_numeric(t["resp"]).astype(int)
    t["exposure_sec"], t["exposure_n"] = seconds, n
    return t[[*front, "exposure_sec", "exposure_n", *covs]]


def main() -> None:
    d = load()
    emit("loenneker_2025_math4speed",
         long(d, M4S, 120, 50, COVS, ["id", "item", "resp", "wave"]),
         ["id", "wave", "item"])
    b = d[(d["study"] == "de_Smedt") & (d["wave"] == 1)]
    b = b[pd.to_numeric(b["TTR_Add"], errors="coerce").notna()]
    covs = [c for c in COVS if c not in ("cov_country", "cov_study")]
    emit("loenneker_2025_ttr", long(b, TTR, 40, 45, covs, ["id", "item", "resp"]),
         ["id", "item"])


if __name__ == "__main__":
    main()
