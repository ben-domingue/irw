#!/usr/bin/env python3
# Source: Harvard Dataverse, PROsetta Stone Wave 1.
#   https://doi.org/10.7910/DVN/FJCABY  (PROsettaStoneWave1All.tab, fetched in
#   its original tab-delimited form; data dictionary "PROsetta Stone Data
#   Dictionary 1.20.12.xlsx"; testing protocol .docx)
# Data DOI: 10.7910/DVN/FJCABY
# License: CC0 1.0, no guestbook, no restricted files (Dataverse dataset API,
#   checked 2026-12-16). Approved for IRW by Ben, 2026-12-16.
# Study: PROsetta Stone (Cella, Choi, Schalet et al.) linked PROMIS item banks to
#   legacy instruments. Wave 1 was a U.S. general-population internet panel
#   (late 2011) answering PROMIS short forms alongside legacy measures (BDI-II,
#   HADS, PANAS, SF-36 vitality, Neuro-QOL fatigue). The deposit names no
#   publication; it is cited as the data set.
#
# Instrument boundaries are the dictionary's own: its "Read Me" sheet assigns
#   every variable to one domain, and each domain has its own sheet. One table
#   per domain (15 tables); item names are the deposit's variable names.
#
# Sample: 3,242 rows, of which 2,122 have origin == "overquot" (screened out
#   over quota) and carry no item responses at all; the 1,120 "complete" rows
#   are the sample. ResponseID (the survey system's response key) is the id.
#
# Responses are RAW as collected. No reverse scoring: the dictionary shows the
#   reversed items (e.g. HADS02, HADS04, Global10) are coded as administered,
#   and they ship that way. BDI-II items 16 (sleep) and 18 (appetite) carry the
#   instrument's own 0/1a/1b/2a/2b/3a/3b options; resp is the BDI-II score
#   (the digit) and resp_raw keeps the letter code. Every observed value is
#   checked against the codes the dictionary lists for that item.
#
# Covariates: age (one impossible value, 333, set missing), gender (1 male / 2 female), hispanic (0/1), education
#   (dictionary's four levels), and the deposit's own "Speeders" flag. NOT
#   carried: start/end timestamps, country of birth (free text), race
#   checkboxes, the health-condition checklists, medication and hospital use.
#   The dictionary lists an IP-address field; it is not in the deposited file.
#
# Item text: NOT extracted. PROMIS / Neuro-QOL wording is HealthMeasures'
#   (ruling 2026-09-05) and the legacy instruments are copyrighted.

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
DATA_ID, DICT_ID = 13399916, 13399915

# dictionary domain (Read Me sheet) -> table name
DOMAINS = {
    "PROMIS Global Health": "prosetta_w1_promis_global",
    "PROMIS Depression": "prosetta_w1_promis_depression",
    "BDI-II": "prosetta_w1_bdi2",
    "PROMIS Anxiety": "prosetta_w1_promis_anxiety",
    "PANAS": "prosetta_w1_panas_na",
    "HADS": "prosetta_w1_hads",
    "PROMIS FATIGUE": "prosetta_w1_promis_fatigue",
    "NeuroQOL Fatigue": "prosetta_w1_neuroqol_fatigue",
    "Vitality Short Form": "prosetta_w1_sf36_vitality",
    "Physical Function SF4": "prosetta_w1_promis_pf_sf4",
    "PROMIS Pain Interference SF4": "prosetta_w1_promis_painint_sf4",
    "PROMIS Sleep Disturbance SF4": "prosetta_w1_promis_sleep_sf4",
    "PROMIS Satisfaction with Social Role": "prosetta_w1_promis_satsr_sf4",
    "PROMIS Ability to Participate": "prosetta_w1_promis_abilsr_sf4",
    "PROMIS Satisfaction with Social Role v2": "prosetta_w1_promis_satsr2_sf4",
}
N_ITEMS = {"prosetta_w1_promis_global": 10, "prosetta_w1_promis_depression": 15,
           "prosetta_w1_bdi2": 21, "prosetta_w1_promis_anxiety": 15,
           "prosetta_w1_panas_na": 10, "prosetta_w1_hads": 14,
           "prosetta_w1_promis_fatigue": 16, "prosetta_w1_neuroqol_fatigue": 19,
           "prosetta_w1_sf36_vitality": 4}
