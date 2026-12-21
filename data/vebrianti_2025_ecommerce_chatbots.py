#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/28832330
# DOI: 10.6084/m9.figshare.28832330.v1 (data)
#   Vebrianti R (2025). Data Supporting for Research "AI Chatbots in E-Commerce: Enhancing Customer Engagement,
#   Satisfaction and Loyalty" [Data set]. figshare. (No article located, 2026-12-14.)
# License: CC BY 4.0 (DataCite record; the figshare API's license field is empty)
# Data: "Research Data.xlsx": online form, residents of West Java who had used an e-commerce chatbot; 31 items, 1-5
#   observed (anchors not given). Constructs from the record, in the order of the code prefixes: RT response time, IQ
#   information quality, PU perceived usefulness, PEOU perceived ease of use, CS customer satisfaction, CL customer
#   loyalty; one table each. `item` is the source column name.
# Rows dropped: the last 20 of 400. Their timestamps read 5-17 December 2025, after the deposit was published
#   (2025-04-21, single version), so when and how those rows were collected cannot be established. 380 rows ship, all
#   dated 18 November - 4 December 2024.
# Covariates: age group, gender, education, occupation, platform used most, chatbot uses in the past month. Dropped:
#   Timestamp; consent, West Java residence and chatbot-use screeners (all Yes).
# Screens: 28 straightliners among the 380 (kept, pinned); no varied answer row is repeated.
# PII: none.
# Item text: not shipped -- the deposit has codes only and no questionnaire; no article located.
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
URL = "https://ndownloader.figshare.com/files/53857601"
N_ROWS = 380
EXPECTED_DUP_ROWS = 5
EXPECTED_STRAIGHTLINERS = 28
ID_COL = None
PUBLISHED = pd.Timestamp("2025-04-21")
PARTS = [("vebrianti_2025_response_time", "RT", 5), ("vebrianti_2025_info_quality", "IQ", 6),
         ("vebrianti_2025_usefulness", "PU", 3), ("vebrianti_2025_ease_of_use", "PEOU", 5),
         ("vebrianti_2025_satisfaction", "CS", 6), ("vebrianti_2025_loyalty", "CL", 6)]
BLOCKS = {name: [f"{p}{i}" for i in range(1, n + 1)] for name, p, n in PARTS}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {"Age": "cov_age_group", "Gender": "cov_gender", "Last Education Level": "cov_education",
        "Occupation": "cov_occupation",
        "Which e-commerce platform do you frequently use for shopping?": "cov_platform",
        "How many times have you used the chatbot on the e-commerce platform in the past month?": "cov_chatbot_uses_month"}
COV_FUNCS = {"cov_age_group": {"18-25 tahun": "18-25", "26-35 tahun": "26-35", "36-45 tahun": "36-45"}.get,
             "cov_gender": {"Laki - laki": "male", "Perempuan": "female"}.get,
             "cov_education": {"SMP": "junior_high", "SMA/SMK": "senior_high", "Diploma": "diploma", "S1": "bachelor",
                               "S2": "master"}.get,
             "cov_occupation": {"Karyawan Swasta": "private_employee", "PNS": "civil_servant",
                                "Pelajar/Mahasiswa": "student", "Wirausaha": "self_employed", "Yang lain": "other"}.get,
             "cov_chatbot_uses_month": {"1-2 kali": "1-2", "3-5 kali": "3-5", "6-10 kali": "6-10"}.get}
NOT_CARRIED = {"Timestamp": "submission time",
               "I have read and understood all of the above information, and I agree to participate": "consent, all Yes",
               "Do you reside in West Java Province?": "screening question, all Yes",
               "Have you ever used the chatbot feature as customer service on that e-commerce platform?":
                   "screening question, all Yes"}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)))
    late = d["Timestamp"] >= PUBLISHED
    assert len(d) == 400 and late.sum() == 20 and late.iloc[-20:].all(), late.sum()
    return d[~late].reset_index(drop=True)


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load()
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
        assert len(items) >= 3, (name, "fewer than three items")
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
