#!/usr/bin/env python3
# Source: https://zenodo.org/records/19720263
# DOI: 10.5281/zenodo.19720263 (data)
#   Buananta SEA, Aldora MA, Fadillah MR, Athalla MA (2026). Dataset of "Evaluating UI/UX Quality Design and its Impact
#   on Information Security Awareness of Cloud Storage Users Using UEQ - ISAQ" [Data set]. Zenodo. (No article located,
#   2026-12-14.)
# License: CC BY 4.0 (Zenodo record)
# Data: one Google Forms export, 216 Indonesian cloud-storage users, 8 Mar - 3 Apr 2026; 25 items on 1-5 (anchors not
#   given). Headers are Indonesian stems prefixed with a code, and `item` keeps that code (P1..SB4; the source writes
#   D3 as "(D3) ... (D3)"). Six blocks, one table each: P, E, D are named after the UEQ scales perspicuity, efficiency
#   and dependability (the stems are agreement statements, not UEQ's adjective pairs); SU, SA, SB are the security
#   awareness blocks, named from the stems: understanding of access-permission risks, attitude (care about security),
#   behaviour (checking and revoking permissions).
# Covariates: age group, cloud-storage use frequency, knows / has used cloud storage, has shared files, has set access
#   permissions. Dropped: Timestamp; purpose of use and services used (multi-response lists).
# Screens: 9 straightliners; 6 repeated answer rows, every one a uniform string. 4 respondents report never or not knowing
#   cloud storage and are kept as answered.
# PII: none.
# Item text: not shipped -- the headers are the Indonesian stems (cheap later; needs an English _translated column).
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
URL = ("https://zenodo.org/api/records/19720263/files/Evaluating%20UI_UX%20Quality%20Design%20and%20its%20Impact%20on%20"
       "Information%20Security%20Awareness%20of%20Cloud%20Storage%20Users%20Using%20UEQ%20-%20ISAQ%20(Responses)%20(1)"
       ".xlsx/content")
N_ROWS = 216
EXPECTED_DUP_ROWS = 6
EXPECTED_STRAIGHTLINERS = 9
ID_COL = None
P = "buananta_2026_"
PARTS = [("P", "perspicuity", 5), ("E", "efficiency", 5), ("D", "dependability", 5),
         ("SU", "security_understanding", 3), ("SA", "security_attitude", 3), ("SB", "security_behaviour", 4)]
BLOCKS = {P + name: [f"{p}{i}" for i in range(1, n + 1)] for p, name, n in PARTS}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
YN = {"Ya": "yes", "Tidak": "no"}
COVS = {"Umur": ("cov_age_group", {"17 - 22 Tahun": "17-22", "23 - 26 Tahun": "23-26", "27 - 30 Tahun": "27-30",
                                   ">30 Tahun": "over_30"}),
        "Frekuensi Anda menggunakan layanan Cloud Storage.": (
            "cov_cloud_use_freq", {"Tidak pernah": "never", "1 - 2 kali seminggu": "1-2_per_week",
                                   "3 - 5 kali seminggu": "3-5_per_week", "Setiap hari": "daily"}),
        "Apakah Anda mengetahui tentang layanan Cloud Storage.": ("cov_knows_cloud_storage", YN),
        "Apakah Anda pernah menggunakan layanan Cloud Storage.": ("cov_used_cloud_storage", YN),
        "Saya pernah membagikan file menggunakan layanan Cloud Storage tersebut.  ": ("cov_shared_files", YN),
        "Saya pernah mengatur izin akses file (viewer/editor).  ": ("cov_set_permissions", YN)}
DERIVED = {}
NOT_CARRIED = {"Timestamp": "submission time",
               "Apa tujuan Anda menggunakan layanan Cloud Storage.": "purpose of use, multi-response list",
               "Layanan Cloud Storage apa saja yang pernah atau sering Anda gunakan.": "services used, multi-response list"}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)))
    ren = {}
    for c in d.columns[9:]:
        m = re.match(r"\s*\(([A-Z]+\d)\)", c)
        ren[c] = m.group(1)
    assert list(ren.values()) == [c for v in BLOCKS.values() for c in v], list(ren.values())
    return d.rename(columns=ren)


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
