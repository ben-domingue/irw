#!/usr/bin/env python3
# Source: Harvard Dataverse, PROMIS Neuropathic Pain Dataset.
#   https://doi.org/10.7910/DVN/TJ9MNM  (neuropath_adults_07192018.sas7bdat,
#   neuropath_peds_07182018.sas7bdat, "Neuropathic Pain Adult Data Dictionary
#   7.19.18.xlsx", "Neuropathic Pain Pediatric Data Dictionary 7.19.18.xlsx",
#   and the author manuscript of Askew et al. 2016)
# Data DOI: 10.7910/DVN/TJ9MNM
# Paper: Askew RL, Cook KF, Keefe FJ, et al. (2016). A PROMIS measure of
#   neuropathic pain quality. Value in Health 19(5), 623-630.
#   doi:10.1016/j.jval.2016.02.009
# License: CC0 1.0, no terms of use. The download is behind a Dataverse
#   guestbook (contact details only), so this script does NOT fetch: pass the
#   folder holding the downloaded files. Cleared for redistribution by Ben,
#   2026-12-16.
#
# Usage: python data/promisnp.py <folder with the deposit's files>
#
# Study: adults recruited with diabetic neuropathy, chemotherapy-induced
#   peripheral neuropathy, rheumatoid arthritis, osteoarthritis (the paper's
#   four groups) plus a fibromyalgia group that the deposit carries and the
#   paper does not describe (data_source). They answered the 42 candidate
#   pain-quality items, 26 affective pain items and PROMIS measures, on paper
#   (short forms) or online in Assessment Center (CAT), so the pain
#   interference and pain behavior banks are sparse by design. A separate
#   pediatric sample (8-19 years, CHOP and Cincinnati Children's, chronic pain
#   conditions or JIA) answered pediatric pain-quality, pain-behavior and
#   PROMIS pediatric short forms. The two samples are different people:
#   separate tables (promisnp_adult_*, promisnp_peds_*).
#
# Instrument boundaries are the dictionaries' sheets, split further where a
#   sheet holds several instruments:
#   * adult "PROMIS-29" sheet -> one table per PROMIS-29 domain; its four pain
#     interference items are PAININ bank items and join the pain interference
#     table (one column per item in the file, so no item is doubled).
#   * adult "Neuropathic Pain", "Nociceptive Pain" and "General Pain" sheets:
#     the paper's 42-item candidate pain-quality pool (0-4) was administered as
#     one pool, from which the 5-item PQ-Neuro scale was derived, so the 42
#     items ship as one table; the 26 affective items (0/1, the paper's
#     "26 affective pain items") are a second table.
#   * pediatric "SF Scores" sheet holds three PROMIS pediatric short forms
#     (pain interference, depression 8a, fatigue 10a). Item membership was
#     checked against the deposit's raw scores: the depression and fatigue
#     item sums equal peds_depression_8a_raw / peds_fatigue_10a_raw for 99% of
#     children. Pain interference 8a cannot be reconstructed because Q9004 is
#     empty in the file; the 7 remaining items ship.
#   * pediatric "Pain Intensity" sheet: 0-10 numeric ratings (int1-4: worst,
#     least, average, now) and 0-4 verbal ratings (pedsintense1-3,
#     extrapainintense) are two formats -> two tables.
#   * pediatric "Pain Quality" sheet: 0-4 sensory items and 0/1 affective
#     items -> two tables, as for adults.
#
# Responses are RAW as collected; no reverse scoring (Sleep116, Global items
#   run as administered). "Had no pain" is a scored option of the pain
#   behavior items (adult code 1, pediatric code 0) and is kept. Every
#   observed value is checked against the codes the dictionary lists.
#
# Held (not built):
#   * PainInt_C1 (pediatric "hard to play sports when I had pain"): listed in
#     the Pain Behavior sheet with that sheet's 0-5 codes, but it is a pain
#     interference item and its observed values are 0-4 only; which coding is
#     right cannot be told from the deposit.
#   * single items: pediatric global health (global_peds), Faces Pain Scale
#     (FPS1). Not item responses: T-scores, thetas, SEs, raw sums, the pain-map
#     bitmasks and body-region checkboxes, CAM use, diabetes clinical form,
#     comorbidity checklists.
#   * adults: two PINs (PIN08205, PIN67794) each appear twice, once in the
#     DIABETES and once in the CANCER group, with different answers. Whether
#     these are one person enrolled twice cannot be told; their 4 rows are
#     dropped (959 adults remain).
#
# Covariates: adults -- age (the deposit top-codes at 90; one 62.9 is
#   floored to 62), gender, hispanic
#   (0/1), race (dictionary labels), education (dictionary labels), condition
#   group (data_source). Children -- age, gender, diagnosis group (rf1c),
#   recruiting site (from_set). The pediatric socio04/socio05 columns do not
#   carry the codes the dictionary gives them (socio04 "hispanic 0/1" holds
#   1-9), so pediatric ethnicity and race are not carried. NOT carried: PIN
#   and study codes (ids are renumbered), height, weight, income, occupation,
#   years since diagnosis, ICD-9 codes and free-text diagnoses, proxy
#   (parent) demographics.
#
# Item text: NOT extracted (PROMIS wording is HealthMeasures', ruling
#   2026-09-05; the PCS-C is a copyrighted legacy instrument).

