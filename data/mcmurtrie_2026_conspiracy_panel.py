#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35119168, "Deidentified long data times 14 to 25.csv",
#   for McMurtrie & Williams (2026), societal discontent and conspiracy belief, PsyArXiv sc7nk.
# Licence: CC BY 4.0 (figshare).
#
# 839 adults in the United Kingdom, Australia and New Zealand (Prolific), surveyed monthly from
# November 2023 to October 2024. These are waves 14-25 of a longer study; wave keeps those
# numbers. Everyone here answered at least two of them. Ten tables, linked by id.
#   Every wave: conspiracy (16 theories, 1-5), cmq (5 items, 1-11 for 0-100%), paranoia (3, 1-11),
#     discontent (3, 1-5), loneliness (3, 1-5), connectedness (6, 1-5), precarity (3, 1-5)
#   Wave 14 only: aot (actively open-minded thinking, 7), dichotomous (dichotomous thinking, 15),
#     closure (need for closure, 15), all 1-5. The deposit gives these as AOT, dich_think and
#     NFC without the wording. Its scores are plain means of the columns, so any
#     reverse-keyed item has already been turned round and cannot be told apart.
#     NFC is read as need for closure: it has 15 items and correlates .55 with dichotomous
#     thinking and -.22 with open-minded thinking.
# discontent_satisf ("I am satisfied with society") is reversed in the deposit and is turned
#   back here (6 - x), so 5 means satisfied.
# date: start of the survey, Unix seconds, taking the file's clock time as UTC.
# Not shipped: CB_1-CB_10 (wave 14), which neither the paper nor the deposit identifies; two single
#   questions on news; the Wason task; attention checks; scores; session and response codes.
# Item text: shipped for conspiracy and cmq. The other every-wave scales come from published
#   scales with no grant found; the wave 14 wording is not in the deposit.
#
# Usage: python3 data/mcmurtrie_2026_conspiracy_panel.py <folder with the .csv>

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
    d = pd.read_csv(src / "Deidentified long data times 14 to 25.csv", low_memory=False)
    assert not d.duplicated(["participant_ID", "wave"]).any()
    d = d.rename(columns={"participant_ID": "id"})
    d["date"] = pd.to_datetime(d["StartDate"], format="%d/%m/%Y %H:%M").astype("datetime64[s]").astype("int64")
    assert d["date"].between(1698796800, 1730419200).all()
    assert d["discontent_satisf"].corr(d["discontent_fear"]) > 0.3
    d["discontent_satisf"] = 6 - d["discontent_satisf"]
    every = {"conspiracy": ("consp_", 16, 5), "cmq": ("cmq_", 5, 11), "paranoia": ("PCL_", 3, 11),
             "discontent": ("discontent_", 3, 5), "loneliness": ("lonely_", 3, 5),
             "connectedness": ("connect_", 6, 5), "precarity": ("precarity_", 3, 5)}
    once = {"aot": ("AOT_", 7, 5), "dichotomous": ("dich_think_", 15, 5), "closure": ("NFC_", 15, 5)}
    for name, (p, k, top) in {**every, **once}.items():
        items = [c for c in d if c.startswith(p) and not c.endswith("_score")]
        t = long(d, items, ["wave", "date"])
        ship(t, f"mcmurtrie_2026_{name}", 839 if name in every else 680, k, 1, top)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
