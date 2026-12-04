#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/nfbk9yp92y
# DOI: 10.17632/nfbk9yp92y (data)
#   Nguyen Quynh H (2024). Hanoi residents: Locals_Migrants and expectation, place attachment, behavioural
#   intention [Data set]. Mendeley Data, v1.
# License: CC BY 4.0 (Mendeley record)
# Data: Data set_Original.xlsx, sheet "Total original answers (n = 931": 931 residents of Hanoi and nearby
#   provinces, interviewed May-June 2022. Items are headers of the form "[PAk. stem](1=Totally disagree;
#   7=Totally agree)", 1-7; `item` is the code PAk. The deposit numbers every item PA, so the blocks are cut by
#   content: PA1-20 place attachment (identity, dependence, affect and social bonding stems), PA21-26 + PA31a
#   place experiences, PA27-31 future expectations, PA32-35 satisfaction with life in the place, PA36-39
#   intention to leave, PA40-42 voice behaviour. PA31a repeats PA26's stem word for word and is kept as
#   deposited, in the experience table.
# Covariates: born here vs migrated (A1a), years lived here (A1b; "Local-born" and "<1" -> missing,
#   "3 thang" (3 months) -> 0.25), sense of belonging
#   (A2) and chose by attributes (A3), age group, gender, likes sport, likes travelling, COVID vaccine doses,
#   ever infected, perceived COVID consequences (single 1-7 item), the three most negative COVID impacts (codes
#   1-11 from the header), education. Labels from the deposit's own headers.
#   Dropped: data-entry time and interview date; Place of survey taking (district), Area (province) and Area.1
#   (area code): geographic, not carried in any form; A4 and A5 (free-text recollections of experiences and
#   events in the city).
# Screens: 15 pairs of rows give identical answers to all 43 items. Each pair shares an interview date and
#   district with different data-entry times: one paper form entered twice. Where the pair also agrees on age,
#   gender and education, the later entry is dropped; where it does not (5 pairs), both rows are dropped, since
#   which demographics belong to the form cannot be told. 20 rows dropped, pinned below; no straightliners.
# PII: none carried.
# Item text: not shipped -- English stems and 1/7 anchors are the headers, but PA1-20 assemble published
#   place-attachment scales (Williams & Vaske 2003 plus social-bonding/affect items whose terms are not established).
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
URL = "https://data.mendeley.com/public-files/datasets/nfbk9yp92y/files/2629b1f4-ac66-423a-a0a5-678220dc411b/file_downloaded"
N_ROWS = 911
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
PA = [f"PA{i}" for i in range(1, 43)] + ["PA31a"]
BLOCKS = {"nguyen_2024_place_attachment": [f"PA{i}" for i in range(1, 21)],
          "nguyen_2024_place_experience": [f"PA{i}" for i in range(21, 27)] + ["PA31a"],
          "nguyen_2024_place_future_expectation": [f"PA{i}" for i in range(27, 32)],
          "nguyen_2024_place_satisfaction": [f"PA{i}" for i in range(32, 36)],
          "nguyen_2024_intention_to_leave": [f"PA{i}" for i in range(36, 40)],
          "nguyen_2024_place_voice": [f"PA{i}" for i in range(40, 43)]}
RANGES = {k: (1, 7) for k in BLOCKS}
COVS = {"A1a": "cov_born_here", "A1b": "cov_years_lived_here", "A2": "cov_sense_of_belonging",
        "A3": "cov_chose_by_attributes", "Age": "cov_age_group", "Gender": "cov_gender",
        "Sport": "cov_likes_sport", "Travel": "cov_likes_travelling", "Vaccine": "cov_covid_vaccine_doses",
        "Infected": "cov_covid_infected", "CovidConseq": "cov_covid_consequences",
        "Issue1": "cov_covid_impact_1", "Issue2": "cov_covid_impact_2", "Issue3": "cov_covid_impact_3",
        "Education": "cov_education"}
YESNO = {0: "no", 1: "yes"}
ISSUES = {1: "physical_health", 2: "work", 3: "income", 4: "education_study", 5: "travelling", 6: "mental_health",
          7: "connection_to_family", 8: "connection_to_friends", 9: "connection_to_nature", 10: "love",
          11: "self_development_opportunities"}
COV_FUNCS = {"cov_born_here": {1: "born_here", 2: "migrated"}.get,
             "cov_sense_of_belonging": YESNO.get, "cov_chose_by_attributes": YESNO.get,
             "cov_age_group": {1: "16_25", 2: "26_35", 3: "36_45", 4: "46_55", 5: "over_55"}.get,
             "cov_gender": {1: "female", 2: "male"}.get, "cov_likes_sport": YESNO.get,
             "cov_likes_travelling": YESNO.get, "cov_covid_infected": YESNO.get,
             "cov_covid_impact_1": ISSUES.get, "cov_covid_impact_2": ISSUES.get, "cov_covid_impact_3": ISSUES.get,
             "cov_education": {1: "bachelor", 2: "baccalaureate", 3: "diploma", 4: "postgraduate",
                               5: "below_high_school"}.get}
NOT_CARRIED = {"Time of data input": "data-entry timestamp", "Date of survey interviewing": "interview date",
               "Place of survey taking": "district (geographic, dropped)", "Area": "province (geographic, dropped)",
               "Area.1": "area code (geographic, dropped)", "A4": "free-text recollections of experiences",
               "A5": "free-text recollections of events"}
DUP_PAIRS = 15
DROP_BOTH = 5


def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name=0)
    ren = {}
    for c in d.columns:
        s = str(c).strip()
        m = re.match(r"\[(PA\d+a?)\.", s)
        if m:
            ren[c] = m.group(1)
    fixed = {"A1a.": "A1a", "A1b.": "A1b", "A2.": "A2", "A3.": "A3", "A4.": "A4", "A5.": "A5", "Age": "Age",
             "Gender": "Gender", "Do you like sport": "Sport", "Do you like travelling": "Travel",
             "How many shots": "Vaccine", "Have you ever been infected": "Infected",
             "How likely would you think": "CovidConseq", "Please indicate 3 issues": "Issue1",
             "Education level": "Education"}
    for c in d.columns:
        for k, v in fixed.items():
            if str(c).startswith(k):
                ren[c] = v
    ren["Unnamed: 62"] = "Issue2"
    ren["Unnamed: 63"] = "Issue3"
    d = d.rename(columns=ren)
    assert sorted(c for c in d.columns if c.startswith("PA")) == sorted(PA), "item set"
    a1b = d["A1b"].astype(str).str.strip()
    d["A1b"] = pd.to_numeric(a1b.replace({"Local-born": None, "<1": None, "3 tháng": "0.25"}))
    # one paper form entered twice: identical answers to all 43 items
    key = d[PA].astype(str).agg("|".join, axis=1)
    groups = [g for _, g in d.groupby(key) if len(g) > 1]
    assert len(groups) == DUP_PAIRS and all(len(g) == 2 for g in groups), [len(g) for g in groups]
    drop, both = [], 0
    for g in groups:
        g = g.sort_values("Time of data input")
        if g[["Age", "Gender", "Education"]].nunique().max() == 1:
            drop.append(g.index[1])
        else:
            drop += list(g.index)
            both += 1
    assert both == DROP_BOTH, both
    return d.drop(index=drop).reset_index(drop=True)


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
