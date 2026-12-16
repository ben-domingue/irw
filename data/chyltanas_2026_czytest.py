#!/usr/bin/env python3
# Source: https://osf.io/dsxg4/
# DOI: 10.1007/s10936-026-10335-9 (paper); 10.17605/OSF.IO/DSXG4 (data)
#   Chyl-Tanas K, Szczerbinski M, Wierzba M, Sitek M, Tanas L, Pokropek A (2026). Assessment of Reading
#   Comprehension in Adults: The Development of the Test. Journal of Psycholinguistic Research, 56(1), 6.
# License: CC BY 4.0 (OSF project licence, resolved via api.osf.io/v2/licenses/563c1cf88c5e4a3877f9e96a)
# Data: CZYTEST_replication_package/data/final_wide_numeric.csv, one row per respondent; 413 Polish adults aged 19-65
#   (main study, December 2023), 393 unproctored online and 20 proctored. CZYTEST: 41 functional-reading items on 12
#   everyday texts (vignettes), each scored 1 correct / 0 wrong (R_<vignette>_<n>), with time on item in ms
#   (T_<vignette>_<n>). One table, 2PL-calibrated as unidimensional in the paper.
# Items: named with the instrument's own item codes from CZYTEST-items.pdf (Yoga_0 ... Petition_40): the data column
#   R_<polish vignette>_<n> maps to <English vignette>_<n>, using the vignette translation in the deposit README and
#   in CZYTEST_replication.R (n is the item's position in the test, 0-40, and is unique on its own).
# Missing: 97 skipped responses (empty in R_, and T_ empty on exactly the same cells) are dropped. The paper scores a
#   skip as wrong; one generic missing code, so no resp_miss.
# Sample: all 413 respondents are shipped. The paper analyses 400 after excluding 13 rapid guessers (response-time
#   effort <= .96 under a 10% normative threshold, computed on mice-imputed times); that exclusion is an analysis
#   choice and needs the imputation to reproduce, so it is left to users, who have rt per item.
# item_family: the vignette (12 texts, 3-4 items each); the paper's bifactor appendix treats them as testlets.
# rt: T_ / 1000 (seconds). One cell has a negative time (-4088 ms, Course_21): its rt is left empty, the response
#   kept. Long times (24 cells over 10 minutes, max 48 min) are kept: the test is unproctored and untimed.
# Covariates: age (years), sex, education (6 levels), place of residence (4 sizes), administration
#   (proctored/unproctored, from Group). Codings from the deposit README.
# Not carried: rid, scode, X, index (platform/row identifiers; id is the row index); met_1_year (birth year, redundant
#   with age); free-text occupation and school fields (met_8, met_9, met_10: employer and school names appear); the
#   rest of the background questionnaire, the word, non-word and lexical-decision tasks, and derived scores.
# PII: none structural. met_9_studies_what holds 5 named schools/employers in free text -- not carried.
# Item text: shipped (CZYTEST-items.pdf in the deposit: Polish stem and options per item, item codes given there).
import io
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
URL = "https://osf.io/download/q4tcx/"  # final_wide_numeric.csv
NAME = "chyltanas_2026_czytest"
N_ROWS = 413
N_SKIPPED = 97
N_NEG_RT = 1  # one negative time on item (-4088 ms, Course_21): rt left empty, response kept
VIGNETTE = {"joga": "Yoga", "basen": "Swimming", "deklaracja": "Declaration", "winda": "Elevator",
            "jogurt": "Yoghurt", "rak": "Cancer", "kurs": "Course", "budzet": "Budget", "recykling": "Recycling",
            "pracazdalna": "Remotework", "opryski": "Spraying", "petycja": "Petition"}
COVS = {"age": ("cov_age", None),
        "met_0_sex": ("cov_sex", {0: "female", 1: "male"}),
        "met_5_education": ("cov_education", {0: "primary", 1: "lower_secondary", 2: "basic_vocational",
                                              3: "general_secondary", 4: "vocational_secondary_or_postsecondary",
                                              5: "higher"}),
        "met_4_home": ("cov_residence", {0: "village", 1: "town_under_20k", 2: "town_20k_100k",
                                         3: "city_over_100k"}),
        "Group": ("cov_administration", {"pbs": "unproctored", "pbt": "proctored"})}


def main():
    r = requests.get(URL, timeout=300, headers=UA)
    r.raise_for_status()
    d = pd.read_csv(io.BytesIO(r.content)).copy()
    assert len(d) == N_ROWS, len(d)
    d = d.assign(id=range(1, len(d) + 1))
    rcols = [c for c in d.columns if c.startswith("R_")]
    assert len(rcols) == 41
    code = {}
    for c in rcols:
        _, vig, n = c.split("_")
        code[c] = f"{VIGNETTE[vig]}_{int(n)}"
    assert sorted(int(v.split("_")[1]) for v in code.values()) == list(range(41))
    tcols = {c: "T_" + c[2:] for c in rcols}
    assert all(t in d.columns for t in tcols.values())
    assert int(d[rcols].isna().sum().sum()) == N_SKIPPED
    for c, t in tcols.items():
        assert (d[c].isna() == d[t].isna()).all(), c
    d = d.copy()
    covs = []
    for src, (cov, mapping) in COVS.items():
        d[cov] = d[src] if mapping is None else d[src].map(mapping)
        assert d[cov].notna().all(), cov
        covs.append(cov)
    assert d["cov_age"].between(18, 70).all()
    resp = d[["id"] + rcols].melt(id_vars="id", var_name="src", value_name="resp")
    rt = d[["id"] + list(tcols.values())].melt(id_vars="id", var_name="tsrc", value_name="rt_ms")
    rt["src"] = "R_" + rt["tsrc"].str[2:]
    t = resp.merge(rt[["id", "src", "rt_ms"]], on=["id", "src"], how="left", validate="one_to_one")
    t = t.dropna(subset=["resp"])
    assert t["resp"].isin([0, 1]).all()
    assert t["rt_ms"].notna().all()
    bad = t["rt_ms"] <= 0
    assert int(bad.sum()) == N_NEG_RT, int(bad.sum())
    t.loc[bad, "rt_ms"] = float("nan")
    t["item"] = t["src"].map(code)
    t["resp"] = t["resp"].astype(int)
    t["item_family"] = t["item"].str.split("_").str[0]  # the vignette: items on one text form a testlet
    t["rt"] = t["rt_ms"] / 1000
    t = t.merge(d[["id"] + covs], on="id", how="left", validate="many_to_one")
    t = t[["id", "item", "resp", "rt"] + covs + ["item_family"]].sort_values(["id", "item"]).reset_index(drop=True)
    assert len(t) == N_ROWS * 41 - N_SKIPPED
    fails = [c for c in run_qc(t, permitted_values=[0, 1]) if c.status == "fail"]
    assert not fails, fails
    t.to_csv(OUT / f"{NAME}.csv", index=False)
    print(f"{NAME}: rows={len(t)} ids={t.id.nunique()} items={t.item.nunique()} "
          f"resp={t.resp.min()}-{t.resp.max()} rt_median={t.rt.median():.1f}s")


if __name__ == "__main__":
    main()