EDUC = {1: "less than high school", 2: "high school or GED",
        3: "some college, technical or associate degree", 4: "college graduate"}
LETTER_ITEMS = {"BDI16", "BDI18"}


def fetch(fid: int, local: str | None = None) -> bytes:
    if local:
        return Path(local).read_bytes()
    for attempt in range(5):
        r = requests.get(API.format(fid), headers=UA, timeout=180)
        if r.status_code == 200 and len(r.content) > 1000:
            return r.content
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"file {fid} failed after 5 attempts")


def read_dictionary(raw: bytes):
    """{domain: [variables]} from the Read Me sheet, and {variable: codes}."""
    sheets = pd.read_excel(io.BytesIO(raw), sheet_name=None, header=None)
    toc = sheets["Read Me"].iloc[6:, [0, 2]].dropna(how="all")
    toc.columns = ["domain", "var"]
    toc["domain"] = toc["domain"].ffill()
    domains = {k: g["var"].astype(str).tolist() for k, g in toc.groupby("domain", sort=False)}
    # response codes from the "All Variables" sheet (the per-domain BDI-II
    # sheet omits BDI19; All Variables has every item)
    codes = {}
    for _, r in sheets["All Variables"].iloc[1:].iterrows():
        if pd.notna(r[1]) and pd.notna(r[3]):
            found = re.findall(r"(?m)^\s*(\d+[ab]?)\s*=", str(r[3]))
            codes[str(r[1]).strip()] = set(found)
    return domains, codes


def build(data_path=None, dict_path=None):
    domains, codes = read_dictionary(fetch(DICT_ID, dict_path))
    d = pd.read_csv(io.BytesIO(fetch(DATA_ID, data_path)), sep="\t",
                    dtype=str, keep_default_na=False)
    assert d.shape == (3242, 226), d.shape
    d = d[d["origin"] == "complete"].reset_index(drop=True)
    assert len(d) == 1120 and d["ResponseID"].is_unique
    base = pd.DataFrame({
        "id": d["ResponseID"],
        # one respondent's age is 333 (dictionary range 18-88): set missing
        "cov_age": pd.to_numeric(d["age"]).where(lambda a: a <= 88).astype("Int64"),
        "cov_gender": d["gender"].map({"1": "male", "2": "female"}),
        "cov_hispanic": pd.to_numeric(d["hispanic"]).astype("Int64"),
        "cov_education": pd.to_numeric(d["educ"]).map(EDUC),
        "cov_speeder": (d["Speeders"].str.strip() == "Yes").astype(int),
    })
    assert base["cov_gender"].notna().all() and base["cov_education"].notna().all()
    tables = {}
    for domain, name in DOMAINS.items():
        items = domains[domain]
        assert len(items) == N_ITEMS.get(name, 4), (name, len(items))
        parts, pv, cl = [], {}, {}
        for item in items:
            raw = d[item].str.strip()
            x = base.copy()
            x["item"] = item
            x["resp_raw"] = raw
            x = x[raw != ""]
            allowed = codes[item]
            bad = set(x["resp_raw"]) - allowed
            assert not bad, (name, item, bad, allowed)
            x["resp"] = x["resp_raw"].str.extract(r"^(\d+)")[0].astype(int)
            parts.append(x)
            pv[item] = sorted({int(re.match(r"\d+", c).group()) for c in allowed})
            cl[item] = domain
        t = pd.concat(parts, ignore_index=True)
        cols = ["id", "item", "resp"]
        if set(items) & LETTER_ITEMS:
            cols.append("resp_raw")
        cols += [c for c in base.columns if c.startswith("cov_")]
        tables[name] = (t[cols], pv, cl)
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