import re
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
ADULT_DATA = "neuropath_adults_07192018.sas7bdat"
PEDS_DATA = "neuropath_peds_07182018.sas7bdat"
ADULT_DICT = "Neuropathic Pain Adult Data Dictionary 7.19.18.xlsx"
PEDS_DICT = "Neuropathic Pain Pediatric Data Dictionary 7.19.18.xlsx"

RACE = {0: "white", 1: "black", 2: "asian", 3: "latino", 4: "native american",
        5: "native hawaiian", 6: "multiracial"}
EDUC = {1: "some high school", 2: "high school or GED",
        3: "some college, technical degree or AA", 4: "college degree (BA/BS)",
        5: "advanced degree"}
CONDITION = {"RA": "rheumatoid arthritis", "OSTEO": "osteoarthritis",
             "FIBRO": "fibromyalgia", "DIABETES": "diabetic neuropathy",
             "CANCER": "chemotherapy-induced neuropathy"}
PEDS_DIAG = {1: "chronic pain condition", 2: "juvenile idiopathic arthritis"}
PEDS_SITE = {0: "CHOP", 1: "CCHMC"}
DUP_PINS = {"PIN08205", "PIN67794"}

PEDS_DEP = ["Q228R1", "Q3477R1", "Q461R1", "Q488R1", "Q5035R1", "Q5041R1",
            "Q711R1", "Q712R1"]
PEDS_FAT = ["Q2876R1", "Q4196R1", "Q4208bR2", "Q4210R2", "Q4212R1", "Q4213R1",
            "Q4220R1", "Q4221R1", "Q4239aR2", "Q4241R2"]
PEDS_PI = ["Q1698bR1", "Q1703R1", "Q2035R1", "Q2045R1", "Q2049R1", "Q2180R1",
           "Q3793R1", "Q9004"]
PEDS_HELD = {"PainInt_C1"}

# table -> expected number of non-empty items
N_ITEMS = {
    "promisnp_adult_global": 10, "promisnp_adult_pf": 4,
    "promisnp_adult_anxiety": 4, "promisnp_adult_depression": 4,
    "promisnp_adult_fatigue": 4, "promisnp_adult_sleep": 4,
    "promisnp_adult_satsr": 4, "promisnp_adult_painint": 27,
    "promisnp_adult_painbeh": 24, "promisnp_adult_painintens": 3,
    "promisnp_adult_painqual": 42, "promisnp_adult_painqual_affect": 26,
    "promisnp_peds_painint": 7, "promisnp_peds_depression": 8,
    "promisnp_peds_fatigue": 10, "promisnp_peds_painbeh": 47,
    "promisnp_peds_pcs": 13, "promisnp_peds_painnrs": 4,
    "promisnp_peds_painintens": 4, "promisnp_peds_painqual": 36,
    "promisnp_peds_painqual_affect": 23,
}


def read_dictionary(path):
    """[(sheet, variable, {codes})] for every variable with coded responses."""
    out = []
    for sheet, df in pd.read_excel(path, sheet_name=None, header=None).items():
        if df.shape[1] < 4:  # Table of Contents
            continue
        for _, r in df.iloc[1:].iterrows():
            if pd.isna(r[0]) or pd.isna(r[3]):
                continue
            codes = {int(c) for c in re.findall(r"(?:^|\s)(\d+)\s*=", str(r[3]))}
            if codes:
                out.append((sheet, str(r[0]).strip(), codes))
    return out


def adult_table(sheet, var, codes):
    if sheet == "PROMIS Global Health":
        return "promisnp_adult_global"
    if sheet == "PROMIS-29":
        for prefix, name in [("PFA", "pf"), ("EDANX", "anxiety"), ("EDDEP", "depression"),
                             ("HI7", "fatigue"), ("An3", "fatigue"), ("FATEXP", "fatigue"),
                             ("Sleep", "sleep"), ("SRPSAT", "satsr"), ("PAININ", "painint")]:
            if var.startswith(prefix):
                return f"promisnp_adult_{name}"
        raise ValueError(var)
    if sheet == "Pain Interference":
        return "promisnp_adult_painint"
    if sheet == "Pain Behavior":
        return "promisnp_adult_painbeh"
    if sheet == "Pain Intensity":
        return "promisnp_adult_painintens"
    if sheet in ("Neuropathic Pain", "Nociceptive Pain", "General Pain"):
        return ("promisnp_adult_painqual" if codes == {0, 1, 2, 3, 4}
                else "promisnp_adult_painqual_affect")
    return None  # demographics, comorbidities, pain map, CAM, clinical form


