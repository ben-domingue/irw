#!/usr/bin/env python3
# Source: https://osf.io/ea8s5, Analysis/kfo_anon.rds and kfo_items_anon.rds, for Weiss, Hepp,
#   Seitz, Lai, Kleindienst, Steinmann, Bertsch & Niedtfeld (2026), PsyArXiv whpx9.
# Licence: CC BY 4.0 (OSF project).
#
# 575 German adults from a clinical research unit: 233 with borderline personality disorder
# and 342 healthy controls (cov_group). Two tables, linked by id (row number; the two files
# hold the same people in the same order, which the script checks).
#   hexaco60  HEXACO-60, 1-5, as answered (the file's reversed copies are not used)
#   pid5sf    PID-5-SF, 100 items, 0-3. 338 people filled in the short form; the other 237
#             the full PID-5, from which the authors took the same 100 items. The file has
#             no missing answers because the authors dropped incomplete cases.
# No age or gender is in the deposit.
# Item text: not shipped. HEXACO and PID-5 are block rows in the rights register.
#
# Usage: python3 data/weiss_2026_bpd_traits.py <folder with the .rds files>

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadr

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
    a = pyreadr.read_r(src / "kfo_anon.rds")[None].reset_index(drop=True)
    b = pyreadr.read_r(src / "kfo_items_anon.rds")[None].reset_index(drop=True)
    shared = [c for c in b if c.startswith("Hex_1_") and c in a and c[6:].isdigit()]
    assert len(shared) >= 25 and (a[shared].to_numpy(float) == b[shared].to_numpy(float)).all()
    d = pd.DataFrame({"id": np.arange(1, len(a) + 1)})
    d["cov_group"] = a["group"].astype(int).map({0: "healthy control", 1: "borderline personality disorder"})
    assert d["cov_group"].value_counts().tolist() == [342, 233]
    hexa = ["Hex_1"] + [f"Hex_1_{i}" for i in range(2, 61)]
    pid = [f"PIV_{i:03d}" for i in range(1, 101)]
    d = pd.concat([d, a[hexa].astype(float), b[pid].astype(float)], axis=1)
    ship(long(d, hexa, ["cov_group"]), "weiss_2026_hexaco60", 575, 60, 1, 5)
    ship(long(d, pid, ["cov_group"]), "weiss_2026_pid5sf", 575, 100, 0, 3)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
