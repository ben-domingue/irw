#!/usr/bin/env python3
# Source: Harvard Dataverse, "PROMIS 1 Wave 2 Chronic Obstructive Pulmonary
#   Disease (COPD)" (DeWalt, 2016).
#   https://doi.org/10.7910/DVN/UOQNJF  (promis_w2_copd_di.sav, the original
#   SPSS upload of promis_w2_copd_di.tab; "PROMIS COPD Data Dictionary.pdf",
#   9/22/2010; "COPD protocol.doc"; COPD_Notes_110512.doc;
#   COPD_summary_032311_LAYOUT-ONLY.xls)
# Data DOI: 10.7910/DVN/UOQNJF
# License: CC0 1.0, no terms of use. The download is behind a Dataverse
#   guestbook (contact details only), so this script does NOT fetch: pass the
#   folder holding the downloaded files. Cleared for IRW by Ben, 2026-12-17.
# Paper: Irwin, D. E., et al. (2015). Correlation of PROMIS scales and clinical
#   measures among chronic obstructive pulmonary disease patients with and
#   without exacerbations. Quality of Life Research, 24(4), 999-1009.
#
# Usage:
#   python3 data/promis_copd.py /path/to/UOQNJF/
#
# Study (protocol "Validation of PROMIS Banks with COPD Exacerbations"): a
#   prospective PROMIS validation study of 188 adults with COPD at UNC, Duke,
#   Pittsburgh and Evanston Northwestern, enrolled either during an acute
#   exacerbation or when stable, followed for about 3 months. One row per
#   person x assessment (2,796 rows); `Assmnt` -> wave, unchanged:
#     1      baseline clinic visit (PROMIS CATs and short forms, globals, SGRQ,
#            PSQI, FACIT-Dyspnea, first EXACT-PRO diary)
#     2-8    EXACT-PRO daily diary, days 1-7 after baseline (IVR)
#     9-20   weekly IVR calls, weeks 1-12 (PROMIS items: physical function,
#            fatigue and anxiety in weeks 1-3 of each 4-week cycle, social
#            satisfaction and depression in week 4)
#     21     3-month clinic visit (same battery as baseline)
#   The deposit does not label `Assmnt`; the mapping is read off which
#   instruments each value carries against the protocol's schedule (EXACT on
#   1-8 and 21; global assessment of change on 9-13 and 20-21, i.e. weeks
#   1-5 and 12; no anxiety items on 12/16/20, the "week 4" calls).
#
# Tables (one per instrument; instrument membership is the data dictionary's
#   own section for each variable):
#   PROMIS v1.0 item banks, each with its short form: physical function,
#   fatigue, anxiety, depression, anger, pain impact, pain behavior,
#   satisfaction with discretionary social activities (DSA), satisfaction with
#   social roles (SR). The deposit stores a bank item twice, as <item>_Bank and
#   <item>_SF, and a short-form item is also a bank item (same ID, same
#   wording, same codes). Items ship under the dictionary's item ID (EDANX01,
#   PFA11, ...), and `trial_form` says which deposit column the response came
#   from ("bank" or "short_form"). Most person-assessments have an item in one
#   column only, but in 11-14 records per bank (mostly Duke, where the whole
#   bank was given as a fixed form) the same item was answered twice in one
#   visit, sometimes with different answers; trial_form keeps both. The bank
#   columns hold the CAT's picks at the clinic visits and the items read out on
#   the IVR calls.
#   PROMIS global items (Global01 is deposited as "GeneralHealth").
#   FACIT-Dyspnea: dyspnea severity (facit_*, 0-3) and functional limitations
#   (facit2_*, 0-3) are separate tables. Severity code 4 ("I did not do this in
#   the past 7 days") is not a severity and is dropped; the facit3_* follow-up
#   (why not done) is a routing question and is not built. The limitations
#   items ship as recorded; the protocol's scoring rule that scores
#   breathlessness-related avoidance as 3 is NOT applied.
#   St George's Respiratory Questionnaire, 49 items (sgrq02-10, 13-33, 35-53;
#   1/2 = true/false or yes/no items, 1-4 and 1-5 frequency and severity
#   items, as coded in the dictionary). Not built: sgrq01 (current-health
#   rating asked before the questionnaire), sgrq12 (job question, code 4 =
#   never had a job), sgrq34 (receiving treatment: a routing yes/no),
#   sgrq101 (free text).
#   Pittsburgh Sleep Quality Index frequency and rating items psqi05-psqi18
#   (0-3). psqi01-04 are bedtime, minutes to fall asleep, rise time and hours of
#   sleep: measured quantities, not responses (#1700).
#   EXACT-PRO daily diary, exact1-14 (1-5; items 9-11 add 6 = "too breathless
#   to do these", the item's most severe option, kept).
#
# HELD / not built: the mMRC dyspnea grade and the two global-assessment-of-
#   change questions (single items); s-TOFHLA (scores only); every derived
#   score (PROMIS theta/SE, sf_* T-scores, dysp/fl IRT scores, SGRQ, PSQI and
#   EXACT totals); clinical, medication, spirometry and eligibility forms.
#
# Responses are RAW as coded in the deposit; nothing is reverse scored (e.g.
#   FATIMP40 and the physical-function items are coded 5 = best as
#   administered; PROMIS pain behavior 1 = "had no pain" is the bank's lowest
#   category). The .sav carries no value labels; every observed value is
#   checked against the codes the PDF dictionary lists for the item.
#
# Covariates (constant within person in the deposit): age in years (dem02),
#   gender (dem03), hispanic (dem04, 1 = yes), education (Socio07, the
#   dictionary's nine levels), enrollment group (bclinra16: exacerbation or
#   stable; one "not enrolled" code and two blanks -> missing). NOT carried:
#   login (the study ID; id is renumbered 1..188 in login order), site, race
#   checkboxes and free text, relationship and occupation, height, weight, all
#   clinical fields, dates.
#
# Item text: NOT extracted (PROMIS wording is HealthMeasures', ruling
#   2026-09-05; FACIT, SGRQ, PSQI and EXACT wording belongs to their owners).

