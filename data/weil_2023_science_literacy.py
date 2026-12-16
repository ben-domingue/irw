#!/usr/bin/env python3
# Source: https://zenodo.org/records/7806601
# DOI: 10.5281/zenodo.7806601 (data)
#   Weil, A., McHugh, R., & Castellani, B. (2023). Different forms of Scientific Literacy Predict Vaccine Hesitancy and
#   COVID-19 Risk Perception [Data set]. Zenodo. (Accompanies a manuscript not yet published at deposit.)
# License: CC BY 4.0 (Zenodo record)
# Data: "Scientific Literacy Covid Risk Data.xlsx", 461 US adults, two header rows (section, then question text). Three
#   batteries, one table each, items coded by position (k01-k15, v01-v15, r01-r05 in column order):
#   scientific knowledge -- how true 15 science statements are (some false, e.g. antibiotics kill viruses), stored as
#   Qualtrics codes 6-10 and recoded 1-5 (10 = most true: "the earth orbits the sun" is mostly 10);
#   vaccine hesitancy -- agreement with 15 statements, pro- and anti-vaccine mixed, codes 6-10 recoded 1-5 (10 = most
#   agree: "vaccines are useful" is mostly 9-10), kept as answered;
#   COVID-19 risk perception -- five 0-100 likelihood sliders (infection, hospitalisation, death, long-term
#   complications, harming others).
#   Left out: the 15 scientific-process multiple-choice questions (answer choices 1-4; the deposit gives only an
#   accuracy score, not the key), the attention check, booster intention.
# Covariates: age (one entry of 2022, a year, set missing), education (codes 1-8 as in the header; one 9), political
#   ideology (1 = liberal, 2 = moderate, 3 = conservative).
# Screens: 0 straightliners; 0 repeated answer rows over the 35 shipped items. Over the 30 rated items alone 15 rows
#   repeat, all the endpoint pattern (every true statement 10, every false one 6, pro-vaccine 10, anti-vaccine 6) from
#   respondents of different ages and genders; the risk sliders separate them.
# PII: none (gender and race/ethnicity are free text and not carried).
# Item text: not shipped -- the statements are the second header row; cheap later.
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
URL = "https://zenodo.org/api/records/7806601/files/Scientific%20Literacy%20Covid%20Risk%20Data.xlsx/content"
N_ROWS = 461
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = "id_src"
P = "weil_2023_"
BLOCKS = {P + "science_knowledge": [f"k{i:02d}" for i in range(1, 16)],
          P + "vaccine_hesitancy": [f"v{i:02d}" for i in range(1, 16)],
          P + "covid_risk": [f"r{i:02d}" for i in range(1, 6)]}
PERMITTED = {P + "science_knowledge": [1, 2, 3, 4, 5], P + "vaccine_hesitancy": [1, 2, 3, 4, 5],
             P + "covid_risk": list(range(0, 101))}
SIX_TEN = {6: 1, 7: 2, 8: 3, 9: 4, 10: 5}
RECODE = {P + "science_knowledge": SIX_TEN, P + "vaccine_hesitancy": SIX_TEN}
COVS = {"age": ("cov_age", None), "edu": ("cov_education_code", None),
        "ideology": ("cov_ideology", {1: "liberal", 2: "moderate", 3: "conservative"})}
DERIVED = {"accuracy": "scientific-process accuracy score"}
NOT_CARRIED = {"gender": "free text", "race": "free text", "attention": "attention check",
               "booster": "booster intention, single item",
               **{f"sp{i:02d}": "scientific-process multiple choice, no answer key" for i in range(1, 16)}}


def load():
    raw = pd.read_excel(io.BytesIO(get(URL)), header=None)
    top = raw.iloc[0]
    assert top[23] == "Scientific Knowledge Questions" and top[38] == "Vaccine Hesitancy Questions"
    assert top[53] == "COVID Risk Questions" and top[22] == "Scientific Process Accuracy Score"
    assert str(raw.iloc[1, 20]).startswith("It is important that you pay attention")
    d = raw.iloc[2:].reset_index(drop=True)
    names = (["id_src", "gender", "race", "age", "edu", "ideology"] + [f"sp{i:02d}" for i in range(1, 15)] +
             ["attention", "sp15", "accuracy"] + [f"k{i:02d}" for i in range(1, 16)] +
             [f"v{i:02d}" for i in range(1, 16)] + [f"r{i:02d}" for i in range(1, 6)] + ["booster"])
    assert len(names) == d.shape[1], d.shape
    d.columns = names
    d["age"] = pd.to_numeric(d["age"], errors="coerce")
    d.loc[d["age"] > 120, "age"] = float("nan")
    for c in ["edu", "ideology"]:
        d[c] = pd.to_numeric(d[c], errors="coerce").astype("Int64")
    return d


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
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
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
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs) | set(DERIVED)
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
