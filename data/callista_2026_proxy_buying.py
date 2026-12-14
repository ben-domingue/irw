#!/usr/bin/env python3
# Source: https://zenodo.org/records/21723777
# DOI: 10.5281/zenodo.21723777 (data)
#   Callista S, Tjhiputra V (2026). Questionnaire Result Determinants of Customer Engagement in Indonesia-China
#   Cross-Border Proxy Buying [Data set]. Zenodo. (No article located, 2026-12-14.)
# License: CC BY 4.0 (Zenodo record)
# Data: one xlsx, 150 users of proxy buying services ordering from China, online form, 9-25 May 2026; 30 items, 1-5
#   observed (anchors not given). Headers are the full item stems in English. The deposit names no constructs: the five
#   blocks are contiguous runs of columns read from the stems' content (within-block r 0.63-0.85, between 0.21-0.41).
#   `item` is a code assigned by column position within the block (ITEM_STEMS below holds the stem of every code and
#   the script asserts the source column has exactly that header).
# Covariates: age group, gender, frequency of proxy buying. Dropped: Timestamp; the screening question (all Yes); the
#   platforms used (multi-response list).
# Screens: no straightliners, no repeated answer rows.
# PII: none.
# Item text: shipped (the column headers; English only -- see the itemtext_provenance note on language).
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
URL = ("https://zenodo.org/api/records/21723777/files/Questionnaire%20Result%20Determinants%20of%20Customer%20"
       "Engagement%20in%20Indonesia-China%20Cross-Border%20Proxy%20Buying.xlsx/content")
N_ROWS = 150
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
PARTS = [("callista_2026_social_belonging", "social", 5), ("callista_2026_perceived_risk", "risk", 6),
         ("callista_2026_seller_interaction", "seller", 6), ("callista_2026_trust", "trust", 6),
         ("callista_2026_engagement", "engagement", 7)]
BLOCKS = {name: [f"{p}_{i}" for i in range(1, n + 1)] for name, p, n in PARTS}
RANGES = {k: (1, 5) for k in BLOCKS}
ITEM_STEMS = {
    "social_1": "I feel less connected to my social environment when I don't follow foreign product trends.",
    "social_2": ("I feel less able to participate in conversations when I don't know about "
        "or don't own the products that are currently trending."),
    "social_3": "I feel more accepted in my social environment when I follow foreign product trends.",
    "social_4": "I feel more involved in social plans or activities when I follow currently popular product trends.",
    "social_5": "I feel more frequently included in social activities when I own products that are currently trending.",
    "risk_1": "I am concerned that the products I purchase will be lost, damaged, or not delivered to me.",
    "risk_2": "I am concerned that the product I receive will not match or will differ from what I ordered.",
    "risk_3": "I am concerned about unexpected additional costs, such as shipping fees, taxes, or other charges.",
    "risk_4": "I am concerned that my personal data is not secure when using a proxy buying service.",
    "risk_5": "I feel that the purchasing process through a proxy buying service is time-consuming and inefficient.",
    "risk_6": ("I am concerned about delays, order cancellations, or complications arising "
        "during the purchasing process."),
    "seller_1": "When using a proxy buying service, the seller/admin is always willing to answer my questions.",
    "seller_2": ("When using a proxy buying service, the responses given by the seller/admin "
        "are relevant to my questions."),
    "seller_3": "The seller/admin has good knowledge of the products being offered.",
    "seller_4": "Explanations from the seller/admin help me better understand the products being offered.",
    "seller_5": "The information provided by the seller/admin is helpful in supporting my purchasing decisions.",
    "seller_6": "The solutions or advice given by the seller/admin feel personalized and relevant to me.",
    "trust_1": "I believe in the information provided by the seller/admin of the proxy buying service.",
    "trust_2": "I can trust the seller/admin of the proxy buying service I use.",
    "trust_3": "I believe that the seller/admin of the proxy buying service is honest and trustworthy.",
    "trust_4": "I believe that the products I order through the proxy buying service will meet my expectations.",
    "trust_5": ("I believe that I will be able to use products like those offered by the "
        "seller/admin of the proxy buying service."),
    "trust_6": ("I trust that the products I receive will be the same as what was shown or "
        "described by the seller/admin."),
    "engagement_1": "I tend to spend more time browsing the page or social media of the proxy buying service.",
    "engagement_2": "I am willing to become a follower of the proxy buying service account I use.",
    "engagement_3": ("I am interested in following and monitoring the seller's activities, such "
        "as product updates or the latest information."),
    "engagement_4": "I plan to revisit the proxy buying service seller's page or account in the near future.",
    "engagement_5": "I am willing to recommend the proxy buying service seller to friends or others.",
    "engagement_6": "I intend to purchase products again through the proxy buying service in the future.",
    "engagement_7": "I consider the proxy buying service as my primary option when buying products from abroad.",
}
COVS = {"Age": "cov_age_group", "Jenis Kelamin ": "cov_gender",
        "In the past 6–12 months, how often have you used a proxy buying service?": "cov_proxy_buying_frequency"}
COV_FUNCS = {"cov_age_group": {"<18 years old": "under_18", "18–22 years old": "18-22", "23-27 years old": "23-27",
                               "28-32 years old": "28-32", ">32 years old": "over_32"}.get,
             "cov_proxy_buying_frequency": {"Only once": "only_once", "Rarely (2–3 times a year)": "rarely",
                                            "Occasionally (1–2 times every 6 months)": "occasionally",
                                            "Frequently (about once every 1–2 months)": "frequently",
                                            "Very frequently (more than once a month)": "very_frequently"}.get}
NOT_CARRIED = {"Timestamp": "submission time",
               "Have you ever used a purchasing service to buy items from China?": "screening question, all Yes",
               "The most used platform for accessing proxy buying services": "multi-response list"}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)))
    assert list(d.columns[6:]) == list(ITEM_STEMS.values()), "source headers differ from ITEM_STEMS"
    assert list(ITEM_STEMS) == [c for v in BLOCKS.values() for c in v]
    return d.rename(columns={stem: code for code, stem in ITEM_STEMS.items()})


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
