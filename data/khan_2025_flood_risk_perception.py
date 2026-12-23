#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/_/28545959
# DOI: 10.6084/m9.figshare.28545959 (data)
#   Khan MA, Zia A, Merill S, Koliba C, Soares R, Shrum TR, Quainoo R, Balerna J (2025). What shapes flood risk
#   perception? A comparative study of individual perception compared with FEMA flood risk maps in the U.S.
#   [Data set]. figshare. (No article DOI is recorded on the deposit; none located, 2026-12-22.)
# License: CC BY 4.0 (DataCite record of the DOI; the figshare API returned an empty licence field on 2026-12-22)
# Data: sheet "Relevant survey data", 780 US adults recruited on Prolific (National Water Hazard Risk Perception
#   survey). Protection-motivation blocks rated 1-10, one table each, named by the source prefix: percSev_ (7,
#   perceived severity), percSelfEff_ (10, perceived self-efficacy), percRespEff_ (6, perceived response efficacy).
#   `item` is the source column name. Responses ship as stored (percRespEff_evacMoreDangerousTh is worded against
#   evacuation).
# Covariates: age in years; gender (1 male, 2 female, 3 other per the field list; 4 rows coded 4, which the list does
#   not define, are set to missing).
# Not carried: OBJECTID, ID and prolificID (id is the row index, never a hash of the Prolific id); flood experience
#   questions and the four single risk ratings; education, income, children, politics, home location answers;
#   the mapped flood zone; factor scores and the risk-gap class.
# Screens: 2 straightliners; 0 repeated answer rows over the 23 items.
# PII: the Prolific participant id is dropped (platform id: replaced by the row index, 2026-09-20 ruling). The one
#   free-text column (firstHandExpLocationText, a place description) is not carried. 3 text columns examined.
# Item text: not shipped -- the deposit's field list paraphrases most stems; the questionnaire itself is not in it.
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
URL = "https://ndownloader.figshare.com/files/52848689"
N_ROWS = 780
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 2
ID_COL = None
P = "khan_2025_flood_"
PRE = {"percSev_": "severity", "percSelfEff_": "self_efficacy", "percRespEff_": "response_efficacy"}
BLOCKS = {}
PERMITTED = {}
RECODE = {}
COVS = {"age": ("cov_age", None), "gender": ("cov_gender", {1: "male", 2: "female", 3: "other"})}
DERIVED = {}
NOT_CARRIED = {}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), sheet_name="Relevant survey data")
    for pre, name in PRE.items():
        BLOCKS[P + name] = [c for c in d.columns if c.startswith(pre)]
        PERMITTED[P + name] = list(range(1, 11))
    assert [len(v) for v in BLOCKS.values()] == [7, 10, 6], BLOCKS
    print("gender code 4 set to missing:", int((d["gender"] == 4).sum()))
    d.loc[d["gender"] == 4, "gender"] = None
    items = {c for v in BLOCKS.values() for c in v}
    for c in d.columns:
        if c not in items and c not in COVS:
            NOT_CARRIED[c] = ("platform or record identifier" if c in ("OBJECTID", "ID", "prolificID")
                              else "single question, background answer or derived score")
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
