#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/jz76m3mbbh
# DOI: 10.17632/jz76m3mbbh (data)
#   Nugroho RS (2026). The Influence of Microplastic Content on Sustainable Consumption Behavior [Data set].
#   Mendeley Data.
# License: CC BY 4.0 (Mendeley record)
# Data: Survey and Statistical Result.xlsx, sheet Form Responses 1: 107 Gen Z respondents in Surabaya, twelve
#   Indonesian statements as column headers, 1-5. The workbook's own analysis sheets fix the split: Input Data 2
#   sums the first six as X1 (microplastic content) and the last six as Y (sustainable consumption behavior), both
#   asserted below, and Uji Validitas numbers the items P01..P12, which this script ships as `item`.
# Covariates: gender, age band, social media platforms used, weekly social media hours.
#   Dropped: Timestamp; Domisili (Surabaya district: geographic code, not carried in any form); Status (constant).
# Screens: whole-row duplicates over items + covariates pinned below. Timestamps run 2026-05-06 onward, one per row.
# PII: none.
# Item text: not shipped this batch -- the Indonesian stems are the column headers of Form Responses 1.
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
URL = "https://data.mendeley.com/public-files/datasets/jz76m3mbbh/files/5017ee77-0a19-4b8f-9f0a-607c55576811/file_downloaded"
N_ROWS = 107
EXPECTED_DUP_ROWS = 0
ID_COL = None
CODES = [f"P{i:02d}" for i in range(1, 13)]
BLOCKS = {"nugroho_2026_microplastic_content": CODES[:6], "nugroho_2026_sustainable_consumption": CODES[6:]}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {"Jenis Kelamin": "cov_gender", "Usia (per 2026)": "cov_age_group",
        "Platform Media Sosial yang Sering Digunakan": "cov_social_media_platforms",
        "Berapa lama Anda mengakses media sosial per minggu": "cov_social_media_hours_week"}
COV_FUNCS = {"cov_gender": {"Perempuan": "female", "Laki-Laki": "male"}.get,
             "cov_social_media_hours_week": lambda v: {"7-9": "7_9", "5-7 jam": "5_7", ">10 jam": "over_10",
                                                       "<5 jam": "under_5"}[str(v).strip()]}
NOT_CARRIED = {"Timestamp": "submission timestamp", "Domisili": "district of Surabaya (geographic code, dropped)",
               "Status": "marital status, constant (all Belum Menikah)"}


def load(content):
    x = pd.read_excel(io.BytesIO(content), sheet_name=None)
    d = x["Form Responses 1"]
    d.columns = [str(c).strip() for c in d.columns]
    stems = list(d.columns[7:19])
    # the validity sheet numbers the same twelve items P01..P12 in this order
    v = x["Uji Validitas"]
    assert [str(s) for s in v.iloc[:, 0].dropna()][:12] == CODES, list(v.iloc[:, 0].dropna())[:12]
    i1 = x["Input Data 1"]
    i1.columns = [str(c).strip() for c in i1.columns]
    assert list(i1.columns[:12]) == stems and (i1.iloc[:, :12].values == d[stems].values).all()
    i2 = x["Input Data 2"]  # X1 = sum of the first six, Y = sum of the last six
    assert (i2["X1"].values == d[stems[:6]].sum(axis=1).values).all()
    assert (i2["Y"].values == d[stems[6:]].sum(axis=1).values).all()
    assert d["Status"].nunique() == 1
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
    # whole-row duplicate submissions, over the substantive columns (items + covariate sources)
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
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
