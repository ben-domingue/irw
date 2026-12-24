#!/usr/bin/env python3
# Source: Harvard Dataverse, "PROMIS 1 Social Supplement" (DeVellis, R., 2016).
#   https://doi.org/10.7910/DVN/RKNXL9  ("PROMIS Social Supplement di", the
#   original SPSS .sav; "PROMIS Social Supplement Data Dictionary.xlsx"; "PROMIS
#   Social Supplement data set documentation.docx"; "PROMIS Social Health
#   Supplement Summary Report May 2010.doc"; "PROMIS Protocol UNC v3.doc")
# Data DOI: 10.7910/DVN/RKNXL9
# License: CC0 1.0, no terms of use (Dataverse dataset API, checked
#   2026-12-16). Download is behind a Dataverse guestbook that asks contact
#   details only; Ben completed it and cleared the deposit for redistribution
#   (CC0; consistent with Harvard Dataverse terms and Community Norms),
#   2026-12-16. Because of the guestbook the script does NOT fetch: pass the
#   folder holding the downloaded files.
#     python data/promis1_social_supp.py <folder with "PROMIS Social Supplement di.sav">
#
# Study (summary report; documentation): PROMIS supplement to revise and test
#   the Social Health item pools (PI DeWalt, co-PI DeVellis), July 2009 - May
#   2010. 2,208 adults from four sources: Duke (cardiac cohort, MOSS study),
#   Stanford (arthritis cohort, mostly paper and pencil), UNC (Johnston County
#   arthritis cohort) and a Polimetrix general-population internet panel.
#   Respondents were randomised to one of three forms. Forms 1 and 2 carry the
#   full Ability to Participate and Satisfaction with Participation pools and
#   two different sets of social support items, with the context "lately";
#   form 3 carries short forms of the participation pools, every social support
#   item, the social isolation pool and PROMIS Global Health, with the context
#   "in the past 7 days". All forms carry the 15 legacy items. cov_form is
#   shipped (missing for the 51 people whose form the data managers could not
#   infer from their answers).
#
# Tables (one per item pool):
#   * Ability to Participate in Social Roles and Activities: SRPPER* + RP1, RP6
#     (35 items; the same 35 as the PROMIS v2.0 bank, cf. prosetta_w2_promis_abilsr).
#   * Satisfaction with (participation in) Social Roles and Activities: SRPSAT*
#     + RP7_CaPS, RP14_CaPS (44 items; the same 44 as the v2.0 bank, cf.
#     prosetta_w2_promis_satsra_v2).
#   * The four Quality of Social Support pools and Social Isolation. The
#     deposit does not label items by pool; the summary report gives the pool
#     sizes and forms (companionship 12 items, question form; emotional 18,
#     statements; informational 10, statements; instrumental 14, question
#     form; isolation 15, one of them a stand-alone item). Assigning items by
#     their content and form reproduces those counts exactly for
#     companionship (12), instrumental (14) and isolation (15). The 19
#     remaining support statements split 18 / 10 only if one of SSQ5x ("talk
#     with about money matters") or SSE_CaPS7 ("talk to about my health") is
#     informational. The deposit does not say which, so the two were first
#     held; they are now assigned by how they behave in the data (#4084,
#     2026-12-23). Regressing each on the mean of the 17 settled emotional
#     items and the mean of the 9 settled informational items (standardised):
#       SSQ5x      emotional 0.18, informational 0.56  (n = 1,447)
#       SSE_CaPS7  emotional 0.71, informational 0.10  (n = 1,426)
#     So SSQ5x is informational and SSE_CaPS7 emotional, which is also the
#     only split that gives the report's 18 / 10.
#   * PROMIS Global Health (Global01-10, form 3 only; Global07 is 0-10).
#   * Legacy: FACT-G functional well-being (GF1-3, GF5-7; 0-4), SF-36 v2 role
#     physical (RP01-04) and role emotional (RE01-03), 1-week recall, 1-5.
#
# HELD, not built:
#   * Iso_CaPS6 "I like being alone": the summary report's stand-alone
#     isolation item, not part of the pool.
#   * SF-36 social functioning (legacy_SF01-02): two items, under the 3-item floor.
#   * Scores and bookkeeping (nvars, completion_r, flag), and Socio22 / limit_*
#     (health conditions), Socio08 / occ_* (occupation), Socio05 / race_*,
#     Socio21 (income adequacy): not carried.
#
# Data notes:
#   * The dictionary repeats wording for SSQ3x2 / SSQ4x2 and for SSC_CaPS3 /
#     SSC_CaPS5, but each pair was given side by side on form 3 and the
#     responses differ (SSC_CaPS3 vs 5 agree 51%), so at least one label in
#     each pair is wrong; the items ship under their own codes.
#   * PIN111114 is flagged by the documentation: its FACT-G GF items look
#     entered on 1-5 rather than 0-4 (the only 5s). Its GF responses are dropped.
#   * Age 16111 is set missing; one age of 63.5 is truncated to 63.
#   * Responses are RAW as collected: positively and negatively worded items
#     keep their own coding (e.g. Iso and UCLA items: 5 = always isolated;
#     legacy RP/RE: 1 = all of the time) and are not recoded.
#   * Coded covariates ship as the source's value labels (education, marital
#     status, form "Form 1".."Form 3", hispanic no/yes), so no covariate-label
#     harvest is needed (this script takes a local folder and cannot be
#     re-run by harvest.py).
#   * The deposit's pin is not shipped; ids are renumbered 1..N in pin order.
#
# Item text: NOT extracted (PROMIS wording is HealthMeasures', ruling
#   2026-09-05; FACT-G and SF-36 wording is their owners').

