#!/usr/bin/env python3
# Source: Harvard Dataverse, "PROMIS 1 Wave 2 Mode of Administration (MOA)".
#   https://doi.org/10.7910/DVN/EWC1YO  ("PROMIS W2 MOA DI", the original SPSS
#   .sav; "PROMIS Wave 2 MoA Study - Data Dictionary - draft final 06Sep10.docx";
#   "P1W2 MOA Protocol.doc", Protocol 07-05 v1.0)
# Data DOI: 10.7910/DVN/EWC1YO
# License: CC0 1.0, no terms of use, no restricted files. The download is
#   behind a Dataverse guestbook (contact details only), so the raw files are
#   not fetched here: download them by hand and pass the folder. Approved for
#   IRW by Ben, 2026-12-16.
# Paper: Bjorner, J. B., Rose, M., Gandek, B., Stone, A. A., Junghaenel, D. U.,
#   & Ware, J. E. (2014). Method of administration of PROMIS scales did not
#   significantly impact score level, reliability, or validity. Journal of
#   Clinical Epidemiology, 67(1), 108-113.
#
# Usage: python3 data/promis_moa.py <folder holding "PROMIS W2 MOA DI.sav">
#
# Study (protocol): a randomized cross-over study of mode of administration.
#   Two parallel, non-overlapping 8-item static forms (Form A, Form B) were
#   built for each of three PROMIS banks: Physical Function, Fatigue,
#   Depression. Each respondent answered one form in a comparison mode and
#   the other by personal computer (PC), the two sittings 5-10 minutes apart
#   on the same day; which form went to which mode, and the order, were
#   randomized. Comparison modes: interactive voice response (IVR), paper and
#   pencil, PC (the PC-PC control arm), all from the Polimetrix (YouGov)
#   internet panel (adults with COPD, depression or rheumatoid arthritis;
#   random assignment to arm); and PDA, collected separately at a
#   rheumatology practice near Stony Brook from RA patients, randomized to
#   form/order within that arm only. 923 respondents (IVR-PC 245, Paper-PC
#   216, PC-PC 262, PDA-PC 200).
#
# Tables: one per bank, 16 items each (both forms). Item names are the
#   deposit's PROMIS item IDs (its variables PFB19..EDDEP48, which the
#   dictionary says hold the same data as A1-A24 / B1-B24); the deposit spells
#   one fatigue item "FATPIMP24", shipped as FATIMP24 (no FATPIMP prefix exists
#   in the PROMIS banks; the dictionary labels the item a fatigue-impact one).
#   Every person answers each item once, so id x item is unique.
#
# Design columns, per response:
#   treat = 1 if the form holding this item was answered in the arm's
#           comparison mode (IVR, paper or PDA), 0 if answered by PC. In the
#           PC-PC arm every response is 0. Which comparison mode a 1 means is
#           cov_study_mode.
#   wave  = order of the sitting: 1 = the form answered first, 2 = second
#           (same day, 5-10 minutes apart).
#   itemcov_form = "A" or "B", the parallel form the item belongs to.
#   Mode and order are derived from survey_arm using the dictionary's arm
#   table (1-4 IVR, 5-8 paper, 9-10 PC only, 11-14 PDA). For the PDA arms the
#   derivation is checked against the deposit's PDA-only copies (ED_A*, ED_B*),
#   which must be present exactly for the form that went to the PDA (they
#   are, for all 200 PDA-arm people). 4 PDA cells differ between ED_* and the
#   cleaned A/B variables; the cleaned A/B values ship.
#
# Responses are RAW codes 1-5 as collected. Physical Function items are coded
#   1 = without any difficulty / not at all limited .. 5 = unable to do /
#   cannot do (the reverse of the usual PROMIS PF scoring direction, which is
#   how this deposit stores them); Fatigue and Depression 1 = never / not at
#   all .. 5 = always / very much. Not recoded. Codes 0 and 8 (skipped) and 9
#   (not asked) are dropped.
#
# Covariates: age (18-89, as deposited), gender, education (dictionary's seven
#   levels), the chronic condition the respondent was sampled for (COPD,
#   depression, RA, other; the PDA arm's "other" = screened not RA), and the
#   study arm's mode pair. NOT carried: caseid/patientID/matchid (re-numbered
#   id), screening and stratification answers, race and occupation
#   checkboxes, marital status, literacy items, user-experience ratings,
#   clinical items, page timings (PC and PDA only), the deposit's form scores.
#
# Item text: NOT extracted. PROMIS wording is HealthMeasures' (ruling
#   2026-09-05).