import sys
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
SAV = "promis_w2_copd_di.sav"

# PROMIS v1.0 banks: (table stem, construct, bank items, short-form items,
# codes), item IDs as listed in the dictionary's "PROMIS <x> Bank v1" and
# "PROMIS <x> SF v1" sections.
BANKS = [
    ("physical_function", "PROMIS Physical Function v1.0", """
     PFA1 PFA3 PFA4 PFA5 PFA6 PFA7 PFA8 PFA9 PFA10 PFA11 PFA12 PFA13 PFA14
     PFA15 PFA16 PFA17 PFA18 PFA19 PFA20 PFA21 PFA22 PFA23 PFA25 PFA28 PFA29
     PFA30 PFA31 PFA32 PFA33 PFA34 PFA35 PFA36 PFA37 PFA38 PFA39 PFA40 PFA41
     PFA42 PFA43 PFA44 PFA45 PFA47 PFA48 PFA49 PFA50 PFA51 PFA52 PFA53 PFA54
     PFA55 PFA56 PFB1 PFB3 PFB5 PFB7 PFB8 PFB9 PFB10 PFB11 PFB12 PFB13 PFB14
     PFB15 PFB16 PFB17 PFB18 PFB19 PFB20 PFB21 PFB22 PFB23 PFB24 PFB25 PFB26
     PFB27 PFB28 PFB29 PFB30 PFB31 PFB32 PFB33 PFB34 PFB36 PFB37 PFB39 PFB40
     PFB41 PFB42 PFB43 PFB44 PFB48 PFB49 PFB50 PFB51 PFB54 PFB56 PFC6 PFC7
     PFC10 PFC12 PFC13 PFC20 PFC29 PFC31 PFC32 PFC33 PFC34 PFC35 PFC36 PFC37
     PFC38 PFC39 PFC40 PFC41 PFC43 PFC45 PFC46 PFC47 PFC49 PFC51 PFC52 PFC53
     PFC54 PFC56""",
     "PFA1 PFA3 PFA5 PFA11 PFA16 PFA55 PFB26 PFC36 PFC37 PFC45", range(1, 6)),
    ("fatigue", "PROMIS Fatigue v1.0", """
     FATIMP1 FATIMP2 FATIMP3 FATIMP4 FATIMP5 FATIMP6 FATIMP8 FATIMP9 FATIMP10
     FATIMP11 FATIMP13 FATIMP14 FATIMP15 FATIMP16 FATIMP17 FATIMP18 FATIMP19
     FATIMP20 FATIMP21 FATIMP22 FATIMP24 FATIMP25 FATIMP26 FATIMP27 FATIMP28
     FATIMP29 FATIMP30 FATIMP33 FATIMP34 FATIMP35 FATIMP36 FATIMP37 FATIMP38
     FATIMP40 FATIMP42 FATIMP43 FATIMP44 FATIMP45 FATIMP47 FATIMP48 FATIMP49
     FATIMP50 FATIMP51 FATIMP52 FATIMP53 FATIMP55 FATIMP56 FATEXP2 FATEXP5
     FATEXP6 FATEXP7 FATEXP12 FATEXP13 FATEXP16 FATEXP18 FATEXP19 FATEXP20
     FATEXP21 FATEXP22 FATEXP24 FATEXP26 FATEXP28 FATEXP29 FATEXP31 FATEXP34
     FATEXP35 FATEXP36 FATEXP38 FATEXP40 FATEXP41 FATEXP42 FATEXP43 FATEXP44
     FATEXP45 FATEXP46 FATEXP48 FATEXP49 FATEXP50 FATEXP51 FATEXP52 FATEXP54
     FATEXP56 HI7 HI12 An1 An2 An3 An4 An8 An12 An14 An15 An16 An5 An7""",
     "FATIMP21 FATIMP30 FATIMP33 FATIMP40 FATEXP5 FATEXP18 FATEXP20", range(1, 6)),
    ("anxiety", "PROMIS Emotional Distress - Anxiety v1.0", """
     EDANX01 EDANX02 EDANX03 EDANX05 EDANX07 EDANX08 EDANX12 EDANX13 EDANX16
     EDANX18 EDANX20 EDANX21 EDANX24 EDANX26 EDANX27 EDANX30 EDANX33 EDANX37
     EDANX40 EDANX41 EDANX44 EDANX46 EDANX47 EDANX48 EDANX49 EDANX51 EDANX53
     EDANX54 EDANX55""",
     "EDANX01 EDANX05 EDANX30 EDANX40 EDANX46 EDANX53 EDANX54", range(1, 6)),
    ("depression", "PROMIS Emotional Distress - Depression v1.0", """
     EDDEP04 EDDEP05 EDDEP06 EDDEP07 EDDEP09 EDDEP14 EDDEP17 EDDEP19 EDDEP21
     EDDEP22 EDDEP23 EDDEP26 EDDEP27 EDDEP28 EDDEP29 EDDEP30 EDDEP31 EDDEP35
     EDDEP36 EDDEP39 EDDEP41 EDDEP42 EDDEP44 EDDEP45 EDDEP46 EDDEP48 EDDEP50
     EDDEP54""",
     "EDDEP04 EDDEP05 EDDEP06 EDDEP17 EDDEP22 EDDEP29 EDDEP36 EDDEP41", range(1, 6)),
    ("anger", "PROMIS Emotional Distress - Anger v1.0", """
     EDANG01 EDANG03 EDANG04 EDANG05 EDANG06 EDANG07 EDANG09 EDANG10 EDANG11
     EDANG15 EDANG16 EDANG17 EDANG18 EDANG21 EDANG22 EDANG25 EDANG26 EDANG28
     EDANG30 EDANG31 EDANG35 EDANG37 EDANG42 EDANG45 EDANG47 EDANG48 EDANG54
     EDANG55 EDANG56""",
     "EDANG03 EDANG06 EDANG09 EDANG15 EDANG25 EDANG28 EDANG30 EDANG35", range(1, 6)),
    ("pain_impact", "PROMIS Pain Impact (Interference) v1.0", """
     PAININ1 PAININ3 PAININ5 PAININ6 PAININ8 PAININ9 PAININ10 PAININ11
     PAININ12 PAININ13 PAININ14 PAININ16 PAININ17 PAININ18 PAININ19 PAININ20
     PAININ22 PAININ24 PAININ26 PAININ29 PAININ31 PAININ32 PAININ34 PAININ35
     PAININ36 PAININ37 PAININ38 PAININ40 PAININ42 PAININ46 PAININ47 PAININ48
     PAININ49 PAININ50 PAININ51 PAININ52 PAININ53 PAININ54 PAININ55 PAININ56
     PAININ39""",
     "PAININ3 PAININ8 PAININ9 PAININ10 PAININ14 PAININ26", range(1, 6)),
    ("pain_behavior", "PROMIS Pain Behavior v1.0", """
     PAINBE2 PAINBE3 PAINBE6 PAINBE8 PAINBE9 PAINBE11 PAINBE13 PAINBE16
     PAINBE17 PAINBE18 PAINBE21 PAINBE22 PAINBE23 PAINBE24 PAINBE25 PAINBE26
     PAINBE27 PAINBE28 PAINBE29 PAINBE31 PAINBE32 PAINBE33 PAINBE34 PAINBE35
     PAINBE37 PAINBE38 PAINBE39 PAINBE40 PAINBE41 PAINBE42 PAINBE43 PAINBE44
     PAINBE45 PAINBE46 PAINBE47 PAINBE48 PAINBE49 PAINBE50 PAINBE51""",
     "PAINBE2 PAINBE3 PAINBE8 PAINBE24 PAINBE25 PAINBE37 PAINBE45", range(1, 7)),
    ("social_dsa", "PROMIS Satisfaction with Discretionary Social Activities v1.0", """
     SRPSAT05 SRPSAT10 SRPSAT19 SRPSAT20 SRPSAT23 SRPSAT25 SRPSAT33 SRPSAT34
     SRPSAT36 SRPSAT37 SRPSAT48 SRPSAT52""",
     "SRPSAT05 SRPSAT10 SRPSAT20 SRPSAT23 SRPSAT25 SRPSAT33 SRPSAT48", range(1, 6)),
    ("social_roles", "PROMIS Satisfaction with Social Roles v1.0", """
     SRPSAT06 SRPSAT07 SRPSAT08 SRPSAT09 SRPSAT21 SRPSAT22 SRPSAT24 SRPSAT35
     SRPSAT38 SRPSAT39 SRPSAT47 SRPSAT49 SRPSAT50 SRPSAT51""",
     "SRPSAT06 SRPSAT07 SRPSAT24 SRPSAT39 SRPSAT49 SRPSAT50 SRPSAT51", range(1, 6)),
]

