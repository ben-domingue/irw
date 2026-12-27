#!/usr/bin/env python3
# Source: https://zenodo.org/records/13853843
# DOI: 10.5281/zenodo.13853843
# Arndt, V. (2024). ORGANSPENDEBEREITSCHAFT - Anwendung der Theorie des geplanten Verhaltens und Durchführung einer Intervention [Data set]. Zenodo. https://doi.org/10.5281/zenodo.13853843
# Data: Daten_25.04.24.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/13853843/files/Codebuch.pdf/content
# Theory of planned behavior questionnaire after a video. Answers are 1 to 7 as stored; for most items 1 is full agreement and 7 none, for BB_ind_bew_2, BB_ind_kon_4, BB_ind_bew_4, BB_ind_kon_5, NB_ind_bew_2, SN_dir_3, CB_ind_kon_1, CB_ind_kon_2, PBC_dir_1 and PBC_dir_2 the options were shown the other way round (codebook). treat = 1 for the 105 people who saw the video on brain death and 0 for the 116 who saw a control video. 60 people who stopped or were screened out have no answers. The two intention items and the video check questions are not built.
# Item text: shipped (German wording and options in the codebook of the deposit).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "arndt_2024_organ_donor")
FILES = {
    'Daten_25.04.24.xlsx': ('https://zenodo.org/api/records/13853843/files/Daten_25.04.24.xlsx/content',
        'c48eb214422fe30ac955c02973252baeb01a7f53993566fdbc8e308403b670ff'),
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
    d = pd.read_excel(raw('Daten_25.04.24.xlsx'))
    d = d[d["PBC_dir_3"] > 0].reset_index(drop=True)
    assert len(d) == 221
    d["id"] = range(1, 222)
    d["treat"] = (d["hirntod_1"] > 0).astype(int)
    d["cov_gender"] = d["geschlecht"].map({1: 'female', 2: 'male', 3: 'diverse'})
    d["cov_age"] = d["alter"]
    d["cov_education"] = d["bildungsabschluss"].map({1: 'none', 2: 'lower secondary (Hauptschule)', 3: 'intermediate secondary (Realschule)', 4: 'Fachabitur', 5: 'Abitur', 6: 'apprenticeship', 7: 'bachelor', 8: 'master', 9: 'doctorate'})
    covs = ['treat', 'cov_gender', 'cov_age', 'cov_education']
    write("arndt_2024_organ_donor_behav_beliefs", d, [f"BB_ind_{k}_{i}" for i in range(1, 6) for k in ("kon", "bew")], list(range(1, 8)), covs)
    write("arndt_2024_organ_donor_attitude", d, ["ATB_dir_1a", "ATB_dir_1b", "ATB_dir_1c", "ATB_dir_1d", "ATB_dir_2"], list(range(1, 8)), covs)
    write("arndt_2024_organ_donor_normative_beliefs", d, [f"NB_ind_{k}_{i}" for i in range(1, 4) for k in ("kon", "bew")], list(range(1, 8)), covs)
    write("arndt_2024_organ_donor_norm", d, ["SN_dir_1", "SN_dir_2", "SN_dir_3"], list(range(1, 8)), covs)
    write("arndt_2024_organ_donor_control", d, [f"CB_ind_{k}_{i}" for i in (1, 2) for k in ("kon", "bew")] + ["PBC_dir_1", "PBC_dir_2", "PBC_dir_3"], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
