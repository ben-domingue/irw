#!/usr/bin/env python3
# Source: Harvard Dataverse, "NeuroQOL Clinical Validation Study (aka Wave II)".
#   https://doi.org/10.7910/DVN/WLFEUV  ("NQ W2 Clinical Validation di", fetched
#   as the original SPSS .sav; "NQ W2 data dictionary.xlsx";
#   "NeuroQOL-Final_report-2013.pdf")
# Data DOI: 10.7910/DVN/WLFEUV
# License: CC0 1.0, no guestbook, no restricted files (Dataverse dataset API,
#   checked 2026-12-16). Approved for IRW by Ben, 2026-12-16.
# Study (final report, section 4.7): the Neuro-QOL clinical validation of the
#   short forms, January 2009 - June 2010, at ten U.S. clinical sites. 581
#   adults (ALS, adult epilepsy, MS, Parkinson's disease, stroke) and 112
#   children/young people (pediatric epilepsy aged 10-18, muscular dystrophy
#   aged 10-21), plus proxies for the stroke patients and for every child.
#   Assessed at baseline, a 7-day retest and a 180-day follow-up (assmnt 1/2/3
#   -> wave). Neuro-QOL forms by computer-assisted self-interview; legacy
#   measures (Barthel, IADL) by interviewer. NOT the Neuro-QOL wave 1b
#   calibration already in IRW as neuroqol1b_* (DVN/TLCDRX): different study,
#   different people.
#
# One table per instrument per respondent group. Groups (Peds, Proxy):
#   adults (0,0) -> neuroqolw2_<x>; children (1,0) -> neuroqolw2_ped_<x>;
#   parent proxies of the children (1,1) -> neuroqolw2_ped_<x>_proxy. The stroke
#   proxies (0,1) are 86 people, under the 100-id floor, so no proxy-adult
#   table is written; neither is any group under 100 for a given instrument
#   (e.g. pediatric wheelchair and walking-aid blocks, 46-49 and 13-15).
#   Neuro-QOL instrument = the deposit's item-code prefix (NQANX anxiety, NQDEP
#   depression, NQFTG fatigue, NQCOG cognition, NQPER emotional and behavioral
#   dyscontrol, NQPPF positive affect and well-being, NQPRF ability to
#   participate in social roles, NQSAT satisfaction with social roles, NQSLP
#   sleep disturbance, NQSTG stigma, NQUEX upper extremity, NQMOB lower
#   extremity, NQASD the assistive-device mobility block; pediatric NQCOGped,
#   NQFTGped, NQMOBped, NQUEXped, NQPAIped, NQSCLped, NQSTGped). Each prefix is
#   one scored domain in the deposit's score variables. NQCOG holds the
#   executive-function (01-40) and general-concerns (46-86) items, which the
#   deposit scores both separately (archived ACEF/ACGC) and together as the
#   current "Cognition" T-score; it ships as one table, the current bank, as
#   neuroqol1b_cognition_* does. Short-form and extended-form items of one
#   domain are one table.
#   Legacy instruments with >= 100 people in a group: PROMIS Global Health
#   (global01-10; the *scr rescored copies are not used), EQ-5D (five
#   descriptive items; the 0-100 visual analogue scale NQEQ5D06 is not built),
#   Barthel Index (interviewer; codes are the Barthel's own 0/5/10/15 weights),
#   Lawton IADL (interviewer; the deposit stores each item already dichotomised
#   0/1, several options sharing 1), PHQ-9 (PD arm; includes the tenth,
#   difficulty, question), PDQ-39 (PD), FAMS (MS; all 57 deposited items),
#   QOLIE-31 (adult epilepsy; NQQOLIE02-32) and the Liverpool Adverse Events
#   Profile (adult epilepsy; the deposit spells item 3 "nqlaep03", shipped as
#   NQLAEP03).
#
# HELD, not built:
#   * NQEMNped (pediatric emotional, 16 items): the deposit scores pediatric
#     anxiety and depression short forms separately (pANX, pDEP) but does not
#     say which NQEMNped items belong to which; splitting by reading the item
#     wording would be a guess.
#   * PedsQL items (PedsQL02-43): the report gives "PedsQL + MFS" (generic core
#     and Multidimensional Fatigue Scale) under one prefix, and the item-to-
#     instrument split is not in the deposit.
#   * Instruments under 100 people in every group: SSQOL (99 stroke patients,
#     86 proxies), ALSAQ-40 (74), ALSFRS-R (78), AHA stroke classification.
#   * Scored or performance measures, not item responses: MoCA section scores,
#     UPDRS part scores, EDSS functional systems, MSFC timed tests, all T-scores,
#     raw scores and *scr rescored items. Single questions (global rating of
#     change, Karnofsky, NQQOL01, pain question) and the LSSS (routed severity
#     questions with an unlabelled screener) are not built.
#
# Responses are RAW as collected. Every observed value is checked against the
#   codes the dictionary lists for the item. No reverse scoring (Neuro-QOL
#   items run 5 = no difficulty for function items and 1 = never for symptom
#   items, as administered). rt: the deposit's "<item>_time" ("time elapsed
#   responding to item", whole seconds, median 7) where the item has one; the
#   legacy instruments have none.
#
# Covariates (baseline record): study arm (the dictionary's seven labels), age
#   (adults; children's ages over 21, outside the eligibility range, are set
#   missing -- one value of 90), gender, hispanic, education (adults, the
#   dictionary's nine levels). Proxy tables carry the arm and cov_child_id, the
#   pin of the child the proxy reported on (via the deposit's pairmatch).
#   NOT carried: date of birth (children) and the _ds date offsets, race and
#   occupation, height/weight, household income, clinical forms. pin (the
#   study's participant PIN) is the id.
#
# Item text: NOT extracted (Neuro-QOL / PROMIS wording is HealthMeasures',
#   ruling 2026-09-05; the legacy instruments are copyrighted).

