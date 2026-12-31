#!/usr/bin/env python3
# Source: https://osf.io/dhtfw, A-JOURNEY_machine_learning_OSF.xlsx, for Strakeljahn, Calvano,
#   Brecht & Schlier (2026), trans-related stressors and mental health, PsyArXiv vey6t.
#   The A-JOURNEY questionnaire itself: PsyArXiv xjfc8, https://osf.io/xqepm.
# Licence: CC BY 4.0 (OSF project).
#
# 447 trans and non-binary adults in Germany, online. Five tables, linked by id (row number).
#   ajourney  the 107 candidate items of the A-JOURNEY questionnaire, 1 does not apply - 4
#             fully applies, last two weeks. itemcov_facet is the authors' facet, from the item
#             code. The final questionnaire keeps 53 of the items.
#   dass21    DASS-21, 0-3
#   wemwbs    Warwick-Edinburgh Mental Well-being Scale, 14 items, 1-5
#   sfq       Social Functioning Questionnaire, 8 items, 0-3. Higher is worse. The authors
#             corrected item 8, whose options were coded backwards in the survey.
#   ssev      optional suicidality scale, 6 items, 0-5; 31 people chose not to see it
# Items are not reverse-scored (the script checks two A-JOURNEY items that point opposite
# ways). The paper imputes missing demographic data; the item answers are complete whole
# numbers. The authors blanked all demographics, so there are no covariates.
# Item text: shipped for ajourney and dass21. The WEMWBS is a block row; the deposit has no
#   wording for the SFQ or the suicidality scale.
#
# Usage: python3 data/strakeljahn_2026_trans_health.py <folder with the .xlsx>

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"


def long(d, items, extra=()):
    """Wide to long: one row per person and item, unanswered rows dropped."""
    t = d.melt(id_vars=["id", *extra], value_vars=list(items), var_name="item", value_name="resp")
    return t[t["resp"].notna()]


def ship(t, name, ids, k, lo, hi):
    lead = [c for c in ("id", "item", "resp", "resp_raw", "wave", "treat", "rt", "date") if c in t]
    order = {i: n for n, i in enumerate(dict.fromkeys(t["item"]))}
    t = t[lead + [c for c in t if c not in lead]].copy()
    t = t.sort_values(["id"] + [c for c in ("wave",) if c in t], kind="stable")
    assert (t["resp"] % 1 == 0).all()
    t["resp"] = t["resp"].astype(int)
    got = (t["id"].nunique(), len(order), t["resp"].min(), t["resp"].max())
    assert got == (ids, k, lo, hi), (name, got)
    assert not t.duplicated(["id", "item"] + [c for c in ("wave",) if c in t]).any()
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:220]}")
    assert report.conforms and not report.errors, [(f.check, f.message) for f in report.errors]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}: rows={len(t)} ids={ids} items={k} resp={lo}-{hi}")


FACETS = {"gendereuphoria": 7, "depathologization": 3, "expression": 10, "socialsupport": 12,
          "internalized_transphobia": 6, "discrimination": 12,
          "preoccupation_with_perception_of_others": 12, "anticipated_discrimination": 9,
          "inner_critical_voice": 7, "interpersonal_GD": 6, "intrapersonal_GD": 23}


def main(src):
    d = pd.read_excel(src / "A-JOURNEY_machine_learning_OSF.xlsx")
    d["id"] = np.arange(1, len(d) + 1)
    assert d["discrimination_1"].corr(d["discrimination_5"]) < -0.5
    t = long(d, [f"{f}_{i}" for f, k in FACETS.items() for i in range(1, k + 1)])
    t["itemcov_facet"] = t["item"].str.replace(r"_\d+$", "", regex=True)
    ship(t, "strakeljahn_2026_ajourney", 447, 107, 1, 4)
    for p, name, k, n, lo, hi in (("DASS", "dass21", 21, 447, 0, 3), ("WEMWBS", "wemwbs", 14, 447, 1, 5),
                                  ("socialfunctioning", "sfq", 8, 447, 0, 3), ("SSEV", "ssev", 6, 416, 0, 5)):
        items = [f"{p}_{i}" for i in range(1, k + 1)]
        if f"{p}_sum" in d and p != "SSEV":
            assert (d[items].sum(axis=1) == d[f"{p}_sum"]).all()
        ship(long(d, items), f"strakeljahn_2026_{name}", n, k, lo, hi)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
