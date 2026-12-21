#!/usr/bin/env python3
# Health Canada public use microdata files (PUMFs): the WHO ASSIST and the Severity of
# Dependence Scale (SDS) items from the Canadian Cannabis Survey (CCS) and the Canadian
# Substance Use Survey (CSUS). Lead from datapages/irw#482 (CKAN portal search).
#
# Tables (12):
#   canada_2022_ccs_assist               CCS 2018-2022 merged PUMF, cannabis ASSIST
#   canada_2024_ccs_assist               CCS 2023 + 2024 PUMFs, cannabis ASSIST
#   canada_2024_ccs_sds                  CCS 2023 + 2024 PUMFs, cannabis SDS
#   canada_2023_csus_assist_cannabis     CSUS 2023 PUMF, cannabis ASSIST
#   canada_2025_csus_assist_<substance>  CSUS 2025 PUMF, ASSIST for each of eight
#       substances: alcohol, cannabis, opioids, stimulants, sedatives, psychedelics,
#       dissociatives, inhalants
#
# Sources (open.canada.ca, Government of Canada open data portal; checked 2026-12-17):
#   CCS 2018-2022  https://open.canada.ca/data/en/dataset/b65cb40c-10e8-4332-ae4e-0f1cc134f53f
#   CCS 2023       https://open.canada.ca/data/en/dataset/6c240c79-c857-4fd4-bbd6-b1fd7f04fdbc
#   CCS 2024       https://open.canada.ca/data/en/dataset/2abe0796-c3e6-443b-a5c5-74e770e9fbe0
#   CSUS 2023/2025 https://open.canada.ca/data/en/dataset/65e2d45e-efc6-4c29-9a9b-db59bc96aa0e
#   Codebooks: the CCS "PUMF codebook and user guide" (DOCX) and the CSUS "PUMF user
#   guide" (PDF) on each dataset page. Variable names, wording, universes and codes below
#   are from those documents.
# Licence: Open Government Licence - Canada 2.0
#   (https://open.canada.ca/en/open-government-licence-canada), the licence on every
#   record above. It allows copying, modifying and redistributing, commercial use included,
#   with attribution. The user guides' "Conditions of data use" add only a required
#   acknowledgement ("Data used for this research were taken from Health Canada's <year>
#   <survey>. Health Canada has neither reviewed, approved, nor endorsed this research...")
#   and a suggested citation. Hosted at Ben's decision, 2026-12-17.
#
# Design:
#   id     the PUMF's respondent id (CCS seq_id / seq_ID, CSUS PUMF_ID). Each survey cycle
#          is a fresh cross-sectional sample, so ids never link people across cycles.
#          In the merged CCS 2023 + 2024 tables id = year * 100000 + seq_ID, to keep
#          the two samples apart. The eight CSUS 2025 tables share PUMF_ID, so a person
#          can be followed across substances.
#          CCS 2023 has one seq_ID of -8 (the row in position 88; 88 is the only id
#          missing from 1-11,690): it is restored to 88.
#   item   the PUMF variable name (CCS assist2-assist7 and sds1-sds5; CSUS 2023
#          ASSIST01-ASSIST06; CSUS 2025 ASSIST02_x-ASSIST07_x, x = substance letter).
#          The PUMFs carry the ASSIST questions 2-7 (question 1, lifetime use, is not
#          in them). CSUS 2023 numbers them 01-06; the others follow the ASSIST numbering.
#   resp   Questions 2-5 (frequency of use, urge, problems, failed role):
#            1 never, 2 once or twice, 3 monthly, 4 weekly, 5 daily or almost daily
#            (as in the source).
#          Questions 6-7 (someone expressed concern; tried and failed to cut down) are
#          coded in the source 1 no/never, 2 yes in the past 3 months, 3 yes but not in the
#          past 3 months, which is not ordered. They are recoded here to
#            1 never, 2 yes but not in the past 3 months, 3 yes in the past 3 months,
#          the order of the ASSIST's own scoring (0, 3, 6).
#          SDS items: 1-4 as in the source (sds1-4: never/almost never, sometimes, often,
#          always/nearly always; sds5: not difficult, quite, very difficult, impossible).
#          Dropped: -7 (valid skip / missing: not in the question's universe) and -8
#          (not stated / prefer not to say).
#   Skip logic: the ASSIST frequency question (2) goes to past-12-month users of the
#          substance; questions 3-7 only to those who used it in the past 3 months
#          (question 2 = 2-5). SDS goes to past-12-month cannabis users. A person who
#          answered "never" to question 2 therefore has that one row only.
#   Universes differ between CCS cycles: 2018-2022 asked about non-medical cannabis use
#          of non-medical users; from 2023 the wording dropped "non-medical" and the
#          universe is all past-12-month users. Hence two CCS ASSIST tables. 2023 and
#          2024 have the same wording and universe (2024 added a follow-up after assist4,
#          not built), so they are one table with cov_year.
#   CSUS 2023 asked the ASSIST about cannabis only, one question per screen; CSUS 2025
#          asked it about eight substances in a grid. The user guide warns about
#          cross-cycle comparability, so the 2023 cannabis table is separate.
#   cov_year       survey year (CCS 2018-2022: the PUMF's wave, 1 = 2018 ... 5 = 2022)
#   cov_age_group  CCS age6 (16-19, 20-24, 25-34, 35-44, 45-54, 55+);
#                  CSUS AGS_Q01P (15-24, 25-34, 35-44, 45-54, 55-64, 65+)
#   cov_sex        sex at birth (male / female)
#   cov_province   province (two-letter code); CCS groups the territories as "territories";
#                  the CSUS PUMF has no territory code
#   Survey weights and the derived scores (assist_score, sds_score, ...) are not carried.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO_ROOT)
from irw_validate._checks import run_qc  # noqa: E402

