#!/usr/bin/env python3
# Source: https://www.frontiersin.org/articles/10.3389/fpsyg.2020.584567/full
# DOI: 10.3389/fpsyg.2020.584567
# Martínez-Martí, M. L., Theirs, C. I., Pascual, D., & Corradi, G. (2020). Character Strengths Predict an Increase in Mental Health and Subjective Well-Being Over a One-Month Period During the COVID-19 Pandemic Lockdown. Frontiers in Psychology, 11, 584567. https://doi.org/10.3389/fpsyg.2020.584567
# Data: Data_Sheet_1.zip
# License: CC BY 4.0 (stated on the article)
# Codebook: none
# Adults in Spain during the COVID-19 lockdown, 348 people, measured about one month apart; wave 1 is March-April 2020, wave 2 April-May 2020.
# Character Strengths Rating Form, 24 items, 1-9; GHQ-12, 0-3, higher is worse on every item; Satisfaction With Life Scale, 5 items, 1-5 in the file (the article says 1-7);
# Scale of Positive and Negative Experience, 12 items, 1-5; Posttraumatic Growth Inventory, 21 items, 0-5, second wave only.
# Second-wave GHQ items are named P1 to P12 in the source and get the first-wave names (GHQP1, GHQN2 and so on), matched by number.
# A five-item block named PMS is left out because neither the file nor the article says what it is.
# Professions and countries are free text or place and are left out. One cell of a work-situation column holds a typed email address; that column is not used.
# Item text: not shipped -- the variable labels name items but give no wording; all are published instruments.
# PII: one typed email address in one cell (see above); no other.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import tempfile
import urllib.request
import zipfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "martinezmarti_2020_strengths")
FILES = {
    'Data_Sheet_1.zip': ('https://ndownloader.figshare.com/files/25181246',
        '9156da329cd34806961f0bab62f4f82c027e89430471141751aee6ba0fd1dd86'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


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
    with zipfile.ZipFile(raw("Data_Sheet_1.zip")) as z, tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "strengths.sav")
        with open(path, "wb") as fh:
            fh.write(z.read("1_character_strength_COVID_data.sav"))
        d = pd.read_spss(path, convert_categoricals=False)
    assert len(d) == 348
    d["id"] = range(1, 349)
    d["cov_age"] = d["EDAD"]
    d["cov_gender"] = d["Género"].map({1: "male", 2: "female"})
    covs = ["cov_age", "cov_gender"]
    cols = list(d.columns)
    ghq = [c for c in cols if re.fullmatch(r"GHQ[PN]\d+", c)]
    affect = cols[cols.index("Positivos"):cols.index("PA_pre")]
    strengths = [c[:-4] for c in cols[cols.index("Creat_pre"):cols.index("Espirit_pre") + 1]]
    after = {c.lower(): c for c in cols if c.lower().startswith("post")}
    two = {
        "ghq12": (ghq, {c: "POSTGHQP" + c[4:] for c in ghq}, [0, 1, 2, 3]),
        "swls": ([f"SWLS{i}" for i in range(1, 6)], {f"SWLS{i}": f"POSTSWLS{i}" for i in range(1, 6)}, [1, 2, 3, 4, 5]),
        "spane": (affect, {c: after["post" + c.lower()] for c in affect}, [1, 2, 3, 4, 5]),
        "character_strengths": ([s + "_pre" for s in strengths], {s + "_pre": s + "_post" for s in strengths}, list(range(1, 10))),
    }
    assert [len(two[k][0]) for k in two] == [12, 5, 12, 24]
    for table, (first, second, allowed) in two.items():
        code = {c: c[:-4] if c.endswith("_pre") else c for c in first}
        a = d[["id"] + covs + first].rename(columns=code).assign(wave=1)
        b = d[["id"] + covs + [second[c] for c in first]].rename(columns={second[c]: code[c] for c in first}).assign(wave=2)
        write("martinezmarti_2020_" + table, pd.concat([a, b], ignore_index=True), list(code.values()), allowed, ["wave"] + covs)
    write("martinezmarti_2020_ptgi", d, [f"POSTPGI{i}" for i in range(1, 22)], [0, 1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
