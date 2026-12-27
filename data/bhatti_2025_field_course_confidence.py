#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.zcrjdfnqs
# DOI: 10.5061/dryad.zcrjdfnqs
# Bhatti, H. A., Arcila Hernández, L., Balachandran, L., Kouba, P., Croll, D., Dayton, G., Marnocha, E., Beltran, R., & Zavaleta, E. (2025). Differential item functioning analysis reveals equitable confidence development in undergraduate field courses [Data set]. Dryad. https://doi.org/10.5061/dryad.zcrjdfnqs
# Data: data.csv
# License: CC0 1.0 (stated on the deposit)
# Codebook: README of the deposit
# Biology students of the University of California, Santa Cruz, in a lecture course or one of two field courses. wave 1 before, 2 after the course. Five student numbers occur in two courses with different details, so id is the row.
# Item text: shipped (README)
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bhatti_2025_field_course_confidence")
FILES = {
    'data.csv': ('https://datadryad.org/api/v2/files/4993771/download',
        '09c26eba042329b6808fdf2352d8760ed534ba73f03b74bceb962efd3ce2f062'),
}


def raw(name):
    """Download once (Dryad needs an API token in DRYAD_TOKEN), check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0", "Authorization": "Bearer " + os.environ["DRYAD_TOKEN"]})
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
    d = pd.read_csv(raw("data.csv"))
    assert len(d) == 568
    d["id"] = range(1, 569)
    d["cov_course"] = d["Course"].map({"BIO20C": "lecture course", "BIO82": "introductory field course", "CEC": "intensive field course"})
    d["cov_gender"] = d["Gender"].map({"F": "female", "M": "male"})
    for c in ("URM", "EOP", "FIF"):
        d["cov_" + c.lower()] = d[c].map({"Y": "yes", "N": "no"})
    covs = ["cov_course", "cov_gender", "cov_urm", "cov_eop", "cov_fif"]
    items = ["Flora", "ExpDesign", "OralPres", "FieldResearch", "CareerScience", "GradDegree"]
    both = pd.concat([d[["id"] + covs + [c + w for c in items]].rename(columns={c + w: c for c in items}).assign(wave=i) for i, w in ((1, "Pre"), (2, "Post"))])
    write("bhatti_2025_field_course_confidence", both, items, [1, 2, 3, 4, 5], ["wave"] + covs)


if __name__ == "__main__":
    main()
