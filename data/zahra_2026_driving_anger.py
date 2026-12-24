#!/usr/bin/env python3
# Source: https://osf.io/vdf8p/
# DOI: 10.17605/OSF.IO/VDF8P (data)
#   Zahra I (2026). Peran Driving Anger terhadap Agresi Verbal pada Pengemudi Motor di Jabodetabek [Data set]. OSF.
#   (Undergraduate thesis, Psychology, Universitas Bina Nusantara.)
# License: CC BY-SA 4.0 (OSF node licence, public node)
# Data: "Data Bersih N211.csv", 211 motorcycle riders aged 18-39 in Greater Jakarta, Google Forms, 5 October to
#   5 November 2026; the cleaned file (the raw file has 243 submissions; the 32 removed failed the screening
#   questions). Two tables:
#   zahra_2026_driving_anger -- DAS1-DAS14, the 14-item Driving Anger Scale short form in Indonesian, 1-5. The thesis
#     scores 12 items (DAS4 and DAS13 were dropped after the pilot); all 14 were answered and all 14 ship.
#   zahra_2026_verbal_aggression -- VAE1-VAE5, verbal aggressive expression, 1-4.
#   `item` is the source column name.
# Covariates: gender, age in years, and whether the row belongs to the 30-person pilot.
# Not carried: ID_Mentah (raw row number), Timestamp, domicile, education, occupation, riding frequency and
#   tenure, the three totals.
# Screens: 0 straightliners over the 19 items; 0 repeated answer rows; timestamps span a month, 7 gaps
#   under 30 seconds.
# PII: none; 8 text columns examined (timestamp, gender, domicile, education, occupation, frequency, tenure).
# Item text: not shipped -- the deposit's "Alat Ukur Versi Asli dan Terjemahan.pdf" gives every item in English and
#   Indonesian, but both scales are third-party (DAS: Deffenbacher, Oetting & Lynch 1994; DAX verbal items) and the
#   Indonesian wording is the depositor's translation of them.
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
URL = "https://osf.io/download/yfwgu/"
N_ROWS = 211
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = "ID"
BLOCKS = {"zahra_2026_driving_anger": [f"DAS{i}" for i in range(1, 15)],
          "zahra_2026_verbal_aggression": [f"VAE{i}" for i in range(1, 6)]}
PERMITTED = {"zahra_2026_driving_anger": [1, 2, 3, 4, 5], "zahra_2026_verbal_aggression": [1, 2, 3, 4]}
RECODE = {}
COVS = {"Jenis_Kelamin": ("cov_gender", {"Perempuan": "female", "Laki-laki": "male"}), "Usia": ("cov_age", None),
        "Pilot": ("cov_pilot_sample", {1: "yes", 0: "no"})}
DERIVED = {}
NOT_CARRIED = {}


def load():
    d = pd.read_csv(io.BytesIO(get(URL)))
    items = {c for v in BLOCKS.values() for c in v}
    for c in d.columns:
        if c not in items and c not in COVS and c != "ID":
            NOT_CARRIED[c] = "record number, timestamp, background answer or total"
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