import sys
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
SAV = "PROMIS W2 MOA DI.sav"

# Form A (A1-A24) and Form B (B1-B24) -> PROMIS item IDs, in the deposit's
# own order (its variables PFB19 .. EDDEP48).
FORM_A = ["PFB19", "PFA14", "PFA31", "PFA53", "PFC37", "PFC36", "PFB44", "PFB7",
          "FATEXP18", "FATEXP48", "FATIMP5", "FATIMP20", "FATIMP42", "FATIMP55",
          "FATEXP34", "FATEXP21",
          "EDDEP09", "EDDEP23", "EDDEP26", "EDDEP28", "EDDEP29", "EDDEP36",
          "EDDEP41", "EDDEP50"]
FORM_B = ["PFB26", "PFA12", "PFA41", "PFA11", "PFA5", "PFC20", "PFC10", "PFC12",
          "FATEXP2", "FATEXP20", "FATIMP3", "FATIMP19", "FATPIMP24", "FATIMP33",
          "FATEXP40", "FATEXP38",
          "EDDEP17", "EDDEP19", "EDDEP21", "EDDEP22", "EDDEP30", "EDDEP31",
          "EDDEP46", "EDDEP48"]
RENAME = {"FATPIMP24": "FATIMP24"}
TABLES = {"promis_moa_physfunc": slice(0, 8),
          "promis_moa_fatigue": slice(8, 16),
          "promis_moa_depression": slice(16, 24)}
CONSTRUCT = {"promis_moa_physfunc": "PROMIS Physical Function",
             "promis_moa_fatigue": "PROMIS Fatigue",
             "promis_moa_depression": "PROMIS Depression"}

MODE_NAME = {1: "IVR", 2: "Paper", 3: "PC", 4: "PDA"}
STUDY_MODE = {1: "IVR-PC", 2: "Paper-PC", 3: "PC-PC", 4: "PDA-PC"}
EDUC = {1: "5th grade or less", 2: "6th to 8th grade", 3: "some high school",
        4: "high school graduate or GED",
        5: "some college, technical or associate degree",
        6: "college degree", 7: "advanced degree"}
CONDITION = {1: "COPD", 2: "depression", 3: "rheumatoid arthritis", 4: "other"}


def arm_design(arm: int):
    """{form: (comparison mode?, order)} for one survey_arm (dictionary table).

    Within each block of four arms: k=0 A PC 1st, B X 2nd; k=1 A X 1st, B PC
    2nd; k=2 B PC 1st, A X 2nd; k=3 B X 1st, A PC 2nd. Arms 9/10 are PC-PC:
    9 = A first, 10 = B first.
    """
    if arm in (9, 10):
        return {"A": (0, 1 if arm == 9 else 2), "B": (0, 2 if arm == 9 else 1)}
    k = (arm - 1) % 4 if arm <= 8 else (arm - 11)
    return {0: {"A": (0, 1), "B": (1, 2)},
            1: {"A": (1, 1), "B": (0, 2)},
            2: {"B": (0, 1), "A": (1, 2)},
            3: {"B": (1, 1), "A": (0, 2)}}[k]


