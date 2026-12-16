#!/usr/bin/env python3
# Source: https://zenodo.org/records/23384922
# DOI: 10.5281/zenodo.23384922 (data)
#   Saputra, N., & Suryanto, R. I. (2026). AI Adoption and Ambidextrous Leadership as Strategic Antecedents of Supply
#   Chain Resilience [Data set]. Zenodo. (No article located.)
# License: CC BY 4.0 (Zenodo record)
# Data: one workbook, sheet "Merged tables": 156 Indonesian employees involved in operations, supply chain or digital
#   technology, items on 1-5. Three blocks named in the record's abstract, one table each: AI adoption (AIA, 8 items),
#   ambidextrous leadership (AML, 14), supply chain resilience (SCR, 4). An eight-item SGR block is not named anywhere
#   in the deposit and is left out.
# Covariates: birth year, gender (stored 0/1, labels not given: kept as the codes).
# Screens: 15 straightliners over the shipped items; 13 repeated answer rows: 12 uniform strings and one
#   varied pair (rows 105 and 133).
# PII: none (a sister deposit from the same project carries e-mail addresses and was skipped; this one has none).
# Item text: not shipped -- the deposit holds codes only.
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
URL = ("https://zenodo.org/api/records/23384922/files/LA01%20STUDI%20TEKNOLOGI%20AI%20PADA%20RANTAI%20PASOK%20"
       "KELOMPOK%201%20LA86%20(DATA%20ANSWER).xlsx/content")
N_ROWS = 156
EXPECTED_DUP_ROWS = 13
EXPECTED_STRAIGHTLINERS = 15
ID_COL = None
P = "saputra_2026_aisc_"
BLOCKS = {P + "ai_adoption": [f"AIA{i:02d}" for i in range(1, 9)],
          P + "ambidextrous_lead": [f"AML{i:02d}" for i in range(1, 15)],
          P + "sc_resilience": [f"SCR{i:02d}" for i in range(1, 5)]}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {"birth_year": ("cov_birth_year", None), "gender": ("cov_gender_code", None)}
DERIVED = {}
NOT_CARRIED = {**{f"SGR{i:02d}": "SGR block, not defined in the deposit" for i in range(1, 9)},
               "industry": "firm industry code (labels not given)",
               "scope": "firm service scope code (labels not given)",
               "employees": "firm size code (labels not given)", "position": "job position code (labels not given)"}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), sheet_name="Merged tables")
    d.columns = ["birth_year", "gender", "industry", "scope", "employees", "position"] + list(d.columns[6:])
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
