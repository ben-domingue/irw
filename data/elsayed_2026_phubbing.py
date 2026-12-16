#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/WH9MBC
# DOI: 10.7910/DVN/WH9MBC (data)
#   Elsayed, A. M., Elharony, S. M., & Said, Z. S. (2026). Survey Data on Phubbing & Digital Literacy among University
#   Students [Data set]. Harvard Dataverse.
# License: CC0 1.0 (Dataverse record)
# Data: "Data of digital literacy & phubbing.xlsx", 1,068 Egyptian university students, March-June 2026, items on 1-3
#   (1 = rarely, 2 = sometimes, 3 = always). The deposit's codebook names three scales, one table each: Generic Scale of
#   Phubbing (15 items: NO, IC, SI, PA), Generic Scale of Being Phubbed (22: PN, FI, BP), Digital Literacy Scale after
#   DigComp 2.1 (30: IEM, ICC, CDC, SRU, ISP). Item codes are the deposit's, which number items in administration order.
# Covariates: gender, age band, residence, academic year, smartphone-use duration, daily internet time, technology
#   training -- codes as in the codebook, labelled here.
# Screens: 3 straightliners; 9 repeated answer rows on the 1-3 range: two uniform, the rest four groups, the largest
#   five rows giving one mostly-1/2 pattern.
# PII: none.
# Item text: not shipped -- the codebook names the scales and subscales only.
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
URL = "https://dataverse.harvard.edu/api/access/datafile/14535400"
N_ROWS = 1068
EXPECTED_DUP_ROWS = 9
EXPECTED_STRAIGHTLINERS = 3
ID_COL = None
P = "elsayed_2026_"
GSP = ["NO1", "NO5", "NO9", "NO13", "IC2", "IC6", "IC10", "IC14", "SI3", "SI7", "SI11", "SI15", "PA4", "PA8", "PA12"]
GSBP = [f"PN{i}" for i in (1, 4, 7, 10, 13, 16, 18, 20, 22)] + [f"FI{i}" for i in (2, 5, 8, 11, 14, 17, 19, 21)] + \
    [f"BP{i}" for i in (3, 6, 9, 12, 15)]
DLS = [f"IEM{i}" for i in (1, 6, 11, 15, 19, 23, 26)] + [f"ICC{i}" for i in (2, 7, 12, 16, 20, 24, 27, 28, 29, 30)] + \
    [f"CDC{i}" for i in (3, 8, 13, 17, 21, 25)] + [f"SRU{i}" for i in (4, 9, 14, 18, 22)] + ["ISP5", "ISP10"]
BLOCKS = {P + "phubbing_gsp": GSP, P + "being_phubbed_gsbp": GSBP, P + "digital_literacy": DLS}
PERMITTED = {k: [1, 2, 3] for k in BLOCKS}
RECODE = {}
COVS = {"Gender": ("cov_gender", {1: "male", 2: "female"}), "Age": ("cov_age_band", {1: "17-19", 2: "20-22", 3: "23+"}),
        "PlaceofResidence": ("cov_residence", {1: "family_home", 2: "dormitory", 3: "external_housing"}),
        "AcademicYear": ("cov_academic_year", None),
        "SmartphoneUsageDuration": ("cov_smartphone_years", {1: "under_1", 2: "1-2", 3: "3+"}),
        "DailyInternetConnectivity": ("cov_daily_internet_hours", {1: "under_3", 2: "3-6", 3: "over_6"}),
        "TechologyTrainingExperience": ("cov_tech_training", {1: "no", 2: "yes"})}
DERIVED = {c: "subscale or scale total" for c in
           ["NO", "IC", "SI", "PA", "PN", "FI", "BP", "IEM", "ICC", "CDC", "SRU", "ISP", "PH", "BPH", "DL"]}
NOT_CARRIED = {"University": "university code (codebook lists one name twice)",
               "College": "college code (values do not match the codebook's two categories)",
               "GPA": "cumulative GPA band (0 not in the codebook)",
               "platforms": "multi-response list", "reasons": "multi-response list",
               "DailyInternetconnection": "duplicate of DailyInternetConnectivity"}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)), sheet_name="Data_18.07")
    d = d.rename(columns={d.columns[6]: "GPA", d.columns[8]: "platforms", d.columns[10]: "reasons"})
    assert (d["DailyInternetconnection"] == d["DailyInternetConnectivity"]).all()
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