def peds_table(sheet, var, codes):
    if var in PEDS_HELD:
        return None
    if sheet == "SF Scores":
        for items, name in [(PEDS_DEP, "depression"), (PEDS_FAT, "fatigue"), (PEDS_PI, "painint")]:
            if var in items:
                return f"promisnp_peds_{name}"
        raise ValueError(var)
    if sheet == "Pain Behavior":
        return "promisnp_peds_painbeh"
    if sheet == "PCS Child":
        return "promisnp_peds_pcs"
    if sheet == "Pain Intensity":
        return "promisnp_peds_painnrs" if var.startswith("int") else "promisnp_peds_painintens"
    if sheet == "Pain Quality":
        return ("promisnp_peds_painqual" if codes == {0, 1, 2, 3, 4}
                else "promisnp_peds_painqual_affect")
    return None  # demographics, comorbidities, global health, pain map, clinical


def melt(d, base, entries, table_of):
    tables = {}
    for sheet, var, codes in entries:
        name = table_of(sheet, var, codes)
        if name is None:
            continue
        assert var in d.columns, (name, var)
        x = base.copy()
        x["item"] = var
        x["resp"] = d[var]
        x = x.dropna(subset=["resp"])
        if x.empty:  # dictionary lists the item, nobody answered it
            continue
        parts, pv, cl = tables.setdefault(name, ([], {}, {}))
        if var in pv:  # PAININ items listed in both PROMIS-29 and Pain Interference
            assert set(pv[var]) == codes, (name, var)
            continue
        assert (x["resp"] == x["resp"].round()).all(), (name, var)
        x["resp"] = x["resp"].astype(int)
        bad = set(x["resp"]) - codes
        assert not bad, (name, var, bad, codes)
        parts.append(x)
        pv[var], cl[var] = sorted(codes), sheet
    out = {}
    for name, (parts, pv, cl) in tables.items():
        t = pd.concat(parts, ignore_index=True)
        assert t["item"].nunique() == N_ITEMS[name], (name, t["item"].nunique())
        cols = ["id", "item", "resp"] + [c for c in base.columns if c.startswith("cov_")]
        out[name] = (t[cols], pv, cl)
    return out


def build_adults(folder):
    d = pd.read_sas(folder / ADULT_DATA, encoding="latin1")
    assert d.shape == (963, 337), d.shape
    assert set(d.loc[d["pin"].duplicated(keep=False), "pin"]) == DUP_PINS
    d = d[~d["pin"].isin(DUP_PINS)].reset_index(drop=True)
    assert d["pin"].is_unique and len(d) == 959
    base = pd.DataFrame({
        "id": range(1, len(d) + 1),
        # one age is recorded as 62.9; whole years (floor), like every other
        "cov_age": d["socio02"].apply(lambda a: a // 1).astype("Int64"),
        "cov_gender": d["socio03"].map({1: "male", 2: "female"}),
        "cov_hispanic": d["socio04"].astype("Int64"),
        "cov_race": d["socio05"].map(RACE),
        "cov_education": d["socio07"].map(EDUC),
        "cov_condition": d["data_source"].map(CONDITION),
    })
    assert base["cov_condition"].notna().all()
    for c, src in [("cov_gender", "socio03"), ("cov_race", "socio05"), ("cov_education", "socio07")]:
        assert (base[c].notna() == d[src].notna()).all(), c
    assert set(base["cov_hispanic"].dropna()) <= {0, 1}
    return melt(d, base, read_dictionary(folder / ADULT_DICT), adult_table)


def build_peds(folder):
    d = pd.read_sas(folder / PEDS_DATA, encoding="latin1")
    assert d.shape == (309, 273), d.shape
    assert d["Pin"].is_unique
    assert d["Q9004"].isna().all()
    base = pd.DataFrame({
        "id": range(1, len(d) + 1),
        "cov_age": d["socio02"].astype("Int64"),
        "cov_gender": d["socio03"].map({1: "male", 2: "female"}),
        "cov_diagnosis": d["rf1c"].map(PEDS_DIAG),
        "cov_site": d["from_set"].map(PEDS_SITE),
    })
    for c in base.columns[1:]:
        assert base[c].notna().all(), c
    entries = read_dictionary(folder / PEDS_DICT)
    # the PCS-C rows list codes 4..0 and the pain behavior rows 5..0
    return melt(d, base, entries, peds_table)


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
        sys.exit("usage: promisnp.py <folder with the TJ9MNM files>")
    folder = Path(argv[0])
    tables = {**build_adults(folder), **build_peds(folder)}
    assert set(tables) == set(N_ITEMS), set(tables) ^ set(N_ITEMS)
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
