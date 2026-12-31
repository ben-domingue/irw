#!/usr/bin/env python3
# Source: https://osf.io/c49sa, Data/AAP_fulldata_postLPA.csv, for Cardillo, Merseal,
#   Englander & Chatterjee (2026), "Profiles in Aesthetic Engagement", PsyArXiv 6uxje.
# Licence: CC BY 4.0 (OSF project).
#
# 1,501 US adults on Prolific, 8 August 2024, quota-matched to the census. Three tables:
#   aap   Assessment of Aesthetic Participation, 58 items, 0 no - 3 frequently.
#         Item codes end in -IP (in person), -D (digital) or -CP (creating, performing).
#         AAP_sharing-IP/D and AAP_learning-IP/D are single columns in the deposit,
#         although the form asks them separately for in person and digital.
#   area  Aesthetic Responsiveness Assessment, 14 items, 0 never - 4 very often
#   afs   Aesthetic Fluency Scale (revised), 25 artists and 11 terms, 0 don't know - 2 know a lot
# Not shipped: attention check, totals, factor scores, profiles, free text, and the
#   questions on transgender identity, assigned sex and sexual orientation.
# cov_quality_check: No for the 7 people the authors leave out of their analysis.
# Item text: aap and afs shipped; area held (named scale, no grant found).
#
# Usage: python3 data/cardillo_2026_aesthetic.py <folder with the .csv>

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"


def long(d, items, extra=()):
    """Wide to long: one row per person and item, unanswered rows dropped."""
    t = d.melt(id_vars=["id", *extra], value_vars=list(items), var_name="item", value_name="resp")
    return t[t["resp"].notna()]


def ship(t, name, ids, k, lo, hi):
    lead = [c for c in ("id", "item", "resp", "resp_raw", "wave", "treat", "rt", "date") if c in t]
    order = {i: n for n, i in enumerate(dict.fromkeys(t["item"]))}
    t = t[lead + [c for c in t if c not in lead]].copy()
    t = t.sort_values(["id"] + [c for c in ("wave",) if c in t], kind="stable")
    assert (t["resp"] % 1 == 0).all()
    t["resp"] = t["resp"].astype(int)
    got = (t["id"].nunique(), len(order), t["resp"].min(), t["resp"].max())
    assert got == (ids, k, lo, hi), (name, got)
    assert not t.duplicated(["id", "item"] + [c for c in ("wave",) if c in t]).any()
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:220]}")
    assert report.conforms and not report.errors, [(f.check, f.message) for f in report.errors]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}: rows={len(t)} ids={ids} items={k} resp={lo}-{hi}")


COVS = {"Age": "cov_age", "GenderID": "cov_gender", "YearsEducation": "cov_education_years",
        "NativeLanguage": "cov_native_language", "Handedness": "cov_handedness",
        "Race_Classified": "cov_race_ethnicity",
        "PoliticalOrientation_Social": "cov_conservatism_social",
        "PoliticalOrientation_Economic": "cov_conservatism_economic",
        "QualityCheck": "cov_quality_check"}


def main(src):
    d = pd.read_csv(src / "AAP_fulldata_postLPA.csv").rename(columns=COVS)
    assert len(d) == 1501
    d["id"] = np.arange(1, len(d) + 1)
    for c in ("cov_conservatism_social", "cov_conservatism_economic"):  # label ends in its 1-7 code
        d[c] = d[c].str.extract(r"(\d)\s*$")[0].astype(int)
    pre = {"AAP": (58, 3), "AREA": (14, 4), "AFS": (36, 2)}
    for p, (k, top) in pre.items():
        items = [c for c in d if c.startswith(p + "_") and c not in
                 (f"{p}_Total", f"{p}_Z", "AAP_Arts_Important")]
        ship(long(d, items, COVS.values()), f"cardillo_2026_{p.lower()}", 1501, k, 0, top)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
