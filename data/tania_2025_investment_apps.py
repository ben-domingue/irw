#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/273p5pc7hd
# DOI: 10.17632/273p5pc7hd (data)
#   Tan J, Tjhin VU (2025). Dataset on the Influence Of Digital Literacy On Intention to Use Investment
#   Applications in Generation Z: A Case Study on Financial Products [Data set]. Mendeley Data, v1.
# Paper: Tania J, Tjhin VU (2025). The influence of digital literacy on intention to use investment applications
#   in Generation Z: a case study on financial products. Journal of Theoretical and Applied Information
#   Technology 103(7), 2904-. The Mendeley record gives the first author's surname as "Tan"; the paper and the
#   author's address (jhony.tania@binus.ac.id) give Tania, which the table names follow.
# License: CC BY 4.0 (Mendeley record)
# Data: Form Responses 1: 426 Gen Z respondents in Jakarta (the paper analyses 400). The 35 items are Indonesian
#   stems as column headers, 1-4 ("4-point Likert scale, where 1 represents strongly disagree", paper section 3).
#   The paper's Table 1 lists eight constructs in questionnaire order -- SML1-4 social media literacy, DGL1-4
#   digital literacy, FLC1-4 financial literacy, INV1-4 innovativeness, PV1-3 privacy, FA1-6 financial attitude,
#   FSE1-5 fintech self-efficacy, IU1-5 intention to use -- 35 indicators, matching the 35 stem columns one to one
#   in order; `item` is the paper's code. (Table 3 spells financial literacy FCL; Table 1 FLC.)
# Covariates: gender, age band, education, occupation, monthly income, daily hours in investment apps.
#   Dropped: Timestamp; residence (Jakarta municipality: geographic, not carried); the multi-select lists of apps,
#   social media and digital media used, the free-text purpose of use and the free-text feedback.
# Screens: no whole-row duplicates over items + covariates; no straightliners. Timestamps one per row from
#   2024-10-31.
# PII: none.
# Item text: shipped (Indonesian stems from the headers, IRW English translation; 1/4 anchors from the paper).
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
URL = "https://data.mendeley.com/public-files/datasets/273p5pc7hd/files/2db06cb0-d7cf-4bcb-9af5-b2076d92bf59/file_downloaded"
N_ROWS = 426
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
PARTS = [("tania_2025_social_media_literacy", "SML", 4), ("tania_2025_digital_literacy", "DGL", 4),
         ("tania_2025_financial_literacy", "FLC", 4), ("tania_2025_innovativeness", "INV", 4),
         ("tania_2025_privacy", "PV", 3), ("tania_2025_financial_attitude", "FA", 6),
         ("tania_2025_fintech_self_efficacy", "FSE", 5), ("tania_2025_intention_to_use", "IU", 5)]
BLOCKS = {name: [f"{p}{i}" for i in range(1, n + 1)] for name, p, n in PARTS}
CODES = [c for v in BLOCKS.values() for c in v]
RANGES = {k: (1, 4) for k in BLOCKS}
COVS = {"What is your gender? (Apa jenis kelamin Anda?)": "cov_gender",
        "How old are you? (Berapa usia Anda?)": "cov_age_group",
        "Education Background (Jenjang Pendidikan)": "cov_education",
        "What is your job? (Apa pekerjaan Anda?)": "cov_occupation",
        "What is your average monthly income? (Berapa pendapatan rata-rata per bulan Anda?)": "cov_income",
        "How long do you use investment applications in a day? (Berapa lama anda menggunakan Aplikasi investasi dalam sehari ?)": "cov_app_hours_per_day"}
COV_FUNCS = {"cov_gender": {"Laki-Laki": "male", "Perempuan": "female"}.get,
             "cov_age_group": {"15-20 Tahun (Gen Z)": "15_20", "21-27 Tahun (Gen Z)": "21_27"}.get,
             "cov_app_hours_per_day": {"< 1 jam": "under_1", "1 - 2 jam": "1_2", "2 - 3 jam": "2_3",
                                       "3 - 4 jam": "3_4"}.get}
NOT_CARRIED = {"Timestamp": "submission timestamp",
               "Where is your area of residence? (Dimana daerah tempat tinggal Anda?)": "Jakarta municipality (geographic, dropped)",
               "What Investment Application do you usually use? (Aplikasi Investasi apa yang biasa anda gunakan?)": "multi-select list of apps",
               "What social media do you usually use regarding investment information? (Social Media apa yang biasa anda gunakan terkait informasi investasi ?)": "multi-select list",
               "What Digital Media do you usually use regarding investment information? (Media Digital apa yang biasa anda gunakan terkait informasi investasi ?)": "multi-select list",
               "What is your purpose for using the application that have mentioned above? (Apa tujuan Anda menggunakan aplikasi yang disebutkan diatas?)": "free text",
               "Feedback dan saran anda terkait aplikasi Investasi": "free text"}


def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Form Responses 1")
    d.columns = [str(c).strip() for c in d.columns]
    stems = list(d.columns[12:47])
    assert len(stems) == len(CODES) == 35
    assert stems[0].startswith("Saya merasa bahwa Influencer") and stems[-1].startswith("Saya berharap untuk terus")
    return d.rename(columns=dict(zip(stems, CODES)))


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
