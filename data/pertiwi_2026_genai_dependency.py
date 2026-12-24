#!/usr/bin/env python3
# Source: https://zenodo.org/records/21013786
# DOI: 10.5281/zenodo.21013786 (data)
#   Pertiwi S, Adiningrum TS (2026). When Culture Meets AI: A Cross-Cultural Study of Generative AI Dependency Among U.S.
#   and Indonesian Business Students [Data set]. Zenodo.
# License: CC BY 4.0
# Data: When Culture Meets AI - Survey Dataset.xlsx, 239 business undergraduates (122 US, 117 Indonesia), 1-5.
#     pertiwi_2026_genai_dependency -- GAID1-11, Generative AI Dependency Scale.
#     pertiwi_2026_critical_thinking -- CT1-11, Critical Thinking Disposition Scale.
#     pertiwi_2026_task_performance -- TP1-7, task performance, Individual Work Performance Questionnaire.
#   12 students who do not use generative AI were not asked the scales, so the tables have 227 respondents.
# Covariates: country, age band, gender, year of study, experience with and frequency of generative AI use.
# PII: none.
# Item text: not shipped -- the file carries codes only; the scales are three named third-party instruments.
# Screens: 0 repeated answer rows and 0 straight-lined rows over all item columns; pinned below.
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
URL = "https://zenodo.org/api/records/21013786/files/When%20Culture%20Meets%20AI%20-%20Survey%20Dataset.xlsx/content"
N_ROWS = 239
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
BLOCKS = {
    "pertiwi_2026_genai_dependency": [
        "GAID1", "GAID2", "GAID3", "GAID4", "GAID5", "GAID6", "GAID7", "GAID8", "GAID9", "GAID10", "GAID11"],
    "pertiwi_2026_critical_thinking": [
        "CT1", "CT2", "CT3", "CT4", "CT5", "CT6", "CT7", "CT8", "CT9", "CT10", "CT11"],
    "pertiwi_2026_task_performance": [
        "TP1", "TP2", "TP3", "TP4", "TP5", "TP6", "TP7"],
}
PERMITTED = {
    "pertiwi_2026_genai_dependency": list(range(1, 6)),
    "pertiwi_2026_critical_thinking": list(range(1, 6)),
    "pertiwi_2026_task_performance": list(range(1, 6)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'Country': ('cov_country', None),
    'Age_Range': ('cov_age_band', None),
    'Gender': ('cov_gender', None),
    'Year_of_Study': ('cov_year_of_study', None),
    'GenAI_Experience': ('cov_genai_experience', None),
    'GenAI_Frequency': ('cov_genai_frequency', None),
}
NOT_CARRIED = {
    'RespondentID': 'identifier',
    'Nationality': 'same as Country',
    'Field_of_Study': 'free-form multiple choice',
    'Level_of_Study': 'constant',
    'GenAI_Tools_Used': 'multiple-choice list',
    'AnalyticSample': 'marks the 12 non-users',
}


def load():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_excel(io.BytesIO(r.content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    unbalanced = set(d.columns) - set(items_all) - set(COVS) - set(NOT_CARRIED)
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    d[items_all] = num
    full = num.dropna(how="all")
    assert int(full.duplicated().sum()) == EXPECTED_DUP_ROWS, int(full.duplicated().sum())
    straight = int((full.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, straight
    d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        d[cov] = d[src] if mapping is None else d[src].map(mapping)
        assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov)
        covs.append(cov)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and len(items) >= 3, name
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