FACIT_ACTS = ["06", "10", "15", "19", "20", "21", "23", "26", "30", "45"]
SGRQ_ITEMS = ([f"sgrq{i:02d}" for i in range(2, 11)] + [f"sgrq{i}" for i in range(13, 34)]
              + [f"sgrq{i}" for i in range(35, 54)])
SGRQ_CODES = {**{f"sgrq{i:02d}": range(1, 6) for i in (2, 3, 4, 5, 6, 8)},
              "sgrq07": range(1, 5), "sgrq09": range(1, 3), "sgrq10": range(1, 5),
              "sgrq53": range(1, 5)}
GLOBAL_CODES = {"GeneralHealth": range(1, 6), "Global07": range(0, 11),
                **{f"Global{i:02d}": range(1, 6) for i in (2, 3, 4, 5, 6, 8, 9, 10)}}

# (table stem, construct, {item: codes}, drop codes)
FIXED = [
    ("global", "PROMIS Global Health items", GLOBAL_CODES, ()),
    ("facit_dyspnea", "FACIT-Dyspnea: dyspnea severity",
     {f"facit_{a}": range(0, 4) for a in FACIT_ACTS}, (4,)),
    ("facit_limitations", "FACIT-Dyspnea: functional limitations",
     {f"facit2_{a}": range(0, 4) for a in FACIT_ACTS}, ()),
    ("sgrq", "St George's Respiratory Questionnaire",
     {i: SGRQ_CODES.get(i, range(1, 3)) for i in SGRQ_ITEMS}, ()),
    ("psqi", "Pittsburgh Sleep Quality Index",
     {f"psqi{i:02d}": range(0, 4) for i in range(5, 19)}, ()),
    ("exact", "EXACT-PRO daily diary",
     {f"exact{i}": (range(1, 7) if i in (9, 10, 11) else range(1, 6)) for i in range(1, 15)},
     ()),
]

