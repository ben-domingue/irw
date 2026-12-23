#!/usr/bin/env python3
# Source: https://zenodo.org/records/17659645
# DOI: 10.5281/zenodo.17659645 (data)
#   Bratt C, Abrams D, Lalot F (2026). Data and analysis code for Bratt, Abrams, and Lalot (2026): "Ageism Is Not
#   Just About Age: Introducing the Concept of Generalized Discrimination Experiences" [Data set]. Zenodo.
#   (The article's DOI is not on the record; not located, 2026-12-22.)
# License: CC BY 4.0 (Zenodo record)
# Data: data_GDE.sav, the subset of the UK "Beyond Us and Them" panel used in the manuscript: 18,134 survey
#   responses from 15,485 participants across five survey waves (waves 1, 2, 3, 4 and 7 of the panel). One table:
#   how often in the last month the respondent felt discriminated against on each of 11 grounds -- age, sex, race,
#   rel (religion), dis (disability), sexual (orientation), fin (financial situation), soclass (social class;
#   asked in waves 2-4), and expdiscr9-11 (accent, type of work, where you live; asked in wave 7 only).
#   Scale: 0 = not in the last month, 1 = rarely, 2 = sometimes, 3 = a lot of the time, 4 = almost all of the time.
#   The deposit stores the first eight as 0-4 (its Quarto file renames expdiscr1-8 and subtracts 1) and leaves
#   expdiscr9-11 on the questionnaire's 1-5; this script subtracts 1 from those three so the table has one scale.
#   `item` is the questionnaire's variable name, expdiscr1-expdiscr11: the deposit's Quarto file renames
#   expdiscr1-8 to age ... soclass, and this script names them back so that an item is not read as a demographic
#   (1 age, 2 sex, 3 race, 4 religion, 5 disability, 6 sexual orientation, 7 financial situation, 8 social class).
# wave: the panel wave (1, 2, 3, 4, 7), from the file's wave_1 ... wave_7 flags (its `time` is 1-5).
# id: participants are numbered in order of first appearance; Participant_ID is not carried.
# Covariates: gender, age in years (own_age), recruitment cluster (region or boost sample).
#   Not carried: the other demographics (education, ethnicity, religion, income, politics, work situation, ...),
#   the three general-trust items, the status ladder and derived flags.
# Screens: not applicable in the usual form (up to 11 items, many rows legitimately all 0): 8322 of 18,134 rows
#   give one value to every item they answered, and 11501 rows repeat another row's answers.
# PII: Participant_ID and Participant_ID_W2W3 are panel/platform identifiers and are replaced by an index;
#   children_age (free-typed ages of the respondent's children) is not carried. 4 text columns examined.
# Item text: not shipped in this pass -- the stem and grounds are in the .sav labels for expdiscr9-11 only; the
#   question wording is in the manuscript's supplement (cheap later).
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
URL = "https://zenodo.org/api/records/17659645/files/data_GDE.sav/content"
N_ROWS = 18134
EXPECTED_DUP_ROWS = 11501
EXPECTED_STRAIGHTLINERS = 8322
ID_COL = "pid"
WAVE_COL = "panel_wave"
GROUNDS = ["age", "sex", "race", "rel", "dis", "sexual", "fin", "soclass"]
ITEMS = [f"expdiscr{i}" for i in range(1, 12)]
BLOCKS = {"bratt_2026_discrimination_experiences": ITEMS}
PERMITTED = {"bratt_2026_discrimination_experiences": [0, 1, 2, 3, 4]}
RECODE = {}
COVS = {"gender": ("cov_gender", {1: "male", 2: "female", 3: "other", 4: "prefer_not_to_say"}),
        "own_age": ("cov_age", None), "cluster": ("cov_sample_cluster", None)}
DERIVED = {}
NOT_CARRIED = {}


def load():
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(get(URL))
        f.flush()
        d, _ = pyreadstat.read_sav(f.name)
    for c in ["expdiscr9", "expdiscr10", "expdiscr11"]:
        assert d[c].dropna().between(1, 5).all()
        d[c] = d[c] - 1
    waves = {1: 1, 2: 2, 3: 3, 4: 4, 5: 7}
    for t, w in waves.items():
        assert (d.loc[d["time"] == t, f"wave_{w}"] == 1).all()
    d = d.rename(columns={g: f"expdiscr{i}" for i, g in enumerate(GROUNDS, 1)})
    d["panel_wave"] = d["time"].map(waves)
    d["pid"] = pd.factorize(d["Participant_ID"])[0] + 1
    for c in d.columns:
        if c not in ITEMS and c not in COVS and c not in ("pid", "panel_wave"):
            NOT_CARRIED[c] = ("panel or platform identifier" if c.startswith("Participant_ID")
                              else "other survey variable, wave flag or derived indicator")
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
