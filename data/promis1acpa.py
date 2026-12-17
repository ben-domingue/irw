#!/usr/bin/env python3
# Source: Harvard Dataverse, "PROMIS 1 American Chronic Pain Association (ACPA)
#   Supplement".  https://doi.org/10.7910/DVN/5JAACI  (p1w1painsupplement.sas7bdat;
#   data dictionary "P1W1 Pain Supplement Data Dictionary.xlsx"; "Calibration
#   Analysis Summary for Pain Impact.doc")
# Data DOI: 10.7910/DVN/5JAACI
# License: CC0 1.0, no terms of use, no restricted files (Dataverse dataset API,
#   checked 2026-12-16). Downloads pass a guestbook that asks for contact
#   details only; Ben completed it and cleared the deposit for redistribution
#   on 2026-12-16. Because of the guestbook this script does not fetch: pass the
#   folder holding the unzipped deposit as the first argument.
# Study: PROMIS Wave 1 found too few people with high pain, so the pain
#   calibration was supplemented by an online survey posted on the ACPA website
#   (2007-2008) for adults (21+) with a chronic pain condition of 3+ months
#   (Amtmann et al., 2010, Pain). These are NOT the promis1wave1_* respondents:
#   checked 2026-12-16, no caseid overlap (ACPA caseids 6001-7017) and no ACPA
#   pain-interference response pattern matches any promis1wave1_pain person.
#   The same .sas7bdat (same md5) also sits in the PASTOR deposit
#   doi:10.7910/DVN/SIDGF2, which has no public version and is not in IRW.
#
# Item banks (the dictionary's variable prefixes; the deposit description
#   counts the same 47 / 42 / 41): one table each.
#   PAININ = Pain Interference (47 candidate items), PAINBE = Pain Behavior
#   (42), PAINQU = Pain Quality (41; a mixed set of quality, intensity and
#   frequency items, shipped as the one set the dictionary gives). Item names
#   are the deposit's variable names (same names as in promis1wave1_pain).
#   BPI14 (single 0-10 average-pain item) is not built.
#
# Responses are RAW codes as deposited, checked item by item against the codes
#   the dictionary lists. PAINBE code 1 = "Had no pain" is the bottom of the
#   scale (as in PROMIS scoring) and is kept. In the PAINQU items whose options
#   start "1 = Not sure if I had this type of pain, 2 = Did not have this type
#   of pain, 3 = Mild ... 6 = Very severe", code 1 is a non-response and those
#   rows are dropped; 2-6 are kept as coded. No reverse scoring.
#
# Covariates: age (years), gender (1 male / 2 female), hispanic (latino 0/1),
#   education (dictionary labels). NOT carried: caseid (re-numbered 1..n in
#   caseid order), the chronic-pain condition checklist, pain-duration
#   variables (IMMPACT1, Screen4, Socio20), race checkboxes, relationship
#   status, occupation checkboxes. One respondent has nochronicpain = 1; kept,
#   as deposited.
#
# Item text: NOT extracted (PROMIS wording is HealthMeasures', ruling
#   2026-09-05).

import re
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
DATA = "p1w1painsupplement.sas7bdat"
DICT = "P1W1 Pain Supplement Data Dictionary.xlsx"

BANKS = {
    "PAININ": ("promis1acpa_pain_interference", "PROMIS Pain Interference", 47),
    "PAINBE": ("promis1acpa_pain_behavior", "PROMIS Pain Behavior", 42),
    "PAINQU": ("promis1acpa_pain_quality", "PROMIS Pain Quality", 41),
}
EDUC = {4: "8th grade", 5: "some high school", 6: "high school grad/GED",
        7: "some college/technical degree/AA", 8: "college degree (BA/BS)",
        9: "advanced degree (MA, PhD, MD)"}


def codes(text) -> dict:
    """'1 = Never\\n2 = Rarely ...' -> {1: 'Never', 2: 'Rarely', ...}"""
    return {int(k): v.strip() for k, v in
            re.findall(r"(\d+)\s*=\s*([^\n]+)", str(text))}


def build(folder):
    folder = Path(folder)
    d = pd.read_sas(folder / DATA)
    dic = pd.read_excel(folder / DICT, sheet_name="PAIN")
    assert d.shape == (966, 163) and list(d.columns) == list(dic["NAME"])
    assert d["caseid"].is_unique and d["caseid"].notna().all()
    d = d.sort_values("caseid").reset_index(drop=True).copy()
    d["id"] = range(1, len(d) + 1)
    assert set(d["educ"].dropna()) <= set(EDUC)
    cov = pd.DataFrame({
        "id": d["id"],
        "cov_age": d["age"].astype("Int64"),
        "cov_gender": d["gender"].map({1: "male", 2: "female"}),
        "cov_hispanic": d["latino"].astype("Int64"),
        "cov_education": d["educ"].map(EDUC),
    })
    assert (d["age"].dropna() % 1 == 0).all()
    resp_codes = dict(zip(dic["NAME"], dic["RESPONSE"].map(codes)))
    tables = {}
    for prefix, (name, construct, n_items) in BANKS.items():
        items = [c for c in d.columns if c.startswith(prefix)]
        assert len(items) == n_items, (prefix, len(items))
        long = d.melt(id_vars=["id"], value_vars=items, var_name="item",
                      value_name="resp").dropna(subset=["resp"])
        assert (long["resp"] % 1 == 0).all()
        long["resp"] = long["resp"].astype(int)
        pv, dropped = {}, 0
        for it in items:
            cd = resp_codes[it]
            assert cd and set(long.loc[long["item"] == it, "resp"]) <= set(cd), it
            if cd[1].lower().startswith("not sure"):
                bad = (long["item"] == it) & (long["resp"] == 1)
                dropped += int(bad.sum())
                long = long[~bad]
                cd = {k: v for k, v in cd.items() if k != 1}
            pv[it] = sorted(cd)
        print(f"{name}: {dropped} 'not sure' rows dropped")
        t = long.merge(cov, on="id", how="left", validate="many_to_one")
        t = t[["id", "item", "resp"] + [c for c in cov if c.startswith("cov_")]]
        cl = {i: construct for i in items}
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
    if len(argv) != 1:
        sys.exit("usage: promis1acpa.py <folder with the unzipped 5JAACI deposit>")
    tables = build(argv[0])
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
