#!/usr/bin/env python3
# Source: Harvard Dataverse, "PROMIS Substance Use Item Banks" (Pilkonis, 2018).
#   https://doi.org/10.7910/DVN/VLCJUE  (SUDS_Calibration_Combined_Sample_
#   20141211_FINAL.sav, the original of the deposit's .tab; codebook
#   SUDS_Calibration_Codebook_20141223_FINAL.PDF; "SUDs Manual 06-28-12.pdf";
#   the two papers as PDFs)
# Data DOI: 10.7910/DVN/VLCJUE
# License: CC0 1.0, no terms of use, no restricted files (Dataverse dataset
#   API, checked 2026-12-16). The download is behind a guestbook that asks for
#   contact details only; Ben completed it and cleared the deposit for
#   redistribution on 2026-12-16 (CC0, consistent with the Dataverse terms and
#   Community Norms). Because of the guestbook this script does NOT fetch: pass
#   the folder holding the downloaded files.
#
# Study: PROMIS Substance Use Disorders supplement (University of Pittsburgh,
#   2012-2014). 1,793 rows: 1,307 YouGov internet-panel adults who had used
#   drugs or misused prescription drugs (community) and 486 patients in
#   addiction treatment at four NIDA Clinical Trials Network programmes
#   (clinical). Papers: Pilkonis et al. (2015), Drug and Alcohol Dependence 156,
#   184-192 (severity of use and positive appeal of use banks; calibration
#   n = 1,336); Pilkonis et al. (2017), Pain Medicine 18(8), 1516-1527
#   (prescription pain medication abuse bank; calibration n = 448).
#
# Sample rules are the deposit's own:
#   * ELIG == 1 ("eligible for data analysis"); the 167 ineligible rows are
#     dropped from every table.
#   * Substance use items: filter_$ == 1 (the deposit's analysis filter,
#     ELIG = 1 and qualified for the 30-day or 3-month block), 1,337 people
#     (the paper reports 1,336). Six eligible people outside the filter have
#     some item responses; they are not in the calibration and are dropped.
#   * Prescription pain medication and PMQ: ELIG == 1 and RX_block == 1, 448
#     people as in the paper. Eleven eligible people outside the RX block have
#     a few PMQ responses and are dropped.
#   * PROMIS Alcohol Use short form: ELIG == 1 and ALCSCRN == 1 (the alcohol
#     screener: drank in the past 30 days). Two eligible people with a "no"
#     on the screener have alcohol responses anyway; they are dropped.
#   id is the respondent's 1-based row number in the deposited file: CASEID is
#   not unique (36080 is two people, at two different sites).
#
# Tables (one per item bank / instrument):
#   promis_sud_severity  PROMIS Severity of Substance Use bank, the 37 items of
#     the final bank (Pilkonis 2015, Table 4; "I craved drugs" is missing from
#     Table 4 at a page break, but Table 6 and the 7-item short form show it is
#     in the bank, which the paper says has 37 items).
#   promis_sud_appeal    PROMIS Positive Appeal of Substance Use bank, the 18
#     items of the final bank (Table 5).
#   The 119-item field-test pool was given in one of two time frames, chosen
#   by study arm: "in the past 30 days" (column suffix d, 766 people) or "in
#   the past 3 months" (suffix m, 571 people). No one got both. The paper
#   calibrated the banks on both together, so each table holds both, item =
#   the item ID without the suffix, and cov_timeframe says which wording the
#   person saw.
#   promis_sud_rx_abuse  PROMIS Prescription Pain Medication Misuse bank, the 22
#     items of the final bank (Pilkonis 2017, Table 4). Field-tested items not
#     in it: sd11791R1 (dropped for a low loading), sd13523R1 (street drugs)
#     and sd11794R1 (local dependence).
#   promis_sud_pmq       Pain Medication Questionnaire (Adams et al., 2004), 26
#     items, all 1-5 (items 23-26 are counts coded 1-5).
#   promis_sud_alcohol_sf  PROMIS Alcohol Use short form, 7 items (ALC.Version
#     is "Short Form" for everyone who took it).
#
# Held, not built:
#   * The 64 field-tested substance use items in neither final bank (119 - 37
#     - 18). The EFA put 95 of the 119 items on severity and 22 on appeal, but
#     the deposit and paper do not say which, and the banks were cut for local
#     dependence rather than content. They stay in the deposit.
#   * The three Rx field-test items above.
#   * The ASSIST (WHO): 9 substances x 7 questions plus injection use, coded
#     with the ASSIST's own scoring weights, a substance-involvement score per
#     substance (one table or nine is a question for Ben). The *_rc copies
#     recode "not asked" to 0, and the labels of ASSIST07_* and ASSIST07_*_rc
#     are swapped.
#   * Single items and scores: PROMIS Global01, pain intensity items, chronic
#     pain questions, injection questions, ALC/PMQ/ASSIST scores, and the
#     other PROMIS CATs named in the manual (not in the file).
#
# Responses are RAW codes as collected (1-5, never..almost always or not at
#   all..very much; PMQ disagree..agree / never..always). Reverse-worded items
#   (e.g. sd12630R1 "had control over drug use", the positively worded PMQ
#   items) keep their coding. SPSS user-missing codes 8 (skipped) and 9 (not
#   asked) are read as missing and dropped.
#
# Covariates are coarse on purpose (substance use data): clinical vs
#   community sample, age in years, sex, Hispanic (0/1), race as the deposit's
#   own white / non-white-or-multiracial recode, education (six levels),
#   employed (the deposit's recode). NOT carried: recruitment site, STCODE
#   (site-coded), assessment date, state of residence, detailed race,
#   height, weight, religion, household make-up, income, medical history,
#   age at first use, ASSIST, and every eligibility question.
#
# Item text: NOT extracted (PROMIS wording is HealthMeasures', ruling
#   2026-09-05; PMQ wording is its authors').
#
# Usage: python data/promis_sud.py <folder with the .sav>

