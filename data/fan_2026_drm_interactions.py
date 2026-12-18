#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35233924
# DOI: 10.6084/m9.figshare.35233924 (data)
#   Fan, H. (2026). SES&inter&affect [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35233924
# License: CC BY 4.0 (stated on the record; figshare API name is null, DataCite rights cc-by-4.0)
# Data: SES&inter&affect.RData (one row per social episode); SES&inter&affect_code.docx is the codebook. wave =
#   order of the episode within the person, as stored.
# Tables: affect (happy, satisfied, frustrated, sad, angry, worried, tired, pain, meaningful, 1 = not at all, 7 =
#   very much), dominance in the interaction (2 items, 1 = the other person, 4 = both equally, 7 = myself),
#   affiliation (2 items, 1 = never, 5 = always)
# Covariates: person level, plus the kind of episode (activity 1-21, time of day, partner), labelled from the
#   codebook.
# PII: none shipped. The .RData keeps the institution name, which the codebook says is left out of the release, so
#   it is dropped here; the participant key is replaced by a row number.
# Item text: not shipped. The codebook gives English glosses of the items, not the Chinese wording asked.
import io
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pyreadr
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)

URL = "https://ndownloader.figshare.com/files/72276550"
PARTNER = {1: "roommate", 2: "friend", 3: "family", 4: "classmate", 5: "boyfriend/girlfriend", 6: "teacher", 7: "stranger"}
ACTIVITY = ["grooming/showering", "commuting", "household chores", "attending classes", "dating", "shopping",
            "resting/napping", "chatting", "using a mobile phone", "eating", "exercising", "studying/homework",
            "watching movies/videos", "playing games", "daydreaming", "phone/video calls",
            "relaxation/meditation", "exams", "part-time work", "student club activities", "other"]
TIME = {1: "morning", 2: "afternoon", 3: "evening"}
COVS = {"age": "cov_age", "subjective_ses": "cov_subjective_ses", "parental_edu": "cov_parental_education",
        "only_child": "cov_only_child", "urban_hukou": "cov_urban_hukou", "weekend": "cov_weekend"}
AFFECT = ["pa_happy", "pa_satisfied", "na_frustrated", "na_sad", "na_angry", "na_worried", "item_tired", "item_pain",
          "item_meaning"]


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-batch/1.0 (research)"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def ship(name, d, items, lo, hi):
    """d: one row per respondent (and wave), with id and cov_*; items: source columns, or {source column: item}"""
    items = items if isinstance(items, dict) else {c: c for c in items}
    keep = [c for c in ("id", "wave", "treat", "cluster_id") if c in d] + [c for c in d if str(c).startswith("cov_")]
    t = d[keep + list(items)].rename(columns=items).melt(id_vars=keep, var_name="item", value_name="resp")
    t["resp"] = pd.to_numeric(t["resp"])
    t = t.dropna(subset=["resp"])
    assert (t["resp"] % 1 == 0).all() and t["resp"].between(lo, hi).all(), (name, sorted(t["resp"].unique()))
    t["resp"] = t["resp"].astype(int)
    key = [c for c in ("id", "wave", "item") if c in t]
    assert not t.duplicated(key).any() and t["id"].nunique() >= 100, name
    front = ["id", "item", "resp"] + [c for c in ("wave", "treat", "cluster_id") if c in t]
    t = t[front + [c for c in t if c.startswith("cov_")]].sort_values(key)
    fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
    assert not fails, (name, fails)
    t.to_csv(OUT / f"{name}.csv", index=False)
    print(name, len(t), t["id"].nunique(), t["item"].nunique())


def main():
    with tempfile.NamedTemporaryFile(suffix=".RData") as f:
        f.write(fetch(URL).getvalue())
        f.flush()
        d = pyreadr.read_r(f.name)["interact"]
    assert len(d) == 69371 and d["participant_id"].nunique() == 8735
    d["id"] = pd.factorize(d["participant_id"])[0] + 1
    d["wave"] = d.groupby("id").cumcount() + 1
    d["cov_gender"] = d["female"].map({0: "male", 1: "female"})
    d["cov_time_of_day"] = d["time_of_day"].map(TIME)
    d["cov_activity"] = d["activity_type"].map(dict(enumerate(ACTIVITY, 1)))
    d["cov_partner"] = d["partner_type"].map(PARTNER)
    for c, new in COVS.items():
        d[new] = d[c].astype(int)
    ship("fan_2026_drm_affect", d, AFFECT, 1, 7)
    ship("fan_2026_drm_dominance", d, ["dom_decide", "dom_lead"], 1, 7)
    ship("fan_2026_drm_affiliation", d, ["aff_warm", "aff_connect"], 1, 5)


if __name__ == "__main__":
    main()
