#!/usr/bin/env python3
# Source: Harvard Dataverse, PROsetta Stone Wave 2.
#   https://doi.org/10.7910/DVN/WVHAGN  (PROsettaStoneWave2.tab, fetched in its
#   original tab-delimited form; "PROsetta Stone Data Dictionary w2
#   7.18.2012.xlsx"; testing protocol .docx)
# Data DOI: 10.7910/DVN/WVHAGN
# License: CC0 1.0, no guestbook, no restricted files (Dataverse dataset API,
#   checked 2026-12-16). Approved for IRW by Ben, 2026-12-16.
# Study: PROsetta Stone wave 2 linked PROMIS social, sleep, cognition and
#   well-being measures to NIH Toolbox, Neuro-QOL, FACT and VR-12 instruments
#   (protocol). 3,035 U.S. adults from the Op4G internet panel (2012); everyone
#   answered the PROMIS Global Health items, then ONE of three forms, assigned
#   at random: Form 1 sleep, psychological well-being and VR-12; Form 2 social
#   health; Form 3 applied cognition and VR-12. Each table therefore holds the
#   ~1,000 respondents of its form (Global Health: all 3,035).
#
# Instrument boundaries are the dictionary's own "Section" column: one table per
#   section that holds items (23 tables). The VR-12 appears twice in the
#   dictionary (Form 1 and Form 3, suffixes F1/F3) but once in the data file
#   (VR12Q1 ... VR12Q9, answered by Forms 1 and 3), so it is one table.
#   Item names are the data file's variable names. The dictionary spells the
#   CaPS cognition items "PC-CaPS1"; the data file has "PC_CaPS1".
#
# Responses are RAW as collected: no reverse scoring (many items are coded in
#   the reverse direction as administered, e.g. 5 = Never; the _R Toolbox items
#   arrive already reversed and ship that way). Every observed value is checked
#   against the codes the dictionary lists for its item. RID (survey record id)
#   is the id.
#
# Covariates: the data file renames the dictionary's sociodemographic block to
#   SD1-SD9, in the order age, gender, hispanic, country, race, education,
#   medication, hospital stays, poor-health days (identified by values: SD3 is
#   0/1, SD4 is the 1-5 country list). Carried: age (SD1; the dictionary says
#   ages over 89 were recoded to 99 in the public file, so 99 = 90+), gender
#   (SD2, 1 male / 2 female), hispanic (SD3), education (SD6, four levels) and
#   the form the respondent was assigned. NOT carried: timestamps, survey
#   duration, country (with free-text other), race checkboxes, comorbidity
#   checklists, medication and hospital use.
#
# Item text: NOT extracted (PROMIS / Neuro-QOL wording is HealthMeasures',
#   ruling 2026-09-05; NIH Toolbox, FACT and VR-12 wording is not ours to ship).

import io
import re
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
DATA_ID, DICT_ID = 13399919, 13399921

SECTIONS = {  # dictionary Section -> (table, expected item count)
    "PROMIS Global Health": ("prosetta_w2_promis_global", 10),
    "PROMIS Sleep Disturbance": ("prosetta_w2_promis_sleep_dist", 27),
    "NeuroQOL Sleep Disturbance": ("prosetta_w2_neuroqol_sleep", 8),
    "PROMIS Sleep-related Impairment": ("prosetta_w2_promis_sleep_imp", 16),
    "NeuroQOL Positive Affect": ("prosetta_w2_neuroqol_posaffect", 23),
    "Toolbox - Positive Well Being: Positive Affect": ("prosetta_w2_nihtb_posaffect", 20),
    "Toolbox - Positive Well Being: Meaning": ("prosetta_w2_nihtb_meaning", 18),
    "Toolbox - Positive Well Being: Life Satisfaction": ("prosetta_w2_nihtb_lifesat", 10),
    "VR-12 (Form 1)": ("prosetta_w2_vr12", 14),
    "PROMIS Ability to Participate in Social Roles and Activities (v2.0)":
        ("prosetta_w2_promis_abilsr", 35),
    "Neuro-QOL Ability to Participate in Social Roles and Activities":
        ("prosetta_w2_neuroqol_abilsr", 21),
    "PROMIS Satisfaction with Participation in Discretionary Social Activities (v1.0)":
        ("prosetta_w2_promis_satdsa", 12),
    "PROMIS Satisfaction with Participation in Social Roles (v1.0)":
        ("prosetta_w2_promis_satsr_v1", 14),
    "PROMIS Satisfaction with Social Roles and Activities  (v2.0)":
        ("prosetta_w2_promis_satsra_v2", 44),
    "Neuro-QOL  Satisfaction with Social Roles and Activities":
        ("prosetta_w2_neuroqol_satsr", 10),
    "FACT - Social Well-Being subscale": ("prosetta_w2_fact_swb", 7),
    "PROMIS Applied Cognition-Abilities": ("prosetta_w2_promis_cog_abil", 27),
    "Neuro-QOL - Applied Cognition-Executive Function": ("prosetta_w2_neuroqol_cog_ef", 13),
    "PROMIS Applied Cognition-General Concerns": ("prosetta_w2_promis_cog_gc", 27),
    "Neuro-QOL - Applied Cognition-General Concerns": ("prosetta_w2_neuroqol_cog_gc", 18),
    "Peds PCF short form": ("prosetta_w2_peds_pcf_sf", 7),
    "FACT-Cog Perceived Cognitive Abilities": ("prosetta_w2_factcog_pca", 9),
    "FACT-Cog Perceived Cognitive Impairments": ("prosetta_w2_factcog_pci", 20),
}
SKIP_SECTIONS = {"Section", "IDNUM", "Sociodemographic",
                 "VR-12 (Form 3)"}  # same data columns as VR-12 (Form 1)