DEPOSITS = os.environ.get(
    "IRW_CANADA_DEPOSITS",
    os.path.expanduser("~/Dropbox/projects/irw/oneoff/canada-health-surveys/source_deposits"))
OUT_DIR = os.environ.get("OUT_DIR", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "automated_finding", "irw_output"))

BASE = "https://open.canada.ca/data/dataset/"
FILES = {
    "ccs1822": ("ccs_pumf_2018to2022_final.csv",
                "b65cb40c-10e8-4332-ae4e-0f1cc134f53f/resource/262e6163-ba41-4562-bd2b-8996e738b1d4",
                "3b7a6a9ffb77f16604f133ca30cb43610bd5658eb47a57b0637738ddc57959f3"),
    "ccs2023": ("pumf_ccs_2023_rev.csv",
                "6c240c79-c857-4fd4-bbd6-b1fd7f04fdbc/resource/100c5845-664e-4c66-be15-3625ce236d8b",
                "81ce1111cfe346b2f35726c6b1a7fb6e95594559afb96c319706d4319d1b0afc"),
    "ccs2024": ("ccs_pumf_2024-002.csv",
                "2abe0796-c3e6-443b-a5c5-74e770e9fbe0/resource/420925be-399a-473b-8be3-26875a1c132a",
                "528c10ece6f312a4cff2e6cb4b7419743b436af6f81a5030d15cb62c2bcdae99"),
    "csus2023": ("csus2023_pumf_final.csv",
                 "65e2d45e-efc6-4c29-9a9b-db59bc96aa0e/resource/c2c1795b-4501-49ba-9dd1-5b8360cc3b2e",
                 "ec573dbc3a65695fc33e1d6d2413b2256c726adc6cf2bb79900e9b04cd27e15c"),
    "csus2025": ("csus2025_pumf_final.csv",
                 "65e2d45e-efc6-4c29-9a9b-db59bc96aa0e/resource/4975413a-57b0-40c5-8b10-414ea957cd41",
                 "a7cabe75069aab477fd893804d18d394ae32d7bae5590799619f503fc3d50cd3"),
}

CCS_AGE = {1: "16-19", 2: "20-24", 3: "25-34", 4: "35-44", 5: "45-54", 6: "55+"}
CSUS_AGE = {1: "15-24", 2: "25-34", 3: "35-44", 4: "45-54", 5: "55-64", 6: "65+"}
SEX = {1: "male", 2: "female"}
PROV = {1: "AB", 2: "BC", 3: "MB", 4: "NB", 5: "NL", 6: "NS", 7: "ON", 8: "PE", 9: "QC",
        10: "SK", 11: "territories"}
CSUS_PROV = {k: v for k, v in PROV.items() if k <= 10}

# Questions 6-7: source 1 never, 2 yes past 3 months, 3 yes not past 3 months.
EVER_RECODE = {1: 1, 3: 2, 2: 3}
VALID_1_5 = {1, 2, 3, 4, 5}
VALID_1_4 = {1, 2, 3, 4}

SUBSTANCES = {"a": "alcohol", "b": "cannabis", "c": "opioids", "d": "stimulants",
              "e": "sedatives", "f": "psychedelics", "g": "dissociatives", "h": "inhalants"}