import sys
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
SAV = "SUDS_Calibration_Combined_Sample_20141211_FINAL.sav"
CODES = [1, 2, 3, 4, 5]

# Pilkonis et al. (2015) Table 4, matched to the deposit's item IDs by stem
SEVERITY = [
    "sd11633R1", "sd11252R1", "sd12289R1", "sd11229R1", "sd13227R1",
    "sd12542R1", "sd12596R1", "sd11594R1", "sd11208R1", "sd11193R1",
    "sd11864R1", "sd11024R1", "sd11940R1", "sd11316R1", "sd13079R1",
    "sd11624R1", "sd11874R1", "sd68R1", "sd11165R1", "sd13535R0",
    "sd11958R1", "sd12033R1", "sd970R1", "sd2888R1", "sd13546R0",
    "sd2908R1", "sd13393R1", "sd13503R0", "sd12370R1", "sd13228R1",
    "sd792R1", "sd1876R1", "sd12525R1", "sd12305R1", "sd2360R2",
    "sd11200R1", "sd4619R1",
]
# Table 5
APPEAL = [
    "sd11138R1", "sd3604R1", "sd12162R1", "sd1593R1", "sd13512R0",
    "sd11299R1", "sd1406R2", "sd1116R1", "sd13543R0", "sd11764R1",
    "sd11906R1", "sd1424R1", "sd11672R1", "sd1836R1", "sd11350R1",
    "sd12408R1", "sd13506R0", "sd13518R1",
]
# Pilkonis et al. (2017) Table 4
RX_ABUSE = [
    "sd2823R1", "sd3765R1", "sd11004R1", "sd3984R1", "sd12292R1",
    "sd12271R1", "sd4182R1", "sd11015R1", "sd12275R1", "sd11007R1",
    "sd500R1", "sd11938R1", "sd11777R2", "sd11777R1", "sd3738R1",
    "sd11784R2", "sd5069R1", "sd3752R1", "sd3761R2", "sd12487R1",
    "sd3750R1", "sd512R1",
]
RX_NOT_IN_BANK = ["sd11791R1", "sd13523R1", "sd11794R1"]
ALCOHOL_SF = ["CONS01", "CONS07", "CONS08", "CRAC02", "CRAC07", "CRAC08", "CRAC13"]

EDUC = {4: "8th grade or less", 5: "some high school",
        6: "high school graduate or GED",
        7: "some college, technical school or associate degree",
        8: "4-year college degree", 9: "advanced degree"}


def load(folder):
    d, meta = pyreadstat.read_sav(str(Path(folder) / SAV))  # user-missing 8/9 -> NaN
    assert d.shape == (1793, 578), d.shape
    labels = meta.column_names_to_labels
    d.insert(0, "id", range(1, len(d) + 1))
    return d, labels


def covariates(d):
    cov = pd.DataFrame({
        "id": d["id"],
        "cov_sample": d["SAMPLE"].map({1: "clinical", 2: "community"}),
        "cov_age": d["SOCIOR2"].astype("Int64"),
        "cov_sex": d["SOCIOR3"].map({1: "male", 2: "female"}),
        "cov_hispanic": d["SOCIOR4"].map({1: 0, 2: 1}).astype("Int64"),
        "cov_race": d["SOCIOR5_rc"].map({1: "white", 2: "non-white or multiracial"}),
        "cov_education": d["SOCIOR6"].map(EDUC),
        "cov_employed": d["SOCIOR7_rc"].map({1: 1, 2: 0}).astype("Int64"),
    })
    assert cov["cov_sample"].notna().all()
    assert cov["cov_age"].dropna().between(18, 90).all()
    return cov


