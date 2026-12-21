#!/usr/bin/env python3
# Source: Harvard Dataverse, "PROMIS 2 Sleep Wake" (Pilkonis, 2016).
#   https://doi.org/10.7910/DVN/XESLRZ  (All_SleepWake_for_SCC_022311.sav, its
#   SPSS codebook "All_SleepWake_for_SCC_022311 codebook.doc", and "PROMIS II
#   Sleep-wake function protocol.doc")
# Data DOI: 10.7910/DVN/XESLRZ
# License: CC0 1.0, no terms of use (Dataverse dataset API, checked
#   2026-12-16). The download is behind a guestbook that asks for contact
#   details only; Ben completed it and cleared the deposit for redistribution
#   on 2026-12-16. The raw files are therefore NOT fetched: pass the folder
#   holding the .sav as the first argument.
#
# Study: despite the deposit's title and its PROMIS II protocol (a 210-person
#   CAT validation study), the data file is the PROMIS I sleep-wake item-bank
#   calibration sample of Buysse et al. (2010): 2,252 adults, of whom 1,259 are
#   a general internet (Polimetrix/YouGov) sample, 734 an internet clinical
#   sample and 259 patients from Pittsburgh sleep, medical and psychiatric
#   clinics (the file's own "Type" variable; counts match the paper). One
#   assessment per person; no wave.
#
# Tables (one per instrument; item names are the deposit's variable names,
#   which are the official PROMIS item IDs):
#   - PROMIS Sleep Disturbance item bank v1.0 (27 items) and Sleep-Related
#     Impairment item bank v1.0 (16 items). The file holds the whole candidate
#     pool (126 SleepN items; Sleep49 and Sleep51 are absent); bank membership is taken from the PROsetta Stone
#     wave 2 data dictionary (doi:10.7910/DVN/WVHAGN, sections "PROMIS Sleep
#     Disturbance" and "PROMIS Sleep-related Impairment"), listed below.
#   - PROMIS Global Health (Global01-Global10)
#   - Epworth Sleepiness Scale (ESS1-ESS8)
#   - PSQI rated items PSQI5-PSQI17 (0-3). PSQI1-4 (clock times, minutes,
#     hours) and PSQI18 (bed-partner status, not scored) are not items.
#   - EQ-5D-3L descriptive system (Socio12-Socio16, 1-3)
#   NOT built: the 83 candidate pool items that are in neither final bank
#   (habits, clock times, nap length, dream counts, etc.); held for a ruling.
#
# Responses are RAW as coded in the deposit: PROMIS items 0-4 (Global 1-5,
#   Global07 0-10), ESS/PSQI 0-3, EQ-5D 1-3. No reverse scoring: positively
#   worded sleep items (e.g. Sleep109, Sleep116) are coded in the order
#   administered (0 = Very good / Very much). Every observed value is checked
#   against the item's SPSS value labels; the file uses 8/9 (98/99) for
#   skipped / not asked, and none occur in the shipped items.
#
# WARNING, value labels vs data: for 20 shipped items the .sav's value labels
#   run opposite to the stored data. Checked by correlation with Global07
#   (pain 0-10) and Sleep20 ("I had a problem with my sleep"), |r| 0.3-0.7,
#   every one with the sign the labels contradict:
#   - Global01-Global06, Global09: labels say 1 = Poor / Not at all ... 5 =
#     Excellent / Completely; the data have 1 = best, 5 = worst (higher = worse
#     health, like Global07, Global08, Global10).
#   - Sleep4, Sleep42, Sleep105, Sleep107, Sleep109, Sleep110, Sleep115,
#     Sleep116, Sleep119, Sleep120 (positively worded): labels put the good
#     anchor at 0; the data have higher = better sleep / more energy.
#   So in the shipped tables every Global item is higher = worse, and in the two
#   sleep banks the ten positively worded items run opposite to the rest.
#   Nothing is recoded; the permitted-value check uses the label CODES only.
#
# id: CaseID (survey/clinic case key) is dropped; id is renumbered 1..2252 in
#   file order. Covariates: sample (Type label), age in years (as published),
#   gender, hispanic (0/1), education (the codebook's labels). NOT carried:
#   race checkboxes, marital status, employment, income, height, weight,
#   medication and hospital use.
#
# Item text: NOT extracted (PROMIS wording is HealthMeasures', ruling
#   2026-09-05; ESS, PSQI and EQ-5D wording is not ours to ship).

