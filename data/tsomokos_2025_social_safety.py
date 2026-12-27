#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/QAEH3
# DOI: 10.17605/OSF.IO/QAEH3
# Tsomokos, D. I., Alley, J., Mengelkoch, S., Norman, J. B., & Slavich, G. M. (2025). Social Safety Questionnaire: Development and validation of a new psychometric instrument [Data set]. OSF. https://doi.org/10.17605/OSF.IO/QAEH3
# Data: data.csv
# License: GPL-3.0 (stated on the deposit)
# Codebook: Social Safety Scale Development_June 11, 2025_10.35.csv (first data row has the wording of each column)
# People who failed one of the two attention items (attchk_1, attchk_3) are left out. The demographic codes are kept as codes: the deposit gives no value labels for them. State of residence and all free-text answers are not carried.
# Item text: shipped where the wording is the authors own or free to use; the other scales are held (see itemtext_provenance.csv).
# PII: a platform participant ID (PID) and a response ID, replaced by the row position; free-text demographic answers are not carried.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "tsomokos_2025_social_safety")
FILES = {
    'data.csv': ('https://osf.io/download/v46ak/',
        '9e9e9fecf7af168138136c39d3f1c51f239d745b97f27fd70d6a0b2b8c89414a'),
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
    d = pd.read_csv(raw("data.csv"), low_memory=False)
    d["id"] = range(1, len(d) + 1)
    d = d[(d["attchk_1"] == 5) & (d["attchk_3"] == 1)].copy()
    ren = {"p_age": "age", "p_gender": "gender_code", "p_trans": "trans_code", "p_race": "race_code", "p_orientation": "orientation_code", "p_region": "region_code", "p_religion": "religion_code", "p_class": "class_code", "p_ladder": "ses_ladder", "p_relstatus": "relationship_code"}
    d = d.rename(columns={a: "cov_" + b for a, b in ren.items()})
    covs = ["cov_" + b for b in ren.values()]
    r = lambda lo, hi: list(range(lo, hi + 1))
    num = lambda p, n: [f"{p}{i}" for i in range(1, n + 1)]
    write("tsomokos_2025_social_safety", d, num("SSQ", 40), r(1, 5), covs)
    write("tsomokos_2025_mspss", d, num("S", 12), r(1, 7), covs)
    write("tsomokos_2025_loneliness", d, num("L", 20), r(0, 3), covs)
    write("tsomokos_2025_social_safeness", d, num("G", 11), r(0, 4), covs)
    write("tsomokos_2025_k6", d, num("K", 6), r(0, 4), covs)
    write("tsomokos_2025_everyday_discrim", d, num("EDS_frequency_", 10), r(1, 6), covs)
    write("tsomokos_2025_childhood_discrim", d, num("CDS_Summer_", 5), r(1, 5), covs)
    write("tsomokos_2025_childhood_home", d, num("CU", 3) + num("CR", 3), r(1, 7), covs)
    write("tsomokos_2025_identity_strength", d, num("p_idstrength_", 6), r(1, 5), covs)
    write("tsomokos_2025_identity_conceal", d, num("p_identityconceal_", 4), r(1, 6), covs)
    write("tsomokos_2025_political_ideology", d, num("p_political_ideol_", 3), r(1, 7), covs)


if __name__ == "__main__":
    main()