import re
import sys
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
SAV = "PROMIS Social Supplement di.sav"
DICT = "PROMIS Social Supplement Data Dictionary.xlsx"

COMPANION = ["SSC_CaPS1", "SSC_CaPS3", "SSC_CaPS5", "SSC_CaPS6", "SSC_CaPS8",
             "SSC_CaPS10", "FSE31057x2", "FSE31061x2", "FSE31064x", "FSE31068x",
             "SSQ6x2", "UCLA15x2"]
INSTRUMENTAL = ["CCC31051x3", "CCC31052x", "CCC31055x", "CCC31062x", "CCC31065x",
                "INS_CaPS1", "INS_CaPS2", "INS_CaPS3", "INS_CaPS5", "INS_CaPS6",
                "INS_CaPS8", "SS6", "SS8", "SS9"]
INFORMATIONAL = ["INF_CaPS1", "INF_CaPS2", "INF_CaPS3", "INF_CaPS4", "INF_CaPS5",
                 "FSE31054x2", "FSE31058x2", "SS7x", "SSQ7x", "SSQ5x"]
EMOTIONAL = ["FSE31053x2", "FSE31059x2", "FSE31066x2", "FSE31069x2", "GS1x",
             "GS2x", "GS3x", "GS6x", "SS11x", "SS12x", "SSE_CaPS6", "SSQ1x",
             "SSQ2x", "SSQ3x2", "SSQ4x2", "UCLA16x2", "UCLA19x3", "SSE_CaPS7"]
ISOLATION = ["Iso_CaPS1", "Iso_CaPS2", "Iso_CaPS3", "Iso_CaPS9", "UCLA7x2",
             "UCLA8x3", "UCLA11x2", "UCLA13x3", "UCLA14x2", "UCLA18x2",
             "SCSC2x3", "SCSC3x2", "SS10x", "CARES23x"]
HELD = ["Iso_CaPS6", "legacy_SF01", "legacy_SF02"]
FLAGGED_GF_PIN = "PIN111114"

SITE = {"D": "Duke", "P": "Polimetrix panel", "S": "Stanford", "U": "UNC"}
MODE = {1: "computer", 2: "paper"}


