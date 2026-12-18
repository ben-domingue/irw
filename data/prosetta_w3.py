#!/usr/bin/env python3
# Source: Harvard Dataverse, PROsetta Stone Wave 3.
#   https://doi.org/10.7910/DVN/YF7SU1  (prosetta_wave3.sas7bdat -- the deposit
#   holds SAS, not a Dataverse-ingested .tab, which is why the API lists no
#   tab/sav/csv file; "PROsetta Stone Wave 3 Data Dictionary 11.15.2012.xlsx")
# Data DOI: 10.7910/DVN/YF7SU1
# License: CC0 1.0, no guestbook, no restricted files (Dataverse dataset API,
#   checked 2026-12-16). Approved for IRW by Ben, 2026-12-16.
# Study: PROsetta Stone wave 3, the pediatric wave: 507 U.S. children aged 8-17
#   (all status COMPLETED) answering PROMIS pediatric, Neuro-QOL pediatric and
#   FACIT pediatric items. The items are worded in the first person for the
#   child; the dictionary's demographic questions are addressed to a parent
#   ("What is your child's age?"). No protocol is deposited for this wave.
#   NB the Dataverse description of this deposit (linking AM-PAC and PROMIS
#   physical function) does not match the file: the data and dictionary are
#   the pediatric wave described here, and the tables are described from them.
#
# Instrument boundaries are the dictionary's own "Section" column, one table per
#   section that holds items (7 tables). "PROMIS Global Health" here is the
#   pediatric global health set (Global01-04 plus PedGlobal1-8). "Peds PCF"
#   (pediatric perceived cognitive function) mixes CaPS, Neuro-QOL and
#   NQCOGped item codes but is one section in the dictionary and ships as one
#   table. The data file prefixes the purely numeric PROMIS pediatric item codes
#   with "Q" (dictionary 5152R1 = data Q5152R1); the data names are used.
#
# Responses are RAW as collected; no reverse scoring (several sections run
#   5 = best and others 0 = never, as administered). Code 9 on six Peds PCF
#   items is "Not applicable (I have not been in school at all in the last 4
#   weeks)" per the dictionary: a non-response, so those 32 rows are dropped.
#   The dictionary lists CaPSPC10_2C's codes as 5,4,3,3,1 (a typo for
#   5,4,3,2,1, as its sibling items show); 1-5 is accepted for it. Every other
#   observed value is checked against the codes the dictionary lists.
#
# Covariates: child's age, gender (1 male / 2 female), hispanic (0/1). NOT
#   carried: country (with free-text other), race, school placement and grade,
#   mental-health services, medication, hospital days, the health-problem
#   checklists. IDNUM is the id.
#
# Item text: NOT extracted (PROMIS / Neuro-QOL wording is HealthMeasures',
#   ruling 2026-09-05; FACIT wording is FACIT.org's).

import io
import re
import sys
import tempfile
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
DATA_ID, DICT_ID = 13400083, 13400084

SECTIONS = {  # dictionary Section -> (table, expected item count)
    "PROMIS Global Health": ("prosetta_w3_peds_global", 10),
    "Peds PCF": ("prosetta_w3_peds_pcf", 30),
    "Neuro-QOL PedsAC-Cog-GC": ("prosetta_w3_neuroqol_ped_cog_gc", 14),
    "Peds PROMIS Peer Relationships": ("prosetta_w3_promis_ped_peer", 10),
    "Neuro-QOL Social Interaction with Peers": ("prosetta_w3_neuroqol_ped_peers", 16),
    "peds FACIT Fatigue": ("prosetta_w3_facit_ped_fatigue", 13),
    "peds PROMIS Fatigue": ("prosetta_w3_promis_ped_fatigue", 15),
}
SKIP_SECTIONS = {"Section", "IDNUM", "Sociodemographic"}
NOT_APPLICABLE = 9
CODE_FIX = {"CaPSPC10_2C": {1, 2, 3, 4, 5}}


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
    t = pd.read_excel(io.BytesIO(raw), header=None).iloc[1:]
    t[0] = t[0].ffill()
    t = t[t[2].notna()]
    out = {}
    for sec, g in t.groupby(0, sort=False):
        if sec in SKIP_SECTIONS:
            continue
        items = []
        for v, code in zip(g[2], g[4]):
            v = str(v).strip()
            v = "Q" + v if re.match(r"^\d", v) else v
            codes = {int(c) for c in re.findall(r"(\d+)\s*=", str(code))}
            if NOT_APPLICABLE in codes:
                assert "Not applicable" in str(code), (v, code)
            items.append((v, CODE_FIX.get(v, codes)))
        out[sec] = items
    assert set(out) == set(SECTIONS), set(out) ^ set(SECTIONS)
    return out


def build(data_path=None, dict_path=None):
    sections = read_dictionary(fetch(DICT_ID, dict_path))
    with tempfile.NamedTemporaryFile(suffix=".sas7bdat") as tmp:
        tmp.write(fetch(DATA_ID, data_path))
        tmp.flush()
        d = pd.read_sas(tmp.name, encoding="latin1")
    assert d.shape == (507, 157), d.shape
    assert d["IDNUM"].is_unique and (d["status"] == "COMPLETED").all()
    base = pd.DataFrame({
        "id": d["IDNUM"].astype(int),
        "cov_age": d["Age"].astype("Int64"),
        "cov_gender": d["Gender"].map({1: "male", 2: "female"}),
        "cov_hispanic": d["Hispanic_Latino"].astype("Int64"),
    })
    assert base["cov_gender"].notna().all()
    tables, dropped = {}, 0
    for sec, items in sections.items():
        name, n = SECTIONS[sec]
        assert len(items) == n, (sec, len(items))
        parts, pv, cl = [], {}, {}
        for col, allowed in items:
            x = base.copy()
            x["item"] = col
            x["resp"] = d[col]
            x = x.dropna(subset=["resp"])
            assert (x["resp"] == x["resp"].round()).all(), (sec, col)
            na = x["resp"] == NOT_APPLICABLE
            if na.any():
                assert NOT_APPLICABLE in allowed, (sec, col)
                dropped += int(na.sum())
                x = x[~na]
            allowed = allowed - {NOT_APPLICABLE}
            bad = set(x["resp"].astype(int)) - allowed
            assert not bad, (sec, col, bad, allowed)
            parts.append(x)
            pv[col], cl[col] = sorted(allowed), sec
        t = pd.concat(parts, ignore_index=True)
        t["resp"] = t["resp"].astype(int)
        tables[name] = (t[["id", "item", "resp", "cov_age", "cov_gender", "cov_hispanic"]], pv, cl)
    assert dropped == 32, dropped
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
    # optional: <data .sas7bdat> <dictionary .xlsx> already downloaded
    tables = build(*(argv[:2] if len(argv) >= 2 else []))
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