EDUC = {1: "5th grade or less", 2: "6th grade", 3: "7th grade", 4: "8th grade",
        5: "some high school", 6: "high school graduate or GED",
        7: "some college, technical or associate degree", 8: "college degree (BA/BS)",
        9: "advanced degree (MA, PhD, MD)"}

# Expected (persons, items, rows), checked on every run.
EXPECTED = {
    "promis_copd_physical_function": (188, 124, 21043),
    "promis_copd_fatigue": (187, 95, 18075),
    "promis_copd_anxiety": (186, 29, 13931),
    "promis_copd_depression": (186, 28, 6900),
    "promis_copd_anger": (185, 29, 3559),
    "promis_copd_pain_impact": (185, 41, 3792),
    "promis_copd_pain_behavior": (185, 39, 4136),
    "promis_copd_social_dsa": (184, 12, 6006),
    "promis_copd_social_roles": (184, 14, 6116),
    "promis_copd_global": (185, 10, 3331),
    "promis_copd_facit_dyspnea": (183, 10, 2582),
    "promis_copd_facit_limitations": (183, 10, 2624),
    "promis_copd_sgrq": (185, 49, 16033),
    "promis_copd_psqi": (183, 14, 4582),
    "promis_copd_exact": (184, 14, 17036),
}


def load(folder: Path):
    d, _ = pyreadstat.read_sav(str(folder / SAV), disable_datetime_conversion=True)
    assert d.shape == (2796, 926), d.shape
    assert not d.duplicated(["login", "Assmnt"]).any()
    assert d["login"].nunique() == 188
    person = ["dem02", "dem03", "dem04", "Socio07", "bclinra16"]
    assert (d.groupby("login")[person].nunique(dropna=True) <= 1).all().all()
    logins = sorted(d["login"].unique())
    d["id"] = d["login"].map({v: i + 1 for i, v in enumerate(logins)}).astype(int)
    d["wave"] = d["Assmnt"].astype(int)
    assert set(d["wave"]) == set(range(1, 22))
    p = d.sort_values("wave").groupby("id")[person].first()
    cov = pd.DataFrame(index=p.index)
    cov["cov_age"] = p["dem02"].astype("Int64")
    cov["cov_gender"] = p["dem03"].map({1: "male", 2: "female"})
    cov["cov_hispanic"] = p["dem04"].astype("Int64")
    cov["cov_education"] = p["Socio07"].map(EDUC)
    cov["cov_enrollment"] = p["bclinra16"].map({1: "exacerbation", 2: "stable"})
    assert cov["cov_gender"].notna().all() and cov["cov_age"].between(40, 90).all()
    return d, cov


