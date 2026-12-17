#!/usr/bin/env python3
# Source: Harvard Dataverse, PROMIS 1 Wave 2 Arthritis.
#   https://doi.org/10.7910/DVN/CYJ7NG  ("P1W2 Arthritis di.sav", the deposit's
#   original SPSS file; data dictionary "PROMIS W2 Arthritis Data Dictionary
#   DI.xlsx"; study protocol "P1W2 Arthritis Protocol.pdf")
# Data DOI: 10.7910/DVN/CYJ7NG
# License: CC0 1.0, no terms of use (Dataverse dataset API, checked 2026-12-16).
#   The download is behind a Dataverse guestbook (contact details only), so this
#   script does NOT fetch: pass the folder holding the downloaded files,
#       python3 data/fries_2011_promis_w2_ra.py /path/to/CYJ7NG
#   or set IRW_RAW_CYJ7NG to that folder (the covariate-label harvest re-runs
#   scripts with no arguments). Approved for IRW by Ben, 2026-12-16.
# Study: PROMIS Network protocol 07-01 (PI James F. Fries, Stanford): a
#   longitudinal validation of the PROMIS physical function, fatigue and pain
#   interference short forms against the legacy HAQ-DI and SF-36 PF-10 in
#   rheumatoid arthritis patients (ARAMIS cohort, Stanford RA registry and
#   trial patients). Fries et al. (2011, Arthritis Research & Therapy 13:R147)
#   report 12-month change in 451 of these patients; 451 is also the number of
#   people with a non-missing treatment-intensification flag in the deposit.
#
# Sample: 1,476 rows = 547 people x up to 3 assessments. wave = the deposit's
#   `assmnt` (1 = baseline, 2 = 6 months, 3 = 1 year, per the dictionary).
#   `login` (a site-prefixed participant code) is replaced by a sequential id,
#   the same across all five tables.
#
# Instruments (one table each; item names are the deposit's variable names):
#   promis_pf      PROMIS Physical Function bank items PFA*/PFB*/PFC* on 5-point
#                  scales: the protocol's PROMIS "HAQ" form (20), PROMIS PF-10
#                  (10) and PF static form (9), 39 items, 1-5.
#   promis_fatigue PROMIS Fatigue short form 7a, 7 items, 1-5.
#   promis_painint PROMIS Pain Interference short form 6b, 6 items, 1-5
#                  (PAININ14_ARTH is the deposit's arthritis wording of PAININ14).
#   haq            Legacy HAQ Disability Index, 20 items, 0-3.
#   sf36_pf10      Legacy SF-36 physical functioning (PF-10), 10 items, 1-3.
#
# Responses are RAW as deposited. The dictionary notes that the depositor
#   converted the PROMIS fatigue / pain items from 0-4 to 1-5 and removed score
#   reversals so that codes follow the response labels; the value labels in the
#   .sav agree, and no item is recoded here. FATIMP40 ("enough energy to
#   exercise strenuously") is reverse-worded and ships as coded. 99 ("not
#   applicable") is a listed code on several items but never occurs.
# Dropped responses: 45 SF-36 PF-10 values that fall between the 1-3 scale
#   points (e.g. 1.333, 2.778: a computed fill-in, not an answer) and one HAQ
#   tub-bath (HAQ5B) value of 4 on a 0-3 scale. Integer-valued imputations, if
#   any, cannot be told apart from answers.
#
# NOT carried: the four yes/no aids-and-devices items PFC15/16/17/28 (no scale
#   assignment in the dictionary; held), the single PROMIS global items
#   (GLOBAL01_arth, GLOBAL06, GLOBAL07), the health-transition item HT, the
#   three follow-up change ratings (CHG_*), the 0-100 VAS ratings (globl,
#   FATIGSCALE, PAINSCALE), exercise minutes, smoking, height, weight, the
#   treatment-intensification flag, and all scores / T-scores / SEs.
# Covariates: cov_gender (1 male / 2 female, the .sav's value labels; the
#   dictionary's "0=female, 1=male" note does not match the data),
#   cov_race_ethnicity (the deposit's text categories; "Missing" set missing),
#   cov_education_years (EDLEVEL, years of education as deposited). All three
#   are constant within person.
#
# Item text: NOT extracted. PROMIS wording is HealthMeasures' (ruling
#   2026-09-05) and the HAQ and SF-36 are copyrighted.

import os
import sys
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
SAV = "P1W2 Arthritis di.sav"
PREFIX = "fries_2011_promis_w2_ra_"

