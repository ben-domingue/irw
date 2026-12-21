#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/Dataset_for_The_Impact_of_Professional_Development_on_Organizational_Performance_Through_Professional_Appraisal_Incentive_Mechanism_Self-Development_and_Organizational_Culture/35089888
# DOI: 10.6084/m9.figshare.35089888.v1 (data)
#   Run, P. (2026). Dataset for The Impact of Professional Development on Organizational Performance Through
#   Professional Appraisal, Incentive Mechanism, Self-Development, and Organizational Culture [Data set]. figshare.
# License: CC BY 4.0 (DataCite record; the figshare API returns no licence)
# Data: "Kelly. SPSS.sav", 509 university academic staff, items on 1-5. Six blocks named in the title, one table each:
#   professional development (PD, 6), professional appraisal (PA, 5), incentive mechanism (IM, 7), self-development
#   (SD, 5), organisational culture (OC, 6), organisational performance (OP, 5).
# Covariates: gender, age band, education, academic rank, tenure band, discipline -- all stored as codes, the .sav
#   carries no value labels, so kept as the codes.
# Screens: 29 straightliners; 27 repeated answer rows: 25 uniform strings and two adjacent varied
#   pairs (rows 153-154, 298-299).
# PII: none.
# Item text: not shipped -- the deposit holds codes only.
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
URL = "https://ndownloader.figshare.com/files/71777038"
N_ROWS = 509
EXPECTED_DUP_ROWS = 27
EXPECTED_STRAIGHTLINERS = 29
ID_COL = "序号"
P = "run_2026_"
PARTS = [("PD", "prof_development", 6), ("PA", "prof_appraisal", 5), ("IM", "incentive_mechanism", 7),
         ("SD", "self_development", 5), ("OC", "org_culture", 6), ("OP", "org_performance", 5)]
BLOCKS = {P + name: [f"{p}{i}" for i in range(1, n + 1)] for p, name, n in PARTS}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {"Gender": ("cov_gender_code", None), "Age": ("cov_age_band_code", None),
        "HighestEducationLevel": ("cov_education_code", None), "AcademicRank": ("cov_academic_rank_code", None),
        "TenureatCurrentInstitution": ("cov_tenure_band_code", None),
        "PrimaryAcademicDiscipline": ("cov_discipline_code", None)}
DERIVED = {c: "block total" for c in ["TotalPD", "TotalPA", "TotalMI", "TotalSD", "TotalOC", "TotalOP"]}
NOT_CARRIED = {}


def load():
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(get(URL))
        f.flush()
        d, _ = pyreadstat.read_sav(f.name)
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
