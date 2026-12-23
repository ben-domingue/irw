#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/_/33106577
# DOI: 10.6084/m9.figshare.33106577 (data)
#   Caruso R (2026). Deidentified Quantitative Dataset on Interprofessional Education and Perceived
#   Interprofessional Collaboration among Health Professions Faculty and Educators [Data set]. figshare.
#   (No article located, 2026-12-22.)
# License: CC BY 4.0 (DataCite record of the DOI; the figshare API returned an empty licence field on 2026-12-22)
# Data: sheet "Data" of the public-use workbook, 445 health professions faculty and educators working in Italy or
#   Albania. The 23-item Assessment of Interprofessional Team Collaboration Scale (AITCS-II), 1-5, as three tables
#   by subscale: P1-P8 partnership, C1-C8 cooperation, CO1-CO7 coordination. `item` is the source column name.
#   Unanswered items are blank and dropped.
# Covariates: working country, age group, profession group, prior interprofessional-education experience, academic
#   role (all already grouped by the depositor). Not carried: public_id (id is the row index), experience and
#   teaching-hour groups, the 0-100 self-rated knowledge item, the answered-item count and the four scores.
# Screens: 6 straightliners; 4 repeated answer rows over the 23 items (rows with blanks included).
# PII: none; 8 text columns examined, all grouped categories and a random public id.
# Item text: not shipped -- codes only; AITCS-II is a third-party instrument (Orchard et al.).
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
URL = "https://ndownloader.figshare.com/files/67069610"
N_ROWS = 445
EXPECTED_DUP_ROWS = 4
EXPECTED_STRAIGHTLINERS = 6
ID_COL = None
P = "caruso_2026_aitcs_"
BLOCKS = {P + "partnership": [f"P{i}" for i in range(1, 9)], P + "cooperation": [f"C{i}" for i in range(1, 9)],
          P + "coordination": [f"CO{i}" for i in range(1, 8)]}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {"working_country": ("cov_country", None),
        "age_group": ("cov_age_group", {"<40": "under_40", "40-54": "40-54", "55-64": "55-64", "65+": "65_plus"}),
        "profession_group": ("cov_profession", {"Physician": "physician", "Nurse": "nurse",
                                                "Other specified health profession": "other_health_profession",
                                                "Other/unspecified": "other_or_unspecified"}),
        "ipe_experience": ("cov_ipe_experience", {"Yes": "yes", "No": "no"}),
        "academic_role": ("cov_academic_role", {"Senior": "senior", "Junior": "junior"})}
DERIVED = {}
NOT_CARRIED = {"public_id": "random public identifier", "work_experience_group": "years of experience, grouped",
               "annual_teaching_hours_group": "teaching hours, grouped",
               "ipe_knowledge_0_100": "single self-rated knowledge item", "aitcs_items_answered": "answered-item count",
               "score_partnership": "subscale score", "score_cooperation": "subscale score",
               "score_coordination": "subscale score", "score_aitcs_total": "total score"}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), sheet_name="Data")
    d["age_group"] = d["age_group"].str.replace("\u2013", "-")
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