def melt(d, cols, item_of=lambda c: c):
    long = d.melt(id_vars=["id"], value_vars=cols, var_name="col",
                  value_name="resp").dropna(subset=["resp"])
    long["item"] = long["col"].map(item_of)
    assert set(long["resp"]) <= set(CODES), set(long["resp"])
    long["resp"] = long["resp"].astype(int)
    return long.drop(columns="col")


def build(folder):
    d, labels = load(folder)
    cov = covariates(d)
    elig = d["ELIG"] == 1
    assert elig.sum() == 1626
    tables = {}

    # substance use banks: both time frames, suffix d / m
    sud = d[elig & (d["filter_$"] == 1)]
    assert len(sud) == 1337
    d_cols = [c for c in d.columns if c.startswith("sd") and c.endswith("d")]
    m_cols = [c for c in d.columns if c.startswith("sd") and c.endswith("m")]
    assert len(d_cols) == len(m_cols) == 119
    assert {c[:-1] for c in d_cols} == {c[:-1] for c in m_cols}
    assert not (sud[d_cols].notna().any(axis=1) & sud[m_cols].notna().any(axis=1)).any()
    tf = pd.Series(pd.NA, index=sud.index, dtype="object")
    tf[sud[d_cols].notna().any(axis=1)] = "30 days"
    tf[sud[m_cols].notna().any(axis=1)] = "3 months"
    assert tf.notna().all()
    timeframe = pd.DataFrame({"id": sud["id"], "cov_timeframe": tf})
    for name, items, construct in [
            ("promis_sud_severity", SEVERITY, "PROMIS Severity of Substance Use"),
            ("promis_sud_appeal", APPEAL, "PROMIS Positive Appeal of Substance Use")]:
        assert len(set(items)) == len(items)
        cols = [i + s for i in items for s in ("d", "m")]
        assert set(cols) <= set(d_cols + m_cols), set(cols) - set(d_cols + m_cols)
        long = melt(sud, cols, item_of=lambda c: c[:-1])
        long = long.merge(timeframe, on="id", validate="many_to_one")
        tables[name] = (long, items, construct)
    assert len(SEVERITY) == 37 and len(APPEAL) == 18
    assert not set(SEVERITY) & set(APPEAL)

    # prescription pain medication block
    rx = d[elig & (d["RX_block"] == 1)]
    assert len(rx) == 448
    rx_cols = [c for c in d.columns if (labels.get(c) or "").startswith("RX -")]
    assert sorted(rx_cols) == sorted(RX_ABUSE + RX_NOT_IN_BANK), rx_cols
    assert len(RX_ABUSE) == 22
    tables["promis_sud_rx_abuse"] = (
        melt(rx, RX_ABUSE), RX_ABUSE, "PROMIS Prescription Pain Medication Misuse")
    pmq = [c for c in d.columns if c.startswith("PMQ") and c != "PMQTOT"]
    assert len(pmq) == 26
    tables["promis_sud_pmq"] = (melt(rx, pmq), pmq, "Pain Medication Questionnaire")

    # PROMIS Alcohol Use short form, behind the alcohol screener
    alc = d[elig & (d["ALCSCRN"] == 1)]
    stray = d.loc[elig & (d["ALCSCRN"] != 1), ALCOHOL_SF].notna().any(axis=1)
    print(f"alcohol: {int(stray.sum())} eligible people answered items without a yes on the screener; dropped")
    assert set(alc["ALC.Version"].dropna()) == {2}  # 2 = Short Form
    tables["promis_sud_alcohol_sf"] = (
        melt(alc, ALCOHOL_SF), ALCOHOL_SF, "PROMIS Alcohol Use short form")

    out = {}
    for name, (long, items, construct) in tables.items():
        t = long.merge(cov, on="id", how="left", validate="many_to_one")
        cols = ["id", "item", "resp"] + [c for c in t.columns if c.startswith("cov_")]
        # cov_timeframe first among covariates where present
        cols = ["id", "item", "resp"] + sorted(
            [c for c in cols if c.startswith("cov_")],
            key=lambda c: (c != "cov_timeframe", cols.index(c)))
        pv = {i: CODES for i in items}
        cl = {i: construct for i in items}
        out[name] = (t[cols], pv, cl)
    return out


def finish(name, t, pv, cl):
    t = t.sort_values(["id", "item"]).reset_index(drop=True)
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
        sys.exit("usage: promis_sud.py <folder holding " + SAV + ">")
    tables = build(argv[0])
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