def build(folder):
    df, meta = pyreadstat.read_sav(str(Path(folder) / SAV))
    assert df.shape == (923, 444), df.shape
    assert df["caseid"].is_unique
    df = df.sort_values("caseid").reset_index(drop=True)
    df["id"] = range(1, len(df) + 1)
    arm = df["survey_arm"].astype(int)
    # survey_arm and study_mode must agree
    sm_from_arm = arm.map(lambda a: 1 if a <= 4 else 2 if a <= 8 else 3 if a <= 10 else 4)
    assert (sm_from_arm == df["study_mode"].astype(int)).all()
    # the deposit's PROMIS-named copies equal A1-A24/B1-B24 with 0/8/9 blanked
    for f, names in (("A", FORM_A), ("B", FORM_B)):
        for i, n in enumerate(names, 1):
            src = df[f"{f}{i}"].where(~df[f"{f}{i}"].isin([0, 8, 9]))
            assert ((src == df[n]) | (src.isna() & df[n].isna())).all(), n
    # check the derived mode against the PDA-only copies
    pda = df["study_mode"] == 4
    n_diff = 0
    for idx in df.index[pda]:
        des = arm_design(arm[idx])
        for f in "AB":
            ed_present = df.loc[idx, [f"ED_{f}{i}" for i in range(1, 25)]].notna().any()
            assert ed_present == bool(des[f][0]), (idx, f)
            if ed_present:
                a = df.loc[idx, [f"{f}{i}" for i in range(1, 25)]].to_numpy(dtype=float)
                e = df.loc[idx, [f"ED_{f}{i}" for i in range(1, 25)]].to_numpy(dtype=float)
                n_diff += int((~((a == e) | (pd.isna(a) & pd.isna(e)))).sum())
    # 4 of the 4,800 PDA cells differ between the cleaned A/B variables and
    # the raw PDA copies (presumably the double-entry reconciliation the
    # dictionary describes); the cleaned A/B values ship.
    assert n_diff == 4, n_diff

    base = pd.DataFrame({
        "id": df["id"],
        "cov_age": df["socio4"].astype("Int64"),
        "cov_gender": df["socio5"].map({1: "male", 2: "female"}),
        "cov_education": df["socio9"].map(EDUC),
        "cov_condition": df["disease"].map(CONDITION),
        "cov_study_mode": df["study_mode"].map(STUDY_MODE),
    })
    assert base["cov_age"].between(18, 89).all()
    assert base["cov_gender"].notna().all() and base["cov_condition"].notna().all()
    design = arm.map(arm_design)

    tables = {}
    for name, sl in TABLES.items():
        parts, pv, cl = [], {}, {}
        for form, names in (("A", FORM_A), ("B", FORM_B)):
            for item in names[sl]:
                x = base.copy()
                x["item"] = RENAME.get(item, item)
                x["resp"] = df[item]
                x["treat"] = design.map(lambda d: d[form][0])
                x["wave"] = design.map(lambda d: d[form][1])
                x["itemcov_form"] = form
                x = x[x["resp"].notna()]
                assert set(x["resp"]) <= {1, 2, 3, 4, 5}, (name, item)
                x["resp"] = x["resp"].astype(int)
                parts.append(x)
                pv[x["item"].iloc[0]] = [1, 2, 3, 4, 5]
                cl[x["item"].iloc[0]] = CONSTRUCT[name]
        t = pd.concat(parts, ignore_index=True)
        cols = (["id", "item", "resp", "wave", "treat"]
                + [c for c in base.columns if c.startswith("cov_")]
                + ["itemcov_form"])
        tables[name] = (t[cols], pv, cl)
    return tables


def finish(name, t, pv, cl):
    t = t.sort_values(["id", "wave", "item"]).reset_index(drop=True)
    assert not t.duplicated(["id", "item"]).any(), name
    if t["id"].nunique() < 100:
        return f"{name}: SKIPPED, {t['id'].nunique()} ids (< 100)"
    checks = run_qc(t, permitted_values=pv, item_constructs=cl)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(
        t, label=name, profile="upload",
        context={"permitted_values": pv, "item_constructs": cl})
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.findings:
        print(f"    [{f.severity}] {name} {f.check}: {f.message}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    return (f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
            f"items={t['item'].nunique()} resp={t['resp'].min()}-{t['resp'].max()}")


def convert(argv) -> None:
    if len(argv) != 1:
        sys.exit("usage: promis_moa.py <folder holding the deposit's .sav>")
    tables = build(argv[0])
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