def pools(cols):
    abil = [c for c in cols if c.startswith("SRPPER")] + ["RP1", "RP6"]
    sat = [c for c in cols if c.startswith("SRPSAT")] + ["RP7_CaPS", "RP14_CaPS"]
    glob = [c for c in cols if c.startswith("Global")]
    gf = [c for c in cols if c.startswith("legacy_GF")]
    rp = [c for c in cols if c.startswith("legacy_RP")]
    re_ = [c for c in cols if c.startswith("legacy_RE")]
    return [
        ("promis1ss_abilsr", abil, 35, "PROMIS Ability to Participate in Social Roles and Activities (item pool)"),
        ("promis1ss_satsra", sat, 44, "PROMIS Satisfaction with Social Roles and Activities (item pool)"),
        ("promis1ss_companionship", COMPANION, 12, "PROMIS Companionship (item pool)"),
        ("promis1ss_emotional_support", EMOTIONAL, 18, "PROMIS Emotional Support (item pool)"),
        ("promis1ss_informational_support", INFORMATIONAL, 10, "PROMIS Informational Support (item pool)"),
        ("promis1ss_instrumental_support", INSTRUMENTAL, 14, "PROMIS Instrumental Support (item pool)"),
        ("promis1ss_isolation", ISOLATION, 14, "PROMIS Social Isolation (item pool)"),
        ("promis1ss_global", glob, 10, "PROMIS Global Health"),
        ("promis1ss_factg_fwb", gf, 6, "FACT-G functional well-being"),
        ("promis1ss_sf36_rp", rp, 4, "SF-36 v2 role physical (1-week recall)"),
        ("promis1ss_sf36_re", re_, 3, "SF-36 v2 role emotional (1-week recall)"),
    ]


def read_codes(path):
    x = pd.read_excel(path, sheet_name="Sheet1")
    return {str(n).strip(): {int(c) for c in re.findall(r"(?m)^\s*(-?\d+)\s*=", str(r))}
            for n, r in zip(x["Variable name"], x["Responses"])}


def build(folder):
    folder = Path(folder)
    d, meta = pyreadstat.read_sav(str(folder / SAV))
    assert d.shape == (2208, 212), d.shape
    assert d["pin"].is_unique
    codes = read_codes(folder / DICT)
    codes["Global07"] = set(range(11))  # 0-10 rating; dictionary leaves it blank
    d = d.sort_values("pin").reset_index(drop=True)
    d["id"] = range(1, len(d) + 1)
    vl = meta.variable_value_labels
    age = d["Socio02"].where(d["Socio02"] <= 110)
    assert (d["Socio02"].dropna() > 110).sum() == 1
    cov = pd.DataFrame({
        "id": d["id"],
        "cov_age": age.apply(lambda v: v if pd.isna(v) else int(v)).astype("Int64"),  # one 63.5 -> 63
        "cov_gender": d["Socio03"].map({1: "male", 2: "female"}),
        "cov_hispanic": d["Socio04"].map({0: "no", 1: "yes"}),
        "cov_education": d["Socio07"].map(vl["Socio07"]),
        "cov_marital_status": d["Socio06"].map(vl["Socio06"]),
        "cov_site": d["site"].map(SITE),
        "cov_mode": d["admin"].map(MODE),
        "cov_form": d["form"].map(vl["form"]),
    })
    assert cov["cov_site"].notna().all() and cov["cov_mode"].notna().all()
    gf_bad = d["pin"] == FLAGGED_GF_PIN
    assert gf_bad.sum() == 1
    used = set(HELD)
    tables = {}
    for name, items, n, construct in pools(list(d.columns)):
        assert len(items) == n and len(set(items)) == n, (name, len(items))
        assert not used & set(items), (name, used & set(items))
        used |= set(items)
        parts, pv, cl = [], {}, {}
        for col in items:
            sub = d[~gf_bad] if col.startswith("legacy_GF") else d
            x = pd.DataFrame({"id": sub["id"], "resp": sub[col]}).dropna(subset=["resp"])
            allowed = codes[col]
            assert allowed, col
            assert (x["resp"] == x["resp"].round()).all(), col
            bad = set(x["resp"].astype(int)) - allowed
            assert not bad, (name, col, bad, allowed)
            x["item"] = col
            parts.append(x)
            pv[col], cl[col] = sorted(allowed), construct
        t = pd.concat(parts, ignore_index=True)
        t["resp"] = t["resp"].astype(int)
        t = t.merge(cov, on="id", how="left", validate="many_to_one")
        t = t[["id", "item", "resp"] + [c for c in cov if c.startswith("cov_")]]
        tables[name] = (t, pv, cl)
    items_all = {c for c in d.columns if re.match(
        r"(CARES|CCC|FSE|GS|Global|INF_|INS_|Iso_|RP|SCSC|SRP|SS|UCLA|legacy_)", c)}
    assert items_all == used, sorted(items_all ^ used)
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
        sys.exit("usage: promis1_social_supp.py <folder with the downloaded deposit files>")
    tables = build(argv[0])
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