def load(key, usecols=None):
    fname, path, sha = FILES[key]
    local = os.path.join(DEPOSITS, fname)
    if not os.path.exists(local):
        os.makedirs(DEPOSITS, exist_ok=True)
        req = urllib.request.Request(BASE + path + "/download/" + fname,
                                     headers={"User-Agent": "IRW-Finder/1.0"})
        with urllib.request.urlopen(req) as r, open(local, "wb") as fh:
            fh.write(r.read())
    with open(local, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, f"{fname} differs from 2026-12-17"
    return pd.read_csv(local, usecols=usecols, low_memory=False)


def to_long(df, items, ever_items, valid, covs):
    """Melt `items`, drop skip / not-stated codes, recode questions 6-7."""
    long = df.melt(id_vars=["id"] + covs, value_vars=items, var_name="item", value_name="resp")
    is_ever = long["item"].isin(ever_items)
    ok = (is_ever & long["resp"].isin(EVER_RECODE)) | (~is_ever & long["resp"].isin(valid))
    long = long[ok].copy()
    long.loc[is_ever[ok], "resp"] = long.loc[is_ever[ok], "resp"].map(EVER_RECODE)
    long["resp"] = long["resp"].astype(int)
    return long[["id", "item", "resp"] + covs].sort_values(["id", "item"]).reset_index(drop=True)


def ccs_covs(d, year):
    out = pd.DataFrame({"id": d["id"]})
    out["cov_year"] = year
    out["cov_age_group"] = d["age6"].map(CCS_AGE)
    out["cov_sex"] = d["sex"].map(SEX)
    out["cov_province"] = d["prov"].map(PROV)
    return out


def csus_covs(d, year):
    sex = "AGS_Q02" if "AGS_Q02" in d.columns else "AGS_Q02P"
    out = pd.DataFrame({"id": d["id"]})
    out["cov_year"] = year
    out["cov_age_group"] = d["AGS_Q01P"].map(CSUS_AGE)
    out["cov_sex"] = d[sex].map(SEX)
    out["cov_province"] = d["AGS_Q04P"].map(CSUS_PROV)
    return out


COVS = ["cov_year", "cov_age_group", "cov_sex", "cov_province"]


def qc(df, name):
    """Refuse to write a table that fails any validator check; print the warnings."""
    checks = run_qc(df)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    for c in checks:
        if c.status == "warn":
            print(f"  [qc warn] {name} {c.name}: {c.detail[:160]}")


def write(df, name):
    assert len(name) <= 40, name
    assert not df.duplicated(["id", "item"]).any(), name
    qc(df, name)
    os.makedirs(OUT_DIR, exist_ok=True)
    df.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
    per_item = df.groupby("item")["resp"].agg(["count", "min", "max"])
    print(f"{name}: rows={len(df)} ids={df['id'].nunique()} items={df['item'].nunique()} "
          f"resp={df['resp'].min()}-{df['resp'].max()}")
    print("   " + "; ".join(f"{i} n={r['count']} {r['min']}-{r['max']}"
                            for i, r in per_item.iterrows()))


CCS_ASSIST = ["assist2", "assist3", "assist4", "assist5", "assist6", "assist7"]
CCS_SDS = ["sds1", "sds2", "sds3", "sds4", "sds5"]


def ccs_frame(key, year, cols):
    d = load(key)
    idcol = "seq_id" if "seq_id" in d.columns else "seq_ID"
    if key == "ccs2023":
        assert (d[idcol] < 1).sum() == 1 and d.loc[87, idcol] == -8
        assert 88 not in set(d[idcol])
        d.loc[87, idcol] = 88
    assert d[idcol].is_unique
    d = d.rename(columns={idcol: "id"})
    if year is None:  # merged 2018-2022 file: wave 1-5 = 2018-2022
        assert set(d["wave"]) == {1, 2, 3, 4, 5}
        covs = ccs_covs(d, d["wave"] + 2017)
    else:
        covs = ccs_covs(d, year)
    return pd.concat([covs, d[cols]], axis=1)


def convert():
    # CCS 2018-2022, ASSIST
    d = ccs_frame("ccs1822", None, CCS_ASSIST)
    write(to_long(d, CCS_ASSIST, ["assist6", "assist7"], VALID_1_5, COVS),
          "canada_2022_ccs_assist")

    # CCS 2023 + 2024, ASSIST and SDS
    frames = []
    for key, year in (("ccs2023", 2023), ("ccs2024", 2024)):
        f = ccs_frame(key, year, CCS_ASSIST + CCS_SDS)
        assert f["id"].max() < 100000
        f["id"] = year * 100000 + f["id"]
        frames.append(f)
    d = pd.concat(frames, ignore_index=True)
    assert d["id"].is_unique
    write(to_long(d, CCS_ASSIST, ["assist6", "assist7"], VALID_1_5, COVS),
          "canada_2024_ccs_assist")
    write(to_long(d, CCS_SDS, [], VALID_1_4, COVS), "canada_2024_ccs_sds")

    # CSUS 2023, cannabis ASSIST (ASSIST01-06 = ASSIST questions 2-7)
    d = load("csus2023")
    assert d["PUMF_ID"].is_unique
    d = d.rename(columns={"PUMF_ID": "id"})
    items = [f"ASSIST0{i}" for i in range(1, 7)]
    d = pd.concat([csus_covs(d, 2023), d[items]], axis=1)
    write(to_long(d, items, ["ASSIST05", "ASSIST06"], VALID_1_5, COVS),
          "canada_2023_csus_assist_cannabis")

    # CSUS 2025, ASSIST for each substance
    d = load("csus2025")
    assert d["PUMF_ID"].is_unique
    d = d.rename(columns={"PUMF_ID": "id"})
    covs = csus_covs(d, 2025)
    for letter, substance in SUBSTANCES.items():
        items = [f"ASSIST0{q}_{letter}" for q in range(2, 8)]
        f = pd.concat([covs, d[items]], axis=1)
        ever = [f"ASSIST06_{letter}", f"ASSIST07_{letter}"]
        write(to_long(f, items, ever, VALID_1_5, COVS),
              f"canada_2025_csus_assist_{substance}")


if __name__ == "__main__":
    convert()
