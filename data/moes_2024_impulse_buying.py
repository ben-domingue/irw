#!/usr/bin/env python3
# Source: https://doi.org/10.21943/auas.27094669.v1
# DOI: 10.21943/auas.27094669.v1
# Moes, A., Fransen, M., Fennis, B. M., & Verhagen, T. (2024). Data Take a deep breath: Exploring the role of mindfulness in impulse buying [Data set]. Amsterdam University of Applied Sciences / figshare. https://doi.org/10.21943/auas.27094669.v1
# Data: nl.sav, us.sav, st2.sav, st3.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: variable and value labels of the files
# Four samples: Dutch (308 with answers) and US (502) panels of study 1, Dutch panels of study 2 (502 with answers) and study 3 (525). ids run on across the samples. The Dutch impulse buying scale and the general Dutch mindfulness scale are each one table over samples; the Dutch study 1 mindfulness scale asks about shopping and the US scale has other answers, so they are separate. Attention checks, re-scored copies, rankings and mixed-format questions are not used. Study 3 showed a mindfulness film (treat = 1) or a control film (0); the US study showed one of two discounts.
# Item text: shipped for the entitlement and promotion attitude tables (variable labels). Not shipped for the published scales (mindfulness, materialism, impulse buying, scarcity, frugality, simplicity) nor for the purchase happiness, regret, film and product blocks, whose wording was not traced or is shortened in the labels
# PII: panel and random ids (replaced by the row position); the name, e-mail, IP and location columns are empty in all four files.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "moes_2024_impulse_buying")
FILES = {
    'nl.sav': ('https://ndownloader.figshare.com/files/49381837',
        '573ecf6dff6fa5c4c5032506537a0a2bcc7979514b52bce0ed9afd5d53aa27d5'),
    'us.sav': ('https://ndownloader.figshare.com/files/49381831',
        '583cadc5c61ca635141cec7845929f2cff6b75b6ea7bc538611c12cca1fa5376'),
    'st2.sav': ('https://ndownloader.figshare.com/files/49381834',
        '22333d7c9747546ab4f6724ff238bfb1bfdf32753a199a95d6ba34561e9aa4b5'),
    'st3.sav': ('https://ndownloader.figshare.com/files/49381840',
        'ec058d8d67d16413559828d97eff93b87a32a1a8b38000a0ed8a89ba79a56fb6'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs, undo=(), top=None):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(items.values()), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside", allowed)
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"] + (["wave"] if "wave" in covs else []))
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    raws = {"study 1": (raw("nl.sav"), 3034, None), "study 1 US": (raw("us.sav"), 502, "latin1"), "study 2": (raw("st2.sav"), 652, None), "study 3": (raw("st3.sav"), 531, None)}
    D, n = {}, 0
    for study, (path, size, enc) in raws.items():
        x = pyreadstat.read_sav(path, encoding=enc)[0]
        assert len(x) == size
        x["id"] = range(n + 1, n + size + 1)
        x["cov_study"] = study
        n += size
        D[study] = x
    nl, us, s2, s3 = D.values()
    g3 = {1: "male", 2: "female", 3: "non-binary or third gender"}
    nl["cov_gender"], nl["cov_age"] = nl["sex"].map(g3), nl["age"]
    s3["cov_gender"], s3["cov_age"], s3["cov_income_group"] = s3["gender_"].map(g3), s3["leeftijd"], s3["inkomen"].where(s3["inkomen"] < 7)
    s2["cov_age"], s2["cov_income_group"] = s2["Q11"], s2["Q12"].where(s2["Q12"] < 7)
    s3["treat"] = s3["conditie"].map({1: 1, 2: 0})
    us["cov_discount_shown"] = us["condition"].map({1: "20% off", 2: "60 cents off"})
    for x in D.values():
        for c in ("cov_gender", "cov_age", "cov_income_group", "treat"):
            if c not in x:
                x[c] = None
        x["cov_age"] = pd.to_numeric(x["cov_age"], errors="coerce").where(lambda a: a.between(16, 100))
    t, seven = "moes_2024_", list(range(1, 8))
    covs = ["cov_study", "cov_gender", "cov_age", "cov_income_group", "treat"]

    def stack(parts, prefix):
        out = []
        for x, cols in parts:
            y = x[["id"] + covs + cols].rename(columns={c: f"{prefix}_{i + 1}" for i, c in enumerate(cols)})
            out.append(y)
        return pd.concat(out, ignore_index=True), [f"{prefix}_{i + 1}" for i in range(len(parts[0][1]))]

    s3ib = [c for c in s3.columns if re.fullmatch(r"Q1_[1-8]\.0", c)]
    assert len(s3ib) == 8
    d, items = stack([(nl, [f"Q37_{i}" for i in range(1, 9)]), (s2, [f"Q9_{i}" for i in range(1, 9)]), (s3, s3ib)], "impulse")
    write(t + "impulse_buying_nl", d, items, seven, covs)
    d, items = stack([(s2, [f"Q15_{i}" for i in range(1, 13)]), (s3, [f"Q1_{i}" for i in range(1, 13)])], "mindful")
    write(t + "mindfulness_nl", d, items, seven, covs)
    own = ["cov_gender", "cov_age"]
    write(t + "mindful_shopping_nl", nl, [f"Q29_{i}" for i in range(1, 12)], seven, own)
    write(t + "entitlement_nl", nl, [f"Q35_{i}" for i in (1, 2, 3)], seven, own)
    own = ["cov_age", "cov_income_group"]
    write(t + "product_interest_nl", s2, [f"Q4_{i}" for i in range(1, 18) if i != 14], seven, own)
    write(t + "purchase_happiness_nl", s2, [f"Q16_{i}" for i in range(1, 4)], seven, own)
    write(t + "purchase_regret_nl", s2, [f"Q17_{i}" for i in range(1, 5)], seven, own)
    write(t + "materialism_nl", s2, [f"Q18_{i}" for i in range(1, 4)], seven, own)
    write(t + "film_check_nl", s3, [f"manip_{i}" for i in range(1, 5)], seven, ["cov_gender", "cov_age", "cov_income_group", "treat"])
    own = ["cov_discount_shown"]
    write(t + "mindfulness_us", us, [f"Q5.{i}" for i in range(2, 14)], [1, 2, 3, 4], own)
    write(t + "promotion_attitude_us", us, [f"Q4.1_{i}" for i in range(1, 6)] + [f"Q4.2_{i}" for i in range(1, 4)], seven, own)
    write(t + "materialism_us", us, [f"Q6.{i}" for i in range(2, 21) if i != 13], seven, own)
    write(t + "impulse_buying_us", us, [f"Q8.{i}" for i in range(2, 23) if i != 16], seven, own)
    write(t + "scarcity_us", us, [f"Q9.{i}" for i in range(2, 14)], seven, own)
    write(t + "frugality_us", us, [f"Q10.1_{i}" for i in range(1, 9)], seven, own)
    write(t + "simplicity_us", us, [f"Q12.1_{i}" for i in range(1, 10)], [1, 2, 3, 4, 5], own)


if __name__ == "__main__":
    main()
