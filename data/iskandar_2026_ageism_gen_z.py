#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/_/33136064
# DOI: 10.6084/m9.figshare.33136064 (data)
#   Iskandar K (2026). Together against ageism- Gen-Z perspective- Dataset- Multinational [Data set]. figshare.
#   (No article located, 2026-12-22.)
# License: CC BY 4.0 (DataCite record of the DOI; the figshare API returned an empty licence field on 2026-12-22)
# Data: one Google Forms export in English, 3,642 submissions from university students, November 2023 to July
#   2026, mostly from Egypt, Jordan, Palestine, Bahrain, Bangladesh, Oman, Saudi Arabia and Nigeria. Three tables:
#   faq -- 12 true/false statements headed "Palmore's Facts on Aging Quiz (FAQ1)". Shipped as answered: 1 = True,
#     0 = False. They are NOT scored for correctness (the deposit gives no key).
#   ageism_attitudes -- 28 statements headed "cultural and gendered ageism", strongly disagree 1 to strongly
#     agree 5, as answered; the list mixes pro- and anti-ageist wording and nothing is reversed.
#   ageist_behaviors -- 17 behaviours toward old people, never 1 / sometimes 2 / usually 3.
#   The headers are the full stems, so `item` is a code made from the block and the column's position in the form
#   (faq_01..12, att_01..28, beh_01..17); the script asserts each block's header prefix and size.
# Rows: 12 submissions repeat an earlier submission in every answer, demographics included, and are dropped as
#   repeat submissions (3,630 kept).
# Covariates: age, gender, country (free text; spelling, case and script variants merged, e.g. "Irak", "Iraq, Baghdad",
#   "Kuwaiti" and two entries in Arabic script), urban/rural, faculty type.
#   Not carried: Timestamp, the consent tick-boxes, household size questions, two background questions and the
#   one-item definition of ageism.
# Screens (after the drop): 94 rows repeat another row over the 57 items; 0 rows give one value to all 57.
#   239 respondents give one answer to all 28 attitude statements although they point both ways.
# PII: none; 9 text columns examined (closed choices, and Country as free text). No names, emails or dates of birth.
# Item text: not shipped -- the headers are the stems, but the FAQ is Palmore's and the 17 behaviours match the
#   Relating to Old People Evaluation (Cherry & Palmore); third-party, rights not established. The 28 attitude
#   statements look study-authored and could ship later on their own.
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
URL = "https://ndownloader.figshare.com/files/67167572"
N_ROWS = 3630
EXPECTED_DUP_ROWS = 94
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "iskandar_2026_"
BLOCKS = {P + "aging_facts_quiz": [f"faq_{i:02d}" for i in range(1, 13)],
          P + "ageism_attitudes": [f"att_{i:02d}" for i in range(1, 29)],
          P + "ageist_behaviors": [f"beh_{i:02d}" for i in range(1, 18)]}
PERMITTED = {P + "aging_facts_quiz": [0, 1], P + "ageism_attitudes": [1, 2, 3, 4, 5], P + "ageist_behaviors": [1, 2, 3]}
RECODE = {}
AGREE = {"Strongly disagree": 1, "Disagree": 2, "Neutral": 3, "Agree": 4, "Strongly agree": 5}
FREQ = {"Never": 1, "Sometimes": 2, "Usually": 3}
COUNTRY = {"Irak": "Iraq", "İraq": "Iraq", "Itaq": "Iraq", "Iraq, Baghdad": "Iraq", "India": "India",
           "Indian": "India", "Nigerian": "Nigeria", "Yamen": "Yemen", "Kuwaiti": "Kuwait", "Palstiane": "Palestine",
           "سوريا": "Syria", "فلسطين": "Palestine", "Netherlands": "Netherlands"}
COVS = {"Age (in years)": ("cov_age", None),
        "Gender": ("cov_gender", {"Female": "female", "Male": "male"}),
        "country": ("cov_country", None),
        "Living place status ": ("cov_urbanicity", {"Urban": "urban", "Rural": "rural"}),
        "What type of faculty are you studying in ?": (
            "cov_faculty_type", {"Health science (Medecine, Pharmacy,  Dental, Nursing,Public health)": "health_science",
                                 "Social Science  (Sociology,Psychology)": "social_science", "Other": "other"})}
DERIVED = {"Country": "source of cov_country"}
NOT_CARRIED = {}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)))
    rep = d.drop(columns="Timestamp").duplicated()
    print("dropped, repeat submissions:", int(rep.sum()))
    d = d[~rep].reset_index(drop=True)
    f = [c for c in d.columns if c.startswith("Palmore's Facts on Aging Quiz")]
    a = [c for c in d.columns if c.startswith("This section addresses questions about cultural and gendered ageism")]
    b = [c for c in d.columns if c.startswith(" [")]
    assert (len(f), len(a), len(b)) == (12, 28, 17)
    assert list(d.columns[13:]) == f + a + b, "blocks are not contiguous in form order"
    d[f] = d[f].astype(bool).astype(int)
    for c in a:
        d[c] = d[c].map(AGREE)
    for c in b:
        d[c] = d[c].map(FREQ)
    assert d[f + a + b].notna().all().all()
    ren = dict(zip(f + a + b, [c for v in BLOCKS.values() for c in v]))
    d = d.rename(columns=ren)
    c = d["Country"].str.strip()
    c = c.where(c.str[0].str.isupper() | ~c.str.isascii(), c.str.title())
    d["country"] = c.replace(COUNTRY)
    for col in d.columns[:13]:
        if col not in COVS and col not in DERIVED:
            NOT_CARRIED[col] = "timestamp, consent tick-boxes, household or background question"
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
