#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/32B4X
# DOI: 10.17605/OSF.IO/32B4X (paper 10.1371/journal.pone.0250823)
# Tavani, J. L., Delouvée, S., & Monaco, G. L. (2020). Assessing credibility and representations of science [Data set]. OSF. https://doi.org/10.17605/OSF.IO/32B4X
# Data: study_1a.csv, study_1b.csv, study_1c.csv, study_2.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Studies 1a, 1b, 1c and 2 (cov_study); wave 2 is the retest of study 1b. The attention item COCHE2, the recoded copies VAC2_I and VAC4_I and the free associations of study 2 are not used. The sex codes are not explained in the deposit.
# Item text: not shipped -- the files have item codes only; the Credibility of Science scale is printed in the paper.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tavani_2020_science")
FILES = {
    'study_1a.csv': ('https://osf.io/download/zwds8/',
        'bd82e3ad0ef0333ad3903b874dbef147bde812370eba34489d5ffbd829ca7a8c'),
    'study_1b.csv': ('https://osf.io/download/v2gme/',
        '62f91d8fcb1d005af015e045ff112156348c920c328b33979125dca8e22a8585'),
    'study_1c.csv': ('https://osf.io/download/uhpm2/',
        '0c3182b05d7a172c997e57a44a27c264a2d97594bc8adfedf30d599e199887a0'),
    'study_2.csv': ('https://osf.io/download/2qfxr/',
        '7191658c6039b6b0c8f7b7dd71fcdfb87548304a0ce485aabd53f22f1cec9e9f'),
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
    def load(name, study):
        d = pd.read_csv(raw(name), sep=None, engine="python", encoding="utf-8-sig")
        d.columns = [str(c).strip() for c in d.columns]
        d["id"] = [f"{study}_{i}" for i in range(1, len(d) + 1)]
        d["cov_study"] = study
        age = next(c for c in ("AGE", "age") if c in d)
        sex = next(c for c in ("GENRE", "sexe", "SEXE") if c in d)
        d["cov_age"] = pd.to_numeric(d["age" if "age" in d else age], errors="coerce")
        d["cov_sex_code"] = pd.to_numeric(d[sex], errors="coerce")
        d = d.rename(columns={f"SCIENCE{i}": f"Science{i}" for i in range(1, 7)}).rename(columns={f"CONSPI{i}": f"Conspi{i}" for i in range(1, 16)})
        return d

    a, b, c, e = load("study_1a.csv", "1a"), load("study_1b.csv", "1b"), load("study_1c.csv", "1c"), load("study_2.csv", "2")
    covs = ["cov_study", "cov_age", "cov_sex_code"]
    sci = [f"Science{i}" for i in range(1, 7)]
    again = b[["id"] + covs + [s + "_t2" for s in sci]].rename(columns={s + "_t2": s for s in sci})
    x = pd.concat([v[["id"] + covs + sci].assign(wave=w) for v, w in ((a, 1), (b, 1), (c, 1), (e, 1), (again, 2))], ignore_index=True)
    write("tavani_2020_science_credibility", x, sci, list(range(1, 8)), covs + ["wave"])
    own = ["cov_age", "cov_sex_code"]
    write("tavani_2020_tipi", b, [i for i in b.columns if re.fullmatch(r"TIPI[A-Z]+_[12]", i)], list(range(1, 8)), own)
    write("tavani_2020_objectivity", b, [f"Obj{i}" for i in range(1, 5)], list(range(1, 8)), own)
    con = [f"Conspi{i}" for i in range(1, 16)]
    write("tavani_2020_conspiracy", pd.concat([b, c], ignore_index=True), con, [1, 2, 3, 4, 5], covs)
    write("tavani_2020_vaccine_attitudes", c, [f"VAC{i}" for i in range(1, 6)], list(range(1, 8)), own)
    write("tavani_2020_science_attitude", e, [f"ATT{i}" for i in range(1, 5)], list(range(-3, 4)), own)


if __name__ == "__main__":
    main()