PF5 = ["PFA1", "PFA3", "PFA5", "PFA6", "PFA9", "PFA11", "PFA12", "PFA15", "PFA16",
       "PFA20", "PFA22", "PFA38", "PFA51", "PFA53", "PFA55", "PFA56",
       "PFB10", "PFB14", "PFB19", "PFB22", "PFB24", "PFB26", "PFB29", "PFB30",
       "PFB31", "PFB34", "PFB37", "PFB39", "PFB44",
       "PFC6", "PFC10", "PFC12", "PFC20", "PFC34", "PFC36", "PFC37", "PFC45",
       "PFC46", "PFC53"]
HAQ = [f"HAQ{i}{c}" for i in range(1, 9) for c in "ABC"
       if f"{i}{c}" not in ("1C", "2C", "4C", "6C")]

# stem -> (items, valid codes, construct label)
TABLES = {
    "pf": (PF5, range(1, 6), "PROMIS Physical Function"),
    "fatigue": (["FATEXP5", "FATEXP18", "FATEXP20", "FATIMP21", "FATIMP30",
                 "FATIMP33", "FATIMP40"], range(1, 6), "PROMIS Fatigue 7a"),
    "painint": (["PAININ3", "PAININ8", "PAININ9", "PAININ10", "PAININ14_ARTH",
                 "PAININ26"], range(1, 6), "PROMIS Pain Interference 6b"),
    "haq": (HAQ, range(0, 4), "HAQ Disability Index"),
    "pf10": ([f"PF{i:02d}" for i in range(1, 11)], range(1, 4),
             "SF-36 Physical Functioning (PF-10)"),
}


def build(raw_dir):
    d, meta = pyreadstat.read_sav(str(Path(raw_dir) / SAV))
    assert d.shape == (1476, 122), d.shape
    assert not d.duplicated(["login", "assmnt"]).any()
    assert set(d["assmnt"]) == {1, 2, 3}
    assert len(HAQ) == 20 and len(PF5) == 39
    used = {c for items, _, _ in TABLES.values() for c in items}
    assert used <= set(d.columns), used - set(d.columns)

    ids = {k: i for i, k in enumerate(sorted(d["login"].unique(),
                                            key=lambda s: tuple(map(int, s.split("-")))), 1)}
    cov = d[["login", "GENDER", "Eth", "EDLEVEL"]].copy()
    assert (cov.groupby("login")[["GENDER", "Eth", "EDLEVEL"]].nunique() <= 1).all().all()
    cov = cov.groupby("login").first()
    cov = pd.DataFrame({
        "cov_gender": cov["GENDER"].astype("Int64"),
        "cov_race_ethnicity": cov["Eth"].replace({"Missing": None}),
        "cov_education_years": cov["EDLEVEL"].astype("Int64"),
    }, index=cov.index)
    assert set(cov["cov_gender"].dropna()) <= {1, 2}

    tables, dropped = {}, {}
    for stem, (items, codes, construct) in TABLES.items():
        long = d.melt(id_vars=["login", "assmnt"], value_vars=items,
                      var_name="item", value_name="resp").dropna(subset=["resp"])
        ok = long["resp"].isin(list(codes))
        dropped[stem] = long.loc[~ok, ["item", "resp"]]
        long = long[ok]
        t = pd.DataFrame({"id": long["login"].map(ids), "item": long["item"],
                          "resp": long["resp"].astype(int),
                          "wave": long["assmnt"].astype(int)})
        t = t.merge(cov.set_axis(cov.index.map(ids)), left_on="id",
                    right_index=True, how="left", validate="many_to_one")
        pv = {i: list(codes) for i in items}
        cl = {i: construct for i in items}
        tables[PREFIX + stem] = (t, pv, cl)
    assert len(dropped["pf10"]) == 45 and (dropped["pf10"]["resp"] % 1 != 0).all()
    assert dropped["haq"]["resp"].tolist() == [4.0]
    assert all(v.empty for k, v in dropped.items() if k not in ("pf10", "haq"))
    return tables


def finish(name, t, pv, cl):
    t = t.sort_values(["id", "wave", "item"]).reset_index(drop=True)
    assert not t.duplicated(["id", "wave", "item"]).any(), name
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
    raw_dir = argv[0] if argv else os.environ.get("IRW_RAW_CYJ7NG")
    if not raw_dir:
        sys.exit("usage: fries_2011_promis_w2_ra.py <folder with the CYJ7NG files> "
                 "(guestbook-gated; download from https://doi.org/10.7910/DVN/CYJ7NG)")
    tables = build(raw_dir)
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
