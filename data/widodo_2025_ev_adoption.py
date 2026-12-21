#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/How_Adoption_of_EV_in_Developing_Country_can_be_Effective_Indonesia_s_Case_Questionnaire_Data_xlsx/29315747
# DOI: 10.6084/m9.figshare.29315747.v1 (data)
#   Widodo, R. (2025). How Adoption of EV in Developing Country can be Effective? Indonesia's Case (Questionnaire Data)
#   [Data set]. figshare.
# License: CC BY 4.0 (DataCite record; the figshare API returns no licence)
# Data: tabulasi.xlsx, 986 respondents from all 38 Indonesian provinces, online survey, 29 items on 1-7. Seven blocks
#   named in the record's description, one table each: environmental awareness (EA), consumer expectations (CE), threat
#   appraisal (TA), coping appraisal (CA), green brand image (GB), policy maker incentives (PM), EV adoption (AD).
# Covariates: none in the file.
# Screens: 0 straightliners; 0 repeated answer rows.
# PII: none.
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
URL = "https://ndownloader.figshare.com/files/55372937"
N_ROWS = 986
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "widodo_2025_ev_"
PARTS = [("EA", "env_awareness", 4), ("CE", "consumer_expectations", 7), ("TA", "threat_appraisal", 4),
         ("CA", "coping_appraisal", 3), ("GB", "green_brand_image", 4), ("PM", "policy_incentives", 3),
         ("AD", "adoption", 4)]
BLOCKS = {P + name: [f"{p}_{i}" for i in range(1, n + 1)] for p, name, n in PARTS}
PERMITTED = {k: [1, 2, 3, 4, 5, 6, 7] for k in BLOCKS}
RECODE = {}
COVS = {}
DERIVED = {}
NOT_CARRIED = {}


def load():
    return pd.read_excel(io.BytesIO(get(URL)))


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