def melt(d, col, item, codes, drop=()):
    x = pd.DataFrame({"id": d["id"], "wave": d["wave"], "resp": d[col]}).dropna(subset=["resp"])
    x = x[~x["resp"].isin(drop)]
    assert (x["resp"] == x["resp"].round()).all(), col
    bad = set(x["resp"].astype(int)) - set(codes)
    assert not bad, (col, bad)
    x["item"] = item
    return x


def build(folder: Path):
    d, cov = load(folder)
    tables = {}
    for stem, construct, bank, sf, codes in BANKS:
        bank, sf = bank.split(), sf.split()
        assert set(sf) <= set(bank) and len(set(bank)) == len(bank)
        parts = []
        for form, items, suffix in (("bank", bank, "_Bank"), ("short_form", sf, "_SF")):
            for item in items:
                x = melt(d, item + suffix, item, codes)
                x["trial_form"] = form
                parts.append(x)
        t = pd.concat(parts, ignore_index=True)
        pv = {i: list(codes) for i in bank}
        tables[f"promis_copd_{stem}"] = (t, pv, {i: construct for i in bank})
    for stem, construct, items, drop in FIXED:
        t = pd.concat([melt(d, c, c, codes, drop) for c, codes in items.items()],
                      ignore_index=True)
        pv = {i: list(c) for i, c in items.items()}
        tables[f"promis_copd_{stem}"] = (t, pv, {i: construct for i in items})
    out = {}
    for name, (t, pv, cl) in tables.items():
        t["resp"] = t["resp"].astype(int)
        t = t.merge(cov, left_on="id", right_index=True, how="left", validate="many_to_one")
        cols = ["id", "item", "resp", "wave"]
        cols += [c for c in t.columns if c.startswith("trial_")]
        cols += list(cov.columns)
        out[name] = (t[cols], pv, cl)
    return out


def finish(name, t, pv, cl):
    keys = ["id", "wave", "item"] + [c for c in t.columns if c.startswith("trial_")]
    t = t.sort_values(keys).reset_index(drop=True)
    assert not t.duplicated(keys).any(), name
    n = (t["id"].nunique(), t["item"].nunique(), len(t))
    assert n[0] >= 100, (name, n)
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
    assert n == EXPECTED.get(name), (name, n, EXPECTED.get(name))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    return (f"{name}.csv: rows={len(t)} ids={n[0]} items={n[1]} "
            f"resp={t['resp'].min()}-{t['resp'].max()} waves={t['wave'].nunique()}")


def convert(argv) -> None:
    if len(argv) != 1:
        sys.exit("usage: python3 data/promis_copd.py <folder holding promis_w2_copd_di.sav>")
    tables = build(Path(argv[0]))
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
