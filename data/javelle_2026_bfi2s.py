#!/usr/bin/env python3
# Source: https://osf.io/sj6ch, data/study2_bfi_items.csv and data/study2_corpus.csv, for
#   Javelle, Dahan, Zian Alabdeen Ali, Chambon & Dubourg (2026), PsyArXiv 5ebuq, Study 2.
# Licence: CC BY 4.0 (OSF project).
#
# BFI-2-S, 30 items, 1-5, from 4,509 adult video game players on a gamified web platform.
# Items are as answered: the authors reverse-score in their own R script, not in the file.
# Answers were required, so nothing is missing. id is the row number in the item file.
# The players' favourite games and playing times are not shipped.
# Item text: not shipped. The BFI-2 is a block row in itemtext/instrument_rights_register.csv.
#
# Usage: python3 data/javelle_2026_bfi2s.py <folder with the two .csv files>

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
    b = pd.read_csv(src / "study2_bfi_items.csv")
    covs = ["age", "gender", "country", "level_of_english", "level_of_understanding"]
    p = pd.read_csv(src / "study2_corpus.csv", usecols=["id", *covs]).drop_duplicates()
    assert p["id"].is_unique and set(p["id"]) == set(b["id"])
    d = b.merge(p, on="id", validate="1:1", how="left")
    d["id"] = np.arange(1, len(d) + 1)
    d = d.rename(columns={c: f"cov_{c}" for c in covs})
    t = long(d, [f"bigfive_{i}" for i in range(1, 31)], [f"cov_{c}" for c in covs])
    ship(t, "javelle_2026_bfi2s", 4509, 30, 1, 5)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
