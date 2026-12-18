#!/usr/bin/env python3
# Source: Harvard Dataverse, "Validation of PROMIS in Diverse Populations /
#   Clinical Study: Measuring Change in Fatigue".
#   https://doi.org/10.7910/DVN/BWKB4W  (Assessment Center export
#   "ST 1 & 2_Clinical_Study_Measuring_Change_in_Fatigue_8-15-2014" .xlsx,
#   sheets "Pivoted Data" and "Registration Data"; data dictionaries
#   "A.C. Data Dictionary 1/2_Clinical Study.pdf"; code book .docx)
# Data DOI: 10.7910/DVN/BWKB4W
# License: CC0 1.0, no guestbook, no restricted files (Dataverse dataset API,
#   checked 2026-12-16). Approved for IRW by Ben, 2026-12-16.
# Study: PROMIS clinical validation study at Fred Hutchinson / Seattle Cancer
#   Care Alliance (SCCA) and Lineberger (LCCC): 214 adults starting
#   chemotherapy for breast or gastrointestinal cancer, assessed online up to
#   six times about three weeks apart (Assessment 1-6 -> wave 1-6; 918
#   person-assessments). The deposited SPSS file holds only scores (CAT theta,
#   short-form and FACIT means) and is not used.
#
# Instruments (dictionary 1 lists each instrument's item IDs):
#   PROMIS Bank v1.0 - Fatigue, administered as a CAT; PROMIS SF v1.0 -
#   Fatigue 7a (FATEXP18 FATEXP20 FATEXP5 FATIMP21 FATIMP30 FATIMP33 FATIMP40);
#   FACIT-Fatigue (HI7 HI12 AN1 An2 An3 An4 An5 An7 An8 An12 An14 An15 An16);
#   PROMIS SF v1.0 - Sleep Disturbance 8b.
#   The dictionary lists every 7a item and every FACIT-Fatigue item as an item
#   of the PROMIS Fatigue bank too, and the pivoted export has ONE column per
#   item ID: when the CAT chose an item that a fixed form also gave, the two
#   administrations share a cell. Which instrument a given fatigue response came
#   from therefore cannot be recovered, and splitting the fatigue items into
#   CAT / 7a / FACIT tables would be a guess. All fatigue responses are
#   responses to PROMIS Fatigue bank items (same ID, same wording, same 1-5
#   codes), so they ship as ONE table, promis_fatchg_fatigue: the 13 FACIT
#   items and the 7 short-form items are near-complete at every assessment;
#   the other bank items are the CAT's sparse picks. Sleep Disturbance 8b is
#   the second table.
#
# Responses are RAW Assessment Center scores (1-5 for every item, per the
#   dictionary; positively worded items such as An5 "I have energy" and the
#   sleep-quality items are coded 5 = not at all / very poor as administered and
#   are not recoded). "SKIP" (item skipped) rows are dropped. Single-item
#   questions (Global08, fatigue global rating of change, performance status,
#   physical activity, diarrhoea, hot flashes) are not built.
#
# Covariates (Registration Data): gender (1 male / 2 female), age at
#   registration, hispanic (Ethncty 2 = Hispanic or Latino, 1 = not; -1 not
#   provided and 0 -> missing), cancer type, disease stage (1-4), research site.
#   NOT carried: registration comments (free text), off-study reason, prior
#   chemotherapy count, race (bitwise codes), the clinical lab sheet. StCode
#   (study code, assigned from 6000) is the id.
#
# Item text: NOT extracted (PROMIS wording is HealthMeasures', ruling
#   2026-09-05; FACIT wording is FACIT.org's).

import io
import sys
import time
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://dataverse.harvard.edu/api/access/datafile/{}?format=original"
XLSX_ID = 4822554

FACIT_F = ["HI7", "HI12", "AN1", "An2", "An3", "An4", "An5", "An7", "An8",
           "An12", "An14", "An15", "An16"]
SF_7A = ["FATEXP18", "FATEXP20", "FATEXP5", "FATIMP21", "FATIMP30", "FATIMP33",
         "FATIMP40"]
SLEEP_8B = ["Sleep108", "Sleep109", "Sleep110", "Sleep115", "Sleep116",
            "Sleep44", "Sleep87", "Sleep90"]
CODES = [1, 2, 3, 4, 5]


def fetch(fid: int, local: str | None = None) -> bytes:
    if local:
        return Path(local).read_bytes()
    for attempt in range(5):
        r = requests.get(API.format(fid), headers=UA, timeout=180)
        if r.status_code == 200 and len(r.content) > 1000:
            return r.content
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"file {fid} failed after 5 attempts")


def build(xlsx_path=None):
    raw = fetch(XLSX_ID, xlsx_path)
    p = pd.read_excel(io.BytesIO(raw), sheet_name="Pivoted Data")
    reg = pd.read_excel(io.BytesIO(raw), sheet_name="Registration Data")
    assert p.shape == (918, 65) and not p.duplicated(["StCode", "Assessment"]).any()
    assert reg["stcode"].is_unique and set(p["StCode"]) == set(reg["stcode"])
    assert (p["Consent"] == 1).all() and (reg["Consent"] == 1).all()
    fatigue = [c for c in p.columns
               if c.upper().startswith(("FATEXP", "FATIMP", "AN", "HI"))]
    assert set(FACIT_F + SF_7A) <= set(fatigue) and len(fatigue) == 40, fatigue
    cov = pd.DataFrame({
        "id": reg["stcode"].astype(int),
        "cov_gender": reg["Gender"].map({1: "male", 2: "female"}),
        "cov_age": reg["Age"].astype("Int64"),
        "cov_hispanic": reg["Ethncty"].map({2: 1, 1: 0}).astype("Int64"),
        "cov_cancer_type": reg["Cancer Type"].str.strip().str.lower(),
        "cov_disease_stage": reg["Disease Stage"].astype("Int64"),
        "cov_site": reg["Research Site"].str.upper(),
    })
    assert cov["cov_gender"].notna().all()
    tables = {}
    for name, items, construct in [
            ("promis_fatchg_fatigue", fatigue, "PROMIS Fatigue item bank v1.0"),
            ("promis_fatchg_sleep_8b", SLEEP_8B, "PROMIS Sleep Disturbance SF 8b")]:
        long = p.melt(id_vars=["StCode", "Assessment"], value_vars=items,
                      var_name="item", value_name="raw").dropna(subset=["raw"])
        skip = long["raw"].astype(str).str.upper() == "SKIP"
        print(f"{name}: {int(skip.sum())} SKIP rows dropped")
        long = long[~skip]
        long["resp"] = pd.to_numeric(long["raw"], errors="raise")
        assert (long["resp"] == long["resp"].round()).all()
        long["resp"] = long["resp"].astype(int)
        assert set(long["resp"]) <= set(CODES), (name, set(long["resp"]))
        long = long.rename(columns={"StCode": "id", "Assessment": "wave"})
        long["id"] = long["id"].astype(int)
        long["wave"] = long["wave"].astype(int)
        t = long.merge(cov, on="id", how="left", validate="many_to_one")
        t = t[["id", "item", "resp", "wave"] + [c for c in cov if c.startswith("cov_")]]
        pv = {i: CODES for i in items}
        cl = {i: construct for i in items}
        tables[name] = (t, pv, cl)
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
    # optional: <.xlsx export> already downloaded
    tables = build(*argv[:1])
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
