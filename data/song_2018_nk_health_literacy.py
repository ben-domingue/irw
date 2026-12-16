#!/usr/bin/env python3
# Source: https://plos.figshare.com/articles/dataset/Health_literacy_and_use_of_preventive_health_services_among_North_Korean_defectors_in_the_Republic_of_Korea/6710732
# DOI: 10.1371/journal.pone.0195964 (article; data is supplement S3)
#   Song, I. G., Lee, H., Yi, J., Kim, M. S., Kawachi, I., & Park, S. M. (2018). Health literacy and use of preventive
#   health services among North Korean defectors in the Republic of Korea. PLOS ONE, 13(6), e0195964.
# License: CC BY 4.0 (PLOS supplement)
# Data: pone.0195964.s003.xls, 399 adult North Korean defectors, a 12-item health literacy test (vocabulary,
#   comprehension and calculation) marked O (correct) / X (incorrect), recoded 1 / 0; the deposit's vocabulary,
#   comprehension and total scores are the counts of O in 398 of 399 rows (row 102 has a vocabulary score of 2
#   with no vocabulary item marked O; items kept as marked).
# Covariates: influenza vaccination, health check-up, age, gender, marital status, years in South Korea.
# Screens: 147 uniform rows (a ceiling: nearly all are all-correct); 313 repeated answer rows, expected with 12
#   binary items and a ceiling (146 uniform, 167 varied rows sharing a few common error patterns).
# PII: none.
# Item text: not shipped -- the test items are in the article's supplement S1/S2 (Korean); not checked.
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
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://ndownloader.figshare.com/files/12241766"
N_ROWS = 399
EXPECTED_DUP_ROWS = 313
EXPECTED_STRAIGHTLINERS = 147
ID_COL = "ID"
ITEMS = ["I_1_1", "I_2_1_1", "I_2_2_1", "I_2_3_1", "I_2_4_1", "I_3_1", "I_4_1", "I_5_1", "I_6_1", "I_7_1", "I_8_1",
         "I_9_1"]
BLOCKS = {"song_2018_nk_health_literacy": ITEMS}
PERMITTED = {k: [0, 1] for k in BLOCKS}
RECODE = {}
YN = {"Yes": "yes", "No": "no"}
COVS = {"flu": ("cov_flu_vaccinated", YN), "checkup": ("cov_health_checkup", YN), "Age": ("cov_age", None),
        "Gender": ("cov_gender", {"Male": "male", "Female": "female"}),
        "Marital_status": ("cov_marital", {"Together": "together", "Single": "single"}),
        "Duration in ROK (year)": ("cov_years_in_korea", None)}
DERIVED = {c: "count of correct answers" for c in ["Vocabulary score", "Comprehension and calculation Score",
                                                  "Total score"]}
NOT_CARRIED = {"Duration of stay in abroad (year)": "years spent in a third country (11 missing)"}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)))
    d = d.rename(columns={"Influ_vac_rate ": "flu", "Health check-up": "checkup"})
    for c in ("flu", "checkup"):
        d[c] = d[c].replace(".", pd.NA)
    for c in ITEMS:
        assert d[c].isin(["O", "X"]).all(), c
        d[c] = d[c].map({"O": 1, "X": 0})
    # one respondent (row 102) has vocabulary score 2 with no vocabulary item marked O
    assert (d[ITEMS].sum(axis=1) != d["Total score"]).sum() == 1
    return d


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
