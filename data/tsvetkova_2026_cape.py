#!/usr/bin/env python3
# Source: https://zenodo.org/records/24313886
# DOI: 10.5281/zenodo.24313886 (data)
#   Tsvetkova, N., Tenenbaum, H., Milciuviene, S., Widawska, E., Pawlik, S., Sikorskaya, I., Porto, M., Haralampiev,
#   K., Getova, A., Barrett, M., & Nel, J.-H. (2026). (SPSS Dataset) The relationship between personal values and
#   intercultural competence: a multinational quantitative study [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: "00 CAPEFile 20_12_25 no missing data.sav", 962 high-school and university students from Bulgaria, Lithuania,
#   Poland, Ukraine and Argentina. Twelve tables, one per block of the questionnaire, named from the item wording in
#   the .sav variable labels:
#   - personal values (q2d_*, 57 portrait items on 1-6 "Not like me at all" - "Very much like me"; q2d_22 and q2d_43, two
#     attention checks every respondent passed, are left out);
#   - eleven competence/participation blocks scored as stored (1 = the most endorsing option, e.g. "Very much like
#     me", "Very well", "Very likely", "I would certainly do this"): interest in other cultures (q68), respect (q72),
#     civic-mindedness (q77), skills for political action (q83), empathy (q89), adaptability (q94), communication
#     skills (q100), student participation (q114), civic participation (q119), illegal protest (q126), voting and
#     political information (q129).
#   The starred reverse-coded copies (q68_68a etc., q114r etc.), the device and online-activity frequency items
#   (q67, q107, q110) and the scale scores are left out.
# Covariates: country, sample (high school / university), gender, birth year.
# Screens: 0 straightliners; 0 repeated answer rows.
# PII: none. Q63 (free-text place of residence) is left out.
# Item text: not shipped -- the item wording is in the .sav variable labels (truncated in places).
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
URL = ("https://zenodo.org/api/records/24313886/files/00%20CAPEFile%2020_12_25%20no%20missing%20data.sav/content")
N_ROWS = 962
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "tsvetkova_2026_"
_RF = [('q68', 'interest_cultures', 68, 71), ('q72', 'respect', 72, 76), ('q77', 'civic_mindedness', 77, 82), ('q83', 'political_action_skills', 83, 88), ('q89', 'empathy', 89, 93), ('q94', 'adaptability', 94, 99), ('q100', 'communication_skills', 100, 106), ('q114', 'student_participation', 114, 118), ('q119', 'civic_participation', 119, 125), ('q126', 'illegal_protest', 126, 128), ('q129', 'voting_information', 129, 136)]
PVQ = [f"q2d_{i}" for i in range(2, 61) if i not in (22, 43)]
BLOCKS = {P + "personal_values": PVQ,
          **{P + name: [f"{pre}_{i}" for i in range(a, b + 1)] for pre, name, a, b in _RF}}
_SC = {"personal_values": 6, "interest_cultures": 5, "respect": 5, "empathy": 5, "adaptability": 5}
PERMITTED = {k: list(range(1, _SC.get(k[len(P):], 4) + 1)) for k in BLOCKS}
RECODE = {}
COVS = {"country": ("cov_country", {1: "Bulgaria", 2: "Lithuania", 3: "Poland", 4: "Ukraine",
                                    5: "United Kingdom", 6: "Argentina"}),
        "sample": ("cov_sample", {1: "university", 2: "high school"}),
        "Q1": ("cov_gender", {1: "male", 2: "female", 3: "non-binary"}),
        "Q61_2": ("cov_birth_year", None)}
DERIVED = {}
NOT_CARRIED = {}


def load():
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(get(URL))
        f.flush()
        d, _ = pyreadstat.read_sav(f.name)
    keep = [c for v in BLOCKS.values() for c in v] + list(COVS)
    # everything else (reverse-coded copies, other single questions, scale scores, dates, free text) is left out
    d = d[keep].copy()
    for c in COVS:
        d[c] = d[c].astype("Int64")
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