EDUC = {1: "less than high school", 2: "high school or GED",
        3: "some college, technical or associate degree",
        4: "college or advanced degree"}


def fetch(fid: int, local: str | None = None) -> bytes:
    if local:
        return Path(local).read_bytes()
    for attempt in range(5):
        r = requests.get(API.format(fid), headers=UA, timeout=180)
        if r.status_code == 200 and len(r.content) > 1000:
            return r.content
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"file {fid} failed after 5 attempts")


def data_name(var: str) -> str:
    var = var.replace("PC-CaPS", "PC_CaPS")
    return re.sub(r"^(VR12Q\w+?)F[13]$", r"\1", var)


def read_dictionary(raw: bytes):
    t = pd.read_excel(io.BytesIO(raw), header=None).iloc[1:]
    t[0] = t[0].ffill()
    t = t[t[2].notna()]
    out = {}
    for sec, g in t.groupby(0, sort=False):
        if sec in SKIP_SECTIONS:
            continue
        out[sec] = [(data_name(str(v).strip()),
                     {int(c) for c in re.findall(r"(-?\d+)\s*=", str(code))})
                    for v, code in zip(g[2], g[4])]
    assert set(out) == set(SECTIONS), set(out) ^ set(SECTIONS)
    return out


def build(data_path=None, dict_path=None):
    sections = read_dictionary(fetch(DICT_ID, dict_path))
    d = pd.read_csv(io.BytesIO(fetch(DATA_ID, data_path)), sep="\t", low_memory=False)
    assert d.shape == (3035, 474), d.shape
    assert d["RID"].is_unique and (d["Agree"] == 1).all()
    assert set(d["SD3"]) <= {0, 1} and set(d["SD4"].dropna()) <= {1, 2, 3, 4, 5}
    base = pd.DataFrame({
        "id": d["RID"].astype(int),
        "cov_age": d["SD1"].astype("Int64"),
        "cov_gender": d["SD2"].map({1: "male", 2: "female"}),
        "cov_hispanic": d["SD3"].astype("Int64"),
        "cov_education": d["SD6"].map(EDUC),
        "cov_form": d["Form"].astype(int),
    })
    assert base[["cov_gender", "cov_education"]].notna().all().all()
    tables = {}
    for sec, items in sections.items():
        name, n = SECTIONS[sec]
        assert len(items) == n, (sec, len(items))
        parts, pv, cl = [], {}, {}
        for col, allowed in items:
            x = base.copy()
            x["item"] = col
            x["resp"] = pd.to_numeric(d[col], errors="raise")
            x = x.dropna(subset=["resp"])
            assert (x["resp"] == x["resp"].round()).all(), (sec, col)
            bad = set(x["resp"].astype(int)) - allowed
            assert not bad, (sec, col, bad, allowed)
            parts.append(x)
            pv[col], cl[col] = sorted(allowed), sec
        t = pd.concat(parts, ignore_index=True)
        t["resp"] = t["resp"].astype(int)
        tables[name] = (t[["id", "item", "resp"] + [c for c in base if c.startswith("cov_")]], pv, cl)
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
    # optional: <data .tab> <dictionary .xlsx> already downloaded
    tables = build(*(argv[:2] if len(argv) >= 2 else []))
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
