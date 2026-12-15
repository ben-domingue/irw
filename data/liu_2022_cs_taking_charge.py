#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.21687062 (Frontiers supplementary Data Sheet 2)
# DOI: 10.3389/fpsyg.2022.938762
#   Liu J-N, Hou Y-Z, Wang J, Fu P, Xia C-Z (2022). How does leaders' information-sharing behavior affect subordinates'
#   taking charge behavior in public sector? A moderated mediation effect. Frontiers in Psychology 13:938762.
# License: CC BY 4.0 (figshare record)
# Data: one xlsx, 200 Chinese civil servants, online survey. 34 items in four blocks, headers are the English stems,
#   each block numbered from 1: leader information-sharing behaviour (12 items; work 1-6, family 7-12), emotional trust
#   in the leader (5), public service motivation (8), taking charge behaviour (9). Responses are stored as 1/3/5/7/9 in
#   every item (five categories); shipped as stored, permitted set {1,3,5,7,9}.
#   `item` is a code assigned by block and position (lisb_1..lisb_12, et_1.., psm_1.., tcb_1..); ITEM_STEMS ties each
#   code to its source header and the script asserts the headers. The 10th leader item is headed with a second copy of
#   item 9's stem ("9. My leader tells me how he/she deals with family-related issues"); pandas reads it as "...issues.1".
#   It is shipped as lisb_10 with that caveat, not guessed.
# Covariates: none carried. gender, age, education level, position level, working age, region and nature of job are
#   integer codes with no labels in the deposit.
# Screens: 8 straightliners; 6 repeated answer rows (9 rows share their string with another) -- uniform strings and two pairs (rows 10/136 answer 1 to the 17
#   leader items and 9 to the rest; rows 147/195 answer 9 except 5 on the six family-information items). Kept.
# PII: none.
# Item text: not shipped -- English stems are the headers, but the scales are adapted from published instruments
#   (public service motivation, taking charge) with no reuse terms checked; the 10th leader item's stem is missing.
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
URL = "https://ndownloader.figshare.com/files/38459960"
N_ROWS = 200
EXPECTED_DUP_ROWS = 6
EXPECTED_STRAIGHTLINERS = 8
ID_COL = "NO."
P = "liu_2022_cs_"
PARTS = [("lisb", "leader_info_sharing", 12), ("et", "emotional_trust", 5), ("psm", "public_service_motiv", 8),
         ("tcb", "taking_charge", 9)]
BLOCKS = {P + name: [f"{p}_{i}" for i in range(1, n + 1)] for p, name, n in PARTS}
PERMITTED = {k: [1, 3, 5, 7, 9] for k in BLOCKS}
RECODE = {}
COVS = {}
DERIVED = {}
NOT_CARRIED = {c: "integer code with no labels in the deposit" for c in
               ["gender", "age", "education level ", "position level", "working age", "region", "nature of job"]}
HEADER_STARTS = (["1.My leader will let me know", "2.My leader always informs", "3. My leader will give",
                  "4. My leader will inform me of the future", "5. My leader will inform me of the work",
                  "6. My leader always informed", "7. My leader will tell me major", "8. My leader shares his/her family chores",
                  "9. My leader tells me how", "9. My leader tells me how", "11. My leader shares his/her family plans",
                  "12. My leader often tells"]
                 + ["1. I am free", "2. I could discuss", "3. If I can't", "4. When I tell", "5. I think there is"]
                 + ["1. Meaningful", "2. It's important", "3. I think it is", "4. In my opinion", "5. I feel sad",
                    "6. I get angry", "7. I am willing to make", "8. I am willing to sacrifice"]
                 + ["1. I will try my best", "2. I will try to change", "3. I will try to introduce improved",
                    "4. I will try to establish", "5. In order to", "6. I will try to correct", "7. I will try to eliminate",
                    "8. I will try to propose", "9. I will try to introduce new"])


def load():
    d = pd.read_excel(io.BytesIO(get(URL)))
    src = list(d.columns[8:])
    codes = [c for v in BLOCKS.values() for c in v]
    assert len(src) == len(codes) == len(HEADER_STARTS)
    for h, s in zip(src, HEADER_STARTS):
        assert str(h).startswith(s), (h, s)
    return d.rename(columns=dict(zip(src, codes)))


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
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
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
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs) | set(DERIVED)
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
