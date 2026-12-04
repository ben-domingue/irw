#!/usr/bin/env python3
# Source: https://zenodo.org/records/24357653
# DOI: 10.5281/zenodo.24357653 (data)
#   Safarina D, Mariyanti T, Amran E (2026). Dataset for Islamic Investment Choice Behaviour Based on Consumption
#   Values and Financial Inclusion [Data set]. Zenodo. (Article: "Islamic Investment Choice Behaviour Based on
#   Consumption Values and Financial Inclusion", APTISI Transactions on Technopreneurship, manuscript ATT-979,
#   submitted.)
# License: CC BY 4.0 (Zenodo record and README)
# Data: ATT979_Dataset_Anonymised.csv: 424 potential and actual Islamic investment investors in five Indonesian
#   cities, online, 2025-08-08 to 2025-09-01; 1 = strongly disagree ... 5 = strongly agree. ATT979_Codebook.csv
#   gives every item's construct, Indonesian wording and English translation: FV, SV, EMV, EPV, CV (functional,
#   social, emotional, epistemic, conditional value), IFL (Islamic financial literacy), FI (financial inclusion),
#   CB (choice behaviour); one table each, `item` the codebook's code.
# Covariates: the screening questions (age, income, investment knowledge, awareness of Islamic products,
#   religion/interest, works in Islamic finance), gender, education, occupation, investment experience, Islamic
#   investment experience and its duration.
#   Dropped: Date; B4_City (geographic, not carried); B6_ProductsOwned, C3_Barriers, C4_InfoSources
#   (multi-response lists).
# Screens: the README states R413, R414 and R418 are identical submissions from one respondent: R414 and R418 are
#   dropped. R229 and R279 also agree on all 35 items, but on near-uniform answers (31 fours, 4 threes; 17 other
#   pairs agree on 33 of 35) and with different age, gender, education, occupation and city: read as two people,
#   both kept. 22 respondents (listed in the README) give one answer to all 35 items; kept as deposited, pinned.
# PII: none (the depositor removed emails, reduced timestamps to dates, recoded occupation).
# Item text: shipped (ATT979_Codebook.csv: Indonesian wording + the depositors' English; anchors from the README).
import io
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
URL = "https://zenodo.org/api/records/24357653/files/ATT979_Dataset_Anonymised.csv/content"
N_ROWS = 422
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 22
ID_COL = "ID"
PARTS = [("safarina_2026_functional_value", "FV", 4), ("safarina_2026_social_value", "SV", 4),
         ("safarina_2026_emotional_value", "EMV", 4), ("safarina_2026_epistemic_value", "EPV", 4),
         ("safarina_2026_conditional_value", "CV", 4), ("safarina_2026_islamic_fin_literacy", "IFL", 4),
         ("safarina_2026_financial_inclusion", "FI", 7), ("safarina_2026_choice_behaviour", "CB", 4)]
BLOCKS = {name: [f"{p}{i}" for i in range(1, n + 1)] for name, p, n in PARTS}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {"S1_Age": "cov_age_group", "S2_Income": "cov_income", "S3_InvestKnowledge": "cov_investment_knowledge",
        "S4_AwareIslamicProduct": "cov_aware_islamic_product", "S5_ReligionInterest": "cov_religion_interest",
        "S6_WorksIslamicFinance": "cov_works_islamic_finance", "B1_Gender": "cov_gender",
        "B2_Education": "cov_education", "B3_Occupation": "cov_occupation",
        "B5_InvestExperience": "cov_investment_experience",
        "C1_IslamicInvestExperience": "cov_islamic_investment_experience",
        "C2_IslamicInvestDuration": "cov_islamic_investment_duration"}
YT = {"Ya": "yes", "Tidak": "no"}
COV_FUNCS = {"cov_gender": {"Laki-Laki": "male", "Perempuan": "female"}.get,
             "cov_aware_islamic_product": YT.get, "cov_works_islamic_finance": YT.get,
             "cov_islamic_investment_experience": YT.get,
             "cov_religion_interest": {"Ya, beragama Islam": "muslim",
                                       "Tidak beragama Islam tetapi berminat pada Investasi dengan prinsip syariah": "non_muslim_interested",
                                       "Tidak": "no"}.get}
NOT_CARRIED = {"Date": "submission date", "B4_City": "city (geographic, dropped)",
               "B6_ProductsOwned": "multi-response list", "C3_Barriers": "multi-response list",
               "C4_InfoSources": "multi-response list"}
DROP_IDS = ["R414", "R418"]


def load(content):
    d = pd.read_csv(io.BytesIO(content), dtype={"ID": str})
    items = [c for v in BLOCKS.values() for c in v]
    assert list(d.columns[18:]) == items, list(d.columns[18:])
    # README: R413/R414/R418 are one respondent's identical submissions
    for a, b in [("R413", "R414"), ("R413", "R418")]:
        ra, rb = d.loc[d.ID == a, items + list(COVS)].values, d.loc[d.ID == b, items + list(COVS)].values
        assert (ra == rb).all(), (a, b)
    return d[~d.ID.isin(DROP_IDS)].reset_index(drop=True)


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load(get(URL))
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicates over the substantive columns, after the drops made in load()
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    straight = int((d[items_all].apply(pd.to_numeric).nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = list(COVS.values())
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert len(items) >= 2, (name, "single-item table")
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
