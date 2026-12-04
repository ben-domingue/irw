#!/usr/bin/env python3
# Source: https://zenodo.org/records/20764533
# DOI: 10.5281/zenodo.20764533 (data)
#   Rezandrea (2026). Entrepreneurial Orientation and Sustainable Business Practices among Natural Resource Sector
#   Entrepreneurs [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: the deposit's one workbook, sheet "Form Responses 1": 165 Indonesian agriculture, livestock and fisheries
#   entrepreneurs (Google Form, 2026-04-06 to 2026-04-23), coded columns, 1-5. No codebook or paper is deposited,
#   so the blocks follow the code prefixes and the deposit title: RT1-3, INV1-4, PRC1-3 are the three standard
#   entrepreneurial-orientation dimensions (risk taking, innovativeness, proactiveness) and ship as one table;
#   SOP1-4, ECP1-2, ENVP1-2 are read as the social, economic and environmental dimensions of sustainable business
#   practices and ship as one table; PERF1-4 (performance) ships alone. Sheets "Sheet1" (161 rows) and "Sheet2"
#   (160) are the depositor's analysis copies and are not read.
# Covariates: gender, age band, education, prior business experience, years in operation.
#   Dropped: Timestamp; Nama Bisnis (the business's trading name); Lokasi Usaha (Jabodetabek or not: geographic,
#   not carried in any form).
# Screens: no whole-row duplicates over items + covariates; no straightliners.
# PII: none carried (business names are firm names, dropped).
# Item text: not shipped -- the deposit carries codes only and no questionnaire.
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
URL = "https://zenodo.org/api/records/20764533/files/Entrepreneurial%20Orientation%20and%20Sustainable%20Business%20Practices%20among%20Natural%20Resource%20Sector%20Entrepreneurs%20(Responses).xlsx/content"
N_ROWS = 165
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
BLOCKS = {"rezandrea_2026_entrepreneurial_orient": ["RT1", "RT2", "RT3", "INV1", "INV2", "INV3", "INV4",
                                                    "PRC1", "PRC2", "PRC3"],
          "rezandrea_2026_sustainable_practices": ["SOP1", "SOP2", "SOP3", "SOP4", "ECP1", "ECP2", "ENVP1", "ENVP2"],
          "rezandrea_2026_business_performance": ["PERF1", "PERF2", "PERF3", "PERF4"]}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {"Jenis Kelamin": "cov_gender", "Usia": "cov_age_group", "Tingkat Pendidikan Tertinggi": "cov_education",
        "Pengalaman Bisnis Sebelumnya": "cov_prior_business_experience", "Lama Operasi Usaha": "cov_years_operating"}
COV_FUNCS = {"cov_gender": {"Laki Laki": "male", "Perempuan": "female"}.get,
             "cov_age_group": {"18-28 tahun": "18_28", "29-35 tahun": "29_35", "36-45 tahun": "36_45",
                               "Di atas 45 tahun": "over_45"}.get,
             "cov_education": {"Tidak ada": "none", "Sekolah Dasar (SD)": "primary",
                               "Sekolah Menengah Pertama (SMP)": "junior_secondary",
                               "Sekolah Menengah Atas / Kejuruan / Madrasah Aliyah (SMA / SMK / MA)": "senior_secondary",
                               "Diploma": "diploma", "Sarjana (S1)": "bachelor", "Magister (S2)": "master",
                               "Doktor (S3)": "doctorate"}.get,
             "cov_prior_business_experience": {"Membuka usaha baru": "started_new",
                                               "Mengelola usaha yang sudah ada": "managed_existing",
                                               "Membuka dan mengelola usaha": "started_and_managed"}.get,
             "cov_years_operating": {"Kurang dari 1 tahun": "under_1", "1\u20135 tahun": "1_5",
                                     "6\u201310 tahun": "6_10", "Lebih dari 10 tahun": "over_10"}.get}
NOT_CARRIED = {"Timestamp": "submission timestamp", "Nama Bisnis": "business trading name (dropped)",
               "Lokasi Usaha": "Jabodetabek or not (geographic, dropped)"}


def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Form Responses 1")
    d.columns = [str(c).strip() for c in d.columns]
    for c in COVS:
        d[c] = d[c].astype(str).str.strip()
    return d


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