import io
import re
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
import pyreadstat
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://dataverse.harvard.edu/api/access/datafile/{}?format=original"
DATA_ID, DICT_ID = 2863424, 2863423

# (stem, item regex, construct label, expected items)
INSTRUMENTS = [
    ("anxiety", r"NQANX\d+", "Neuro-QOL Anxiety", 8),
    ("depression", r"NQDEP\d+", "Neuro-QOL Depression", 8),
    ("fatigue", r"NQFTG\d+", "Neuro-QOL Fatigue", 19),
    ("cognition", r"NQCOG\d+", "Neuro-QOL Cognitive Function", 40),
    ("dyscontrol", r"NQPER\d+", "Neuro-QOL Emotional and Behavioral Dyscontrol", 18),
    ("positive_affect", r"NQPPF\d+", "Neuro-QOL Positive Affect and Well-Being", 9),
    ("social_roles", r"NQPRF\d+", "Neuro-QOL Ability to Participate in Social Roles", 8),
    ("social_satisfaction", r"NQSAT\d+", "Neuro-QOL Satisfaction with Social Roles", 8),
    ("sleep", r"NQSLP\d+", "Neuro-QOL Sleep Disturbance", 20),
    ("stigma", r"NQSTG\d+", "Neuro-QOL Stigma", 8),
    ("upper_extremity", r"NQUEX\d+", "Neuro-QOL Upper Extremity Function", 20),
    ("lower_extremity", r"NQMOB\d+", "Neuro-QOL Lower Extremity Function (Mobility)", 19),
    ("assistive_devices", r"NQASD\d+", "Neuro-QOL mobility with assistive devices", 13),
    ("cognition", r"NQCOGped\d+", "Neuro-QOL pediatric Cognitive Function", 19),
    ("fatigue", r"NQFTGped\d+", "Neuro-QOL pediatric Fatigue", 13),
    ("lower_extremity", r"NQMOBped\d+", "Neuro-QOL pediatric Lower Extremity Function", 20),
    ("upper_extremity", r"NQUEXped\d+", "Neuro-QOL pediatric Upper Extremity Function", 20),
    ("pain", r"NQPAIped\d+", "Neuro-QOL pediatric Pain", 10),
    ("social", r"NQSCLped\d+", "Neuro-QOL pediatric Social Relations", 8),
    ("stigma", r"NQSTGped\d+", "Neuro-QOL pediatric Stigma", 18),
    ("wheelchair", r"NQWCHped\d+", "Neuro-QOL pediatric wheelchair items", 21),
    ("walking_aid", r"NQWLKped\d+", "Neuro-QOL pediatric walking-aid items", 11),
    ("promis_global", r"global\d+", "PROMIS Global Health", 10),
    ("eq5d", r"NQEQ5D0[1-5]", "EQ-5D", 5),
    ("barthel", r"NQBRTH\d+", "Barthel Index", 10),
    ("iadl", r"IADL\d+", "Lawton Instrumental Activities of Daily Living", 8),
    ("phq9", r"NQPHQ9\d\d", "PHQ-9", 10),
    ("pdq39", r"NQPDQ39\d\d", "PDQ-39", 39),
    ("fams", r"NQFAMS\d+", "Functional Assessment of Multiple Sclerosis", 57),
    ("qolie31", r"NQQOLIE\d+", "QOLIE-31", 31),
    ("laep", r"(?i)NQLAEP\d+", "Liverpool Adverse Events Profile", 19),
]
GROUPS = {(0, 0): "", (1, 0): "ped_", (1, 1): "ped_"}
ARM = {1: "ALS", 2: "adult epilepsy", 3: "multiple sclerosis", 4: "Parkinson's disease",
       5: "stroke", 6: "muscular dystrophy", 7: "pediatric epilepsy"}