import sys
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
SAV = "All_SleepWake_for_SCC_022311.sav"

SLEEP_DIST = ["Sleep42", "Sleep105", "Sleep107", "Sleep110", "Sleep115",
              "Sleep116", "Sleep20", "Sleep44", "Sleep45", "Sleep50", "Sleep65",
              "Sleep67", "Sleep68", "Sleep69", "Sleep70", "Sleep71", "Sleep72",
              "Sleep78", "Sleep86", "Sleep87", "Sleep90", "Sleep92", "Sleep93",
              "Sleep106", "Sleep108", "Sleep109", "Sleep125"]
SLEEP_IMP = ["Sleep4", "Sleep119", "Sleep120", "Sleep6", "Sleep7", "Sleep10",
             "Sleep11", "Sleep18", "Sleep19", "Sleep25", "Sleep27", "Sleep29",
             "Sleep30", "Sleep33", "Sleep123", "Sleep124"]
TABLES = {  # table -> (items, construct)
    "promis_sleepwake_sleep_dist": (SLEEP_DIST, "PROMIS Sleep Disturbance"),
    "promis_sleepwake_sleep_imp": (SLEEP_IMP, "PROMIS Sleep-Related Impairment"),
    "promis_sleepwake_global": ([f"Global{i:02d}" for i in range(1, 11)],
                                "PROMIS Global Health"),
    "promis_sleepwake_ess": ([f"ESS{i}" for i in range(1, 9)],
                             "Epworth Sleepiness Scale"),
    "promis_sleepwake_psqi": ([f"PSQI{i}" for i in range(5, 18)],
                              "Pittsburgh Sleep Quality Index"),
    "promis_sleepwake_eq5d3l": ([f"Socio{i}" for i in range(12, 17)], "EQ-5D-3L"),
}
MISSING_LABELS = {"skipped", "not asked"}
SAMPLE = {1: "Polimetrix general", 2: "Polimetrix clinical", 3: "Pittsburgh clinical"}


def build(raw_dir: str):
    d, meta = pyreadstat.read_sav(str(Path(raw_dir) / SAV))
    assert d.shape == (2252, 195), d.shape
    assert d["CaseID"].is_unique
    assert d["Type"].value_counts().to_dict() == {1: 1259, 2: 734, 3: 259}
    pool = [c for c in d.columns if c.startswith("Sleep")]
    assert len(pool) == 126 and set(SLEEP_DIST + SLEEP_IMP) <= set(pool)
    assert not set(SLEEP_DIST) & set(SLEEP_IMP)
    lab = meta.variable_value_labels
    edu = {k: v for k, v in lab["Socio07"].items() if k < 98}
    for c, ok in [("Socio02", range(18, 120)), ("Socio03", {1, 2}),
                  ("Socio04", {0, 1}), ("Socio07", edu)]:
        assert d[c].dropna().isin(list(ok)).all(), c
    cov = pd.DataFrame({
        "id": range(1, len(d) + 1),
        "cov_sample": d["Type"].map(SAMPLE),
        "cov_age": d["Socio02"].astype("Int64"),
        "cov_gender": d["Socio03"].map({1: "male", 2: "female"}),
        "cov_hispanic": d["Socio04"].astype("Int64"),
        "cov_education": d["Socio07"].map(edu),
    })
    tables = {}
    for name, (items, construct) in TABLES.items():
        assert len(items) == len(set(items))
        parts, pv, cl = [], {}, {}
        for col in items:
            allowed = {int(k) for k, v in lab[col].items()
                       if v.strip().lower() not in MISSING_LABELS}
            x = pd.DataFrame({"id": cov["id"], "resp": d[col]}).dropna(subset=["resp"])
            assert (x["resp"] == x["resp"].round()).all(), (name, col)
            bad = set(x["resp"].astype(int)) - allowed
            assert not bad, (name, col, bad, allowed)
            x["item"] = col
            parts.append(x)
            pv[col], cl[col] = sorted(allowed), construct
        t = pd.concat(parts, ignore_index=True)
        t["resp"] = t["resp"].astype(int)
        t = t.merge(cov, on="id", how="left", validate="many_to_one")
        t = t[["id", "item", "resp"] + [c for c in cov.columns if c != "id"]]
        tables[name] = (t, pv, cl)
    return tables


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
    if not argv:
        sys.exit("usage: promis_sleepwake.py <folder holding " + SAV + ">")
    tables = build(argv[0])
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
