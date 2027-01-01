#!/usr/bin/env python3
# Source: https://osf.io/mrp2q, Supplement/data/data_processed.csv, for Vollbracht, Mueller,
#   Lischetzke & Henninger (2026), response styles across response formats, PsyArXiv zevb7.
# Licence: CC BY 4.0 (OSF project).
#
# 501 German-speaking adults answered all 100 HEXACO items: 50 on a 7-point Likert scale
# (LI_ items) and the other 50 on a visual analogue scale, 0-100 (VAS_ items). One table each,
# linked by id. cov_order says which format came first.
# The deposit reverse-scores some items and marks them ".r". That is undone here (8 - x and
# 100 - x) and the ".r" dropped from the code, so every response is as given.
# Item text: not shipped. The deposit's codebook.xlsx has it in German and English, but the
#   HEXACO-PI-R is a block row in the rights register.
# Not the same data as vollbracht_et_al_2026_ambulatory_assessment.
#
# Usage: python3 data/vollbracht_2026_hexaco_formats.py <folder with the .csv>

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


def main(src):
    d = pd.read_csv(src / "data_processed.csv")
    covs = {c: f"cov_{c}" for c in ("order", "age", "gender", "device")}
    d = d.rename(columns=covs)
    for p, total, name, lo, hi in (("LI_", 8, "likert", 1, 7), ("VAS_", 100, "vas", 0, 100)):
        items = [c for c in d if c.startswith(p)]
        for c in [c for c in items if c.endswith(".r")]:
            d[c] = total - d[c]
        d = d.rename(columns={c: c.removesuffix(".r") for c in items})
        items = [c.removesuffix(".r") for c in items]
        ship(long(d, items, covs.values()), f"vollbracht_2026_hexaco_{name}", 501, 50, lo, hi)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