def fetch(fid: int, local: str | None = None) -> bytes:
    if local:
        return Path(local).read_bytes()
    for attempt in range(5):
        r = requests.get(API.format(fid), headers=UA, timeout=300)
        if r.status_code == 200 and len(r.content) > 1000:
            return r.content
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"file {fid} failed after 5 attempts")


def read_codes(raw: bytes):
    t = pd.read_excel(io.BytesIO(raw), header=0)
    t.columns = ["name", "type", "label", "resp", "alt"]
    return {str(n).strip(): {int(c) for c in re.findall(r"(?m)^\s*(-?\d+)\s*=", str(r))}
            for n, r in zip(t["name"], t["resp"])}


def table_name(stem, peds, proxy):
    name = "neuroqolw2_" + GROUPS[(peds, proxy)] + stem
    return name + ("_proxy" if proxy else "")


def person_covariates(d, edu_labels):
    base = d[d["assmnt"] == 1].set_index("pin")
    cov = {}
    for (peds, proxy), g in base.groupby(["Peds", "Proxy"]):
        c = pd.DataFrame(index=g.index)
        c["cov_arm"] = g["Arm"].map(ARM)
        if not proxy:
            sd = "NQPEDSSD" if peds else "NQADULTSD"
            age = g["Age"]
            c["cov_age"] = (age.where(age <= 21) if peds else age).astype("Int64")
            c["cov_gender"] = g[f"{sd}02"].map({1: "male", 2: "female"})
            c["cov_hispanic"] = g[f"{sd}03"].astype("Int64")
            if not peds:
                c["cov_education"] = g["NQADULTSD06"].map(edu_labels)
        elif peds:
            kids = base[(base["Peds"] == 1) & (base["Proxy"] == 0)]
            kid_of = dict(zip(kids["pairmatch"], kids.index))
            assert kids["pairmatch"].is_unique and g["pairmatch"].is_unique
            c["cov_child_id"] = g["pairmatch"].map(kid_of)
            assert c["cov_child_id"].notna().all()
        assert c["cov_arm"].notna().all()
        cov[(int(peds), int(proxy))] = c
    return cov


def build(data_path=None, dict_path=None):
    codes = read_codes(fetch(DICT_ID, dict_path))
    with tempfile.NamedTemporaryFile(suffix=".sav") as tmp:
        tmp.write(fetch(DATA_ID, data_path))
        tmp.flush()
        d, meta = pyreadstat.read_sav(tmp.name)
    assert d.shape == (2498, 1672), d.shape
    assert not d.duplicated(["pin", "assmnt"]).any()
    assert d.groupby("pin")[["Peds", "Proxy", "Arm"]].nunique().max().max() == 1
    cov = person_covariates(d, meta.variable_value_labels["NQADULTSD06"])
    tables = {}
    for stem, pattern, construct, n in INSTRUMENTS:
        items = [c for c in d.columns if re.fullmatch(pattern, c)]
        assert len(items) == n, (stem, pattern, len(items))
        timed = [c for c in items if f"{c}_time" in d.columns]
        for (peds, proxy), sub in d.groupby(["Peds", "Proxy"]):
            peds, proxy = int(peds), int(proxy)
            if (peds, proxy) not in GROUPS:
                continue  # stroke proxies: 86 people
            parts, pv, cl = [], {}, {}
            for col in items:
                x = pd.DataFrame({"id": sub["pin"], "wave": sub["assmnt"].astype(int),
                                  "resp": sub[col]})
                if timed:
                    x["rt"] = sub[f"{col}_time"] if col in timed else float("nan")
                x = x.dropna(subset=["resp"])
                if x.empty:
                    continue
                item = col.upper() if col.lower().startswith("nqlaep") else col
                allowed = codes.get(col) or codes.get(item)
                assert allowed, (stem, col)
                assert (x["resp"] == x["resp"].round()).all(), (stem, col)
                bad = set(x["resp"].astype(int)) - allowed
                assert not bad, (stem, col, bad, allowed)
                x["item"] = item
                parts.append(x)
                pv[item], cl[item] = sorted(allowed), construct
            if not parts:
                continue
            t = pd.concat(parts, ignore_index=True)
            t["resp"] = t["resp"].astype(int)
            t = t.merge(cov[(peds, proxy)], left_on="id", right_index=True,
                        how="left", validate="many_to_one")
            cols = ["id", "item", "resp", "wave"] + (["rt"] if timed else [])
            t = t[cols + [c for c in t.columns if c.startswith("cov_")]]
            tables[table_name(stem, peds, proxy)] = (t, pv, cl)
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
    # optional: <data .sav> <dictionary .xlsx> already downloaded
    tables = build(*(argv[:2] if len(argv) >= 2 else []))
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
