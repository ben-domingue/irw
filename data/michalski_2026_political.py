#!/usr/bin/env python3
# Source: https://osf.io/j5tay, "Study 1.sav" and "Study 2.sav", for Michalski, Marchlewska &
#   Karakula (2026), political knowledge and anti-democratic sentiment, PsyArXiv 2zxhg.
# Licence: CC BY 4.0 (OSF project).
#
# Two Polish online panel samples matched to national quotas: Study 1 (Ariadna) N = 705,
# Study 2 (Pollster) N = 1,622. Different people; ids are 1-705 and 1001-2622.
#   Pooled, with cov_study: national identification, national narcissism and support for
#     democracy. The paper says Study 2 measured them "in the same way" or with "the same
#     scale", and wording, order and anchors match in the two files.
#   One table per study: political knowledge (other questions), conspiracy beliefs (anchors
#     are true/not true in Study 1, agree/disagree in Study 2), and dictatorship endorsement
#     (7 items in Study 1, 5 of them renumbered in Study 2: item k is Study 1's k + 2).
#   Study 2 only: Poland as a democratic state.
# Attitude items are as answered, 1-5. The deposit's reverse-scored copies (..r) are not used.
# Political knowledge: resp is 1 if correct, resp_raw the option chosen (1-4). "I don't know"
#   (5 in Study 1, 99 in Study 2) is a non-response and its rows are dropped. The key is the
#   deposit's: the script checks it against the authors' own _corr columns.
# cov_gender is empty for the three people in Study 2 whom the paper counts as non-binary.
# Item text: shipped for knowledge, conspiracy beliefs, dictatorship and Poland as a democratic
#   state; held for the other three (named scales, no grant found).
#
# Usage: python3 data/michalski_2026_political.py <folder holding "Study 1" and "Study 2">

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadstat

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


KEY = {1: [2, 2, 4, 3, 1, 2, 4, 1, 2, 2, 3, 2], 2: [3, 4, 2, 2, 1, 4, 1, 2, 3, 2]}
EDU = {1: "primary or none", 2: "vocational", 3: "secondary or post-secondary", 4: "university"}
COVS = ["cov_age", "cov_gender", "cov_education", "cov_political_conservatism"]


def main(src):
    s = {}
    for n in (1, 2):
        d, _ = pyreadstat.read_sav(src / f"Study {n}" / f"Study {n}.sav")
        d = d.rename(columns={c: f"cov_{c.lower()}" for c in d
                              if c.lower() in ("age", "gender", "education", "political_conservatism")})
        d["id"] = np.arange(1, len(d) + 1) + (n - 1) * 1000
        d["cov_gender"] = d["cov_gender"].map({1: "woman", 2: "man"})
        d["cov_education"] = d["cov_education"].map(EDU)
        d["cov_study"] = n
        s[n] = d
    N = {1: 705, 2: 1622}
    both = pd.concat(s.values(), ignore_index=True)

    def items(p, k):
        return [f"{p}_{i}" for i in range(1, k + 1)]

    for name, p, k in (("national_identification", "National_Identification", 3),
                       ("national_narcissism", "National_Narcissism", 5),
                       ("democracy_support", "Support_for_Democracy", 8)):
        ship(long(both, items(p, k), COVS + ["cov_study"]), f"michalski_2026_{name}", 2327, k, 1, 5)
    ship(long(s[2], items("Poland_as_a_Democratic_State", 8), COVS),
         "michalski_2026_poland_democratic_state", 1622, 8, 1, 5)
    for n in (1, 2):
        ship(long(s[n], items("Conspiracy_Beliefs", 5), COVS), f"michalski_2026_conspiracy_s{n}", N[n], 5, 1, 5)
        k = {1: 7, 2: 5}[n]
        ship(long(s[n], items("Dictatorship_Endorsement", k), COVS), f"michalski_2026_dictatorship_s{n}",
             N[n], k, 1, 5)
        q = [f"POLKNOW_Q{i + 1}" for i in range(len(KEY[n]))]
        for c, a in zip(q, KEY[n]):
            assert ((s[n][c] == a) == (s[n][f"{c}_corr"] == 1)).all()
        t = long(s[n], q, COVS).rename(columns={"resp": "resp_raw"})
        t = t[t["resp_raw"] != {1: 5, 2: 99}[n]].copy()
        t["resp_raw"] = t["resp_raw"].astype(int)
        assert t["resp_raw"].between(1, 4).all()
        t["resp"] = (t["resp_raw"] == t["item"].map(dict(zip(q, KEY[n])))).astype(int)
        ship(t, f"michalski_2026_polknow_s{n}", t["id"].nunique(), len(q), 0, 1)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
