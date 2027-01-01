#!/usr/bin/env python3
# Source: https://osf.io/kg75p, data.csv (the authors' own experiment), for Zajdler, Nadarevic,
#   Wache & Schnuerch (2026), stability of the truth effect, PsyArXiv 4xkvd.
# Licence: CC BY 4.0 (OSF project).
#
# US adults on CloudResearch Connect, two sessions about a week apart, 300 trivia statements
# (half true) dealt at random. Two tables, linked by id and item (statement number):
#   truth     rated truth, 1 definitely false - 6 definitely true, 100 statements in session 1
#             and 150 in session 2. resp is the rating, not whether it was right; the
#             statement's status is itemcov_statement_true (1 true, 0 false).
#   interest  rated interest on first seeing a statement, 1 not at all - 6 very interesting
# wave: session. trial_repetition (truth): new; short = seen earlier in the same session;
#   one_week = seen in session 1, judged in session 2.
# rt: seconds. Values of zero or below (104 truth, 100 interest) are blank. Very long times are
#   kept as recorded, up to 58 minutes for a truth rating.
# Dropped: participant 1, whose rows hold two different people's sessions, and participant 244
#   (the authors' "software failure"), whose repetition codes contradict the session.
# cov_exclude_reason: why the authors left a person out ("include" for the 200 they analysed).
#   51 people did session 1 only.
# Attention check items are not shipped.
# Item text: shipped (the deposit's statements.xlsx).
#
# Usage: python3 data/zajdler_2026_truth_effect.py <folder with the .csv>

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
    d = pd.read_csv(src / "data.csv", low_memory=False)
    d = d[~d["sub"].isin([1, 244])]
    assert not d.duplicated(["sub", "session", "item"]).any()
    # Session 2 rows leave the demographics blank; take them from session 1.
    g = d.groupby("sub")
    assert (g[["age", "gender", "english", "exclude_why"]].nunique() <= 1).all().all()
    d["cov_age"] = g["age"].transform("first")
    d["cov_gender"] = g["gender"].transform("first").map({1: "male", 2: "female", 3: "non-binary"})
    d["cov_exclude_reason"] = d["exclude_why"]
    d = d.rename(columns={"sub": "id", "session": "wave"})
    d["itemcov_statement_true"] = (d["status"] == "T").astype(int)
    d["trial_repetition"] = d["retention"].map({0: "new", 1: "short", 2: "short", 3: "one_week"})
    keep = ["cov_age", "cov_gender", "cov_exclude_reason", "itemcov_statement_true"]
    for name, y, rt, extra in (("truth", "Y", "Y_RT", ["trial_repetition"]),
                               ("interest", "interest", "interest_RT", [])):
        t = d[d[y].notna()].rename(columns={y: "resp", rt: "rt"})
        t = t[["id", "item", "resp", "wave", "rt", *extra, *keep]].copy()
        t["rt"] = (t["rt"].where(t["rt"] > 0) / 1000).round(3)
        t = t.sort_values("item", kind="stable")
        ship(t, f"zajdler_2026_{name}", 278, 300, 1, 6)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
