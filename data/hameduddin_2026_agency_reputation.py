#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/GV7HCI
# DOI: 10.7910/DVN/GV7HCI (data)
#   Hameduddin, T. (2026). Bureaucratic Reputation and Trust in Times of Crisis: A Cross-Country Study [Data set].
#   Harvard Dataverse.
# License: CC0 1.0 (Dataverse record)
# Data: Data.tab (Stata original), YouGov panel survey in Hong Kong, Singapore and Taiwan, November 2020, 1,566 people.
#   Five agreement items (1-5) about the national health agency, whose name changes by country. The sample was split in
#   wave 1: split 1 answered these items in wave 1 (10-16 Nov), split 2 in wave 2 (20-23 Nov), so each person answers
#   them once. The Q*_MERGED columns are the author's stack of the same answers and are not used. 1,413 people answered;
#   the other 153 belong to split 2 and did not answer wave 2.
# resp: 6 = "Prefer not to say" set to missing, as in the author's Code.do.
# Not shipped: Q2_1..Q2_3, Q3, Q4 (performance information use, COVID-19 handling, satisfaction, trust, contact): five
#   single questions on different constructs and formats.
# date: interview start of the wave in which the items were answered, Unix seconds.
# Covariates: country, gender, age, employment status, work sector, sample split, with the deposited labels.
# PII: YouGov panel id, person id and case id replaced by the row index; district / city / region codes, birth year,
#   race, income, education and language columns not carried.
# Item text: not shipped -- the Stata variable labels carry the wording (and value labels the options), but the items
#   follow a published reputation scale and no reuse terms were found (silence holds).
import io
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)

URL = "https://dataverse.harvard.edu/api/access/datafile/14494469?format=original"
GENDER = {1: "male", 2: "female"}
COUNTRY = {"HK": "Hong Kong", "SG": "Singapore", "TW": "Taiwan"}
SECTOR = {1: "private", 2: "public", 3: "nonprofit", 97: "other"}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-batch/1.0 (research)"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def ship(name, t, lo, hi):
    """t: id, item, resp, optional wave/date, cov_*; drops missing, checks range, QCs, writes"""
    t = t.dropna(subset=["resp"]).copy()
    assert (t["resp"] % 1 == 0).all() and t["resp"].between(lo, hi).all(), (name, sorted(t["resp"].unique()))
    t["resp"] = t["resp"].astype(int)
    key = [c for c in ("id", "wave", "item") if c in t]
    assert not t.duplicated(key).any(), name
    front = [c for c in ("id", "item", "resp", "wave", "date") if c in t]
    t = t[front + [c for c in t if c.startswith("cov_")]].sort_values(key)
    fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
    assert not fails, (name, fails)
    t.to_csv(OUT / f"{name}.csv", index=False)
    print(name, len(t), t["id"].nunique(), t["item"].nunique())


def main():
    import pyreadstat
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".dta") as f:
        f.write(fetch(URL).getvalue()); f.flush()
        d, m = pyreadstat.read_dta(f.name, disable_datetime_conversion=True)
    assert len(d) == 1566 and d["person_id"].is_unique
    w1, w2 = ([f"Q1_{i}_W{w}" for i in range(1, 6)] for w in (1, 2))
    in1, in2 = d[w1].notna().any(axis=1), d[w2].notna().any(axis=1)
    assert not (in1 & in2).any() and in1.sum() == 789 and in2.sum() == 624
    o = pd.DataFrame({"id": range(1, len(d) + 1)})
    ms = d["starttime_W1"].where(in1, d["starttime_W2"])
    epoch = (pd.Timestamp("1970-01-01") - pd.Timestamp("1960-01-01")).total_seconds()
    o["date"] = (ms / 1000 - epoch).round()
    o["cov_country"] = d["country_code"].map(COUNTRY)
    o["cov_gender"] = d["gender"].map(GENDER)
    o["cov_age"] = d["age"].astype(int)
    emp = m.variable_value_labels["employment_status"]
    o["cov_employment"] = d["employment_status"].map(emp)
    o["cov_work_sector"] = d["work_sector_APAC"].map(SECTOR)
    o["cov_sample_split"] = d["Sample_Split"].astype(int)
    assert o[["cov_country", "cov_gender", "cov_employment"]].notna().all().all()
    items = []
    for i, (a, b) in enumerate(zip(w1, w2), 1):
        o[f"Q1_{i}"] = d[a].where(in1, d[b]).replace(6, float("nan"))
        items.append(f"Q1_{i}")
    o = o[in1 | in2]
    o["date"] = o["date"].astype(int)
    t = o.melt(id_vars=[c for c in o if c not in items], value_vars=items, var_name="item", value_name="resp")
    ship("hameduddin_2026_agency_reputation", t, 1, 5)


if __name__ == "__main__":
    main()
