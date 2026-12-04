#!/usr/bin/env python3
# Source: https://zenodo.org/records/14728929
# DOI: 10.5281/zenodo.14728929 (data)
#   Rumangkit S (2025). Dataset Questionnaire AI Influencer Characteristics, Impulsive Buying, Perceived Value, and
#   Positive Emotional Appeal [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: Form Responses 1: 163 Indonesian respondents (Google Form, from 2024-06-16), 22 Indonesian stems as column
#   headers, 1-5. No codebook or paper is deposited; the four constructs the title names sit in four runs of
#   columns whose stems say which they are: 8 on the AI influencer (attractive, charismatic, honest,
#   knowledgeable: characteristics), 4 opening "Secara umum, produk/jasa yang ditawarkan AI Influencer ..."
#   (perceived value), 6 on being impressed, moved and entertained (positive emotional appeal), 4 on unplanned
#   buying (impulsive buying). A stem is not a usable item code, so `item` is derived from column order within each
#   run: AIC1-8, PV1-4, PEA1-6, IB1-4 (the stem of each is in Item text below).
# Covariates: has seen AI-influencer ads, gender, age band, education, yearly online-shopping budget, monthly
#   income. Dropped: Timestamp.
# Screens: 5 rows answer all 22 items alike (kept); no whole-row duplicates among the rest; one missing answer
#   (IB4, one respondent).
# PII: none.
# Item text: shipped (Indonesian stems from the headers, IRW English translation; no anchors in the deposit).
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
URL = "https://zenodo.org/api/records/14728929/files/Dataset%20AI%20Influencer_Impulsive%20Buying.xlsx/content"
N_ROWS = 163
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 5
ID_COL = None
PARTS = [("rumangkit_2025_ai_influencer_traits", "AIC", 8), ("rumangkit_2025_perceived_value", "PV", 4),
         ("rumangkit_2025_positive_emotional_appeal", "PEA", 6), ("rumangkit_2025_impulsive_buying", "IB", 4)]
BLOCKS = {name: [f"{p}{i}" for i in range(1, n + 1)] for name, p, n in PARTS}
CODES = [c for v in BLOCKS.values() for c in v]
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {"Apakah anda pernah melihat iklan produk/jasa yang menggunakan AI Influencer": "cov_seen_ai_influencer_ads",
        "Jenis Kelamin": "cov_gender", "Umur": "cov_age_group", "Tingkat Pendidikan": "cov_education",
        "Estimasi alokasi anggaran Untuk Belanja Online (per tahun)": "cov_online_shopping_budget_year",
        "Pendapatan Per Bulan": "cov_income"}
COV_FUNCS = {"cov_seen_ai_influencer_ads": {"Sudah Pernah": "yes", "Belum Pernah": "no"}.get,
             "cov_gender": {"Laki-Laki": "male", "Perempuan": "female"}.get,
             "cov_age_group": {"18 - 22 Tahun": "18_22", "23 - 27 Tahun": "23_27", "28 - 32 Tahun": "28_32",
                               "33 - 37 Tahun": "33_37", "Diatas 37 Tahun": "over_37"}.get,
             "cov_education": {"SMA atau Sederajat": "senior_secondary", "Sarjana (S1)": "bachelor",
                               "Magister (S2)": "master", "Doktor (S3)": "doctorate"}.get,
             "cov_online_shopping_budget_year": {"< 1 Juta": "under_1m", "1 - 5 Juta": "1m_5m",
                                                 "6 - 10 Juta": "6m_10m", "> 10 Juta": "over_10m"}.get,
             "cov_income": {"< 3 Juta": "under_3m", "3 - 5 Juta": "3m_5m", "5 - 10 Juta": "5m_10m",
                                    "10 - 20 Juta": "10m_20m", "> 20 Juta": "over_20m"}.get}
NOT_CARRIED = {"Timestamp": "submission timestamp"}


def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Form Responses 1")
    d.columns = [str(c).strip() for c in d.columns]
    stems = list(d.columns[7:29])
    assert len(stems) == len(CODES) == 22
    assert stems[0].startswith("Saya merasa AI Influencer memiliki penampilan")
    assert all(s.startswith("Secara umum") for s in stems[8:12]), stems[8:12]
    assert stems[18].startswith("Saat melihat iklan") and stems[21].startswith("Saya terkadang membeli")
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
