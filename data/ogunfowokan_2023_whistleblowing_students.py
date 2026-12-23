#!/usr/bin/env python3
# Source: https://zenodo.org/records/10019951
# DOI: 10.5281/zenodo.10019951 (data); 10.12688/f1000research.141545.1 (data note)
#   Ogunfowokan AA, Titilayo A, Adeleke AG, Samson-Akpan PE, Garba SN, Orisadare MA, Olatubi MI, Salau OR, et al.
#   (2023). Sexual Violence Whistleblowing Intention by Higher Education Students and Staff [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: "SPSS STUDENTS Whistleblowing SPSS.sav", 21,937 records of students in 18 Nigerian higher education
#   institutions (paper questionnaires keyed by nine data clerks). Three theory-of-planned-behaviour blocks about
#   reporting sexual violence through the school's internal whistleblowing channel, each on three categories
#   (1-3), one table each:
#   attitude -- A1-A10, not true / moderately true / very true;
#   subjective_norm -- B11-B19, how proud nine groups of people would be of the respondent for reporting
#     (not proud / slightly proud / very proud);
#   retaliation_fear -- C20-C25, likelihood of six consequences of reporting (not / moderately / very likely).
#   `item` is the SPSS variable name (A1BLOWIN ... C25IWILL). The staff file is built by
#   ogunfowokan_2023_whistleblowing_staff.py; its items are worded for staff and are separate tables.
# Rows: 370 records equal an earlier record in every column except ID and are dropped as double entry
#   (21,567 kept). One B16NEIGH value of 7 is outside the 1-3 codes and is set to missing.
# id: row index; the file's ID repeats (21,436 distinct values) and is not carried.
# Covariates: gender, age, field of study, level in the programme (value labels of the file).
#   Not carried: Dataclerk (initials of the clerk who keyed the record), religion, tribe and their free-text
#   "others", course of study (free text, 2,107 spellings), institution, institution type and region (anonymised
#   letters), D26-D34 (nine 0-5 vignette ratings with no value labels) and E35-E37 (victimisation counts).
# Screens (after the drop): 567 rows give one value to all 25 items; 3173 rows repeat another row's 25 answers,
#   which three-category items make common.
# PII: none carried. Dataclerk holds staff initials and is dropped; 3 text columns examined (religion and tribe
#   "others", course of study), none carried. No respondent names, emails or dates.
# Item text: not shipped in this pass -- the variable labels are truncated; the full questionnaire is the deposit's
#   "Sexual violence Whistleblowing Itention Instruments.pdf" (cheap later; the attitude items are adapted from
#   Park & Blenkinsopp 2009, rights not checked).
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
URL = "https://zenodo.org/api/records/10019951/files/SPSS%20STUDENTS%20Whistleblowing%20SPSS.sav/content"
N_ROWS = 21567
EXPECTED_DUP_ROWS = 3173
EXPECTED_STRAIGHTLINERS = 567
ID_COL = None
P = "ogunfowokan_2023_wb_stu_"
BLOCKS = {}
PERMITTED = {}
RECODE = {}
COVS = {"F38ISYOU": ("cov_gender", {1: "male", 2: "female"}), "F40ISYOU": ("cov_age", None),
        "F43FIELD": ("cov_field_of_study", "labels"), "F44ISYOU": ("cov_programme_level", "labels")}
DERIVED = {}
NOT_CARRIED = {}
IDVAR = "ID"
N_ITEMS = (10, 9, 6)


def load():
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(get(URL))
        f.flush()
        d, m = pyreadstat.read_sav(f.name)
    rep = d.drop(columns=[IDVAR]).duplicated()
    print("dropped, double-entered records:", int(rep.sum()))
    d = d[~rep].reset_index(drop=True)
    for letter, name in zip("ABC", ["attitude", "subj_norm", "retaliation"]):
        BLOCKS[P + name] = [c for c in d.columns if re.match(letter + r"\d", c)]
        PERMITTED[P + name] = [1, 2, 3]
    assert tuple(len(v) for v in BLOCKS.values()) == N_ITEMS, BLOCKS
    items = [c for v in BLOCKS.values() for c in v]
    bad = ~d[items].isin([1, 2, 3]) & d[items].notna()
    print("out-of-range item values set to missing:", int(bad.values.sum()))
    d[items] = d[items].mask(bad)
    for src, (cov, mp) in list(COVS.items()):
        if mp == "labels":
            lab = {k: re.sub(r"[^a-z0-9]+", "_", v.lower()).strip("_") for k, v in m.variable_value_labels[src].items()}
            COVS[src] = (cov, lab)
    for c in d.columns:
        if c not in items and c not in COVS:
            NOT_CARRIED[c] = "identifier, clerk initials, background question, vignette rating or free text"
    return d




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
