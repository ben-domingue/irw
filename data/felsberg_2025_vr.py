#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0320215
# DOI: 10.1371/journal.pone.0320215
# Felsberg, D. T., McGuirt, J. T., Ross, S. E., Raisbeck, L. D., Howard, C. K., & Rhea, C. K. (2025). Clinician perspectives on virtual reality use in physical therapy practice in the United States. PLOS ONE, 20(4), e0320215. https://doi.org/10.1371/journal.pone.0320215
# Data: journal.pone.0320215.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 658 therapists. The headings are the full statements; the item code is v and the position of the column in the sheet, counted from 0. Statements for and against virtual reality are as given, not reversed.
# Item text: not shipped -- the statements head the columns; they belong to the ADOPT-VR2, used with the authors' permission, and no grant for others was found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "felsberg_2025_vr")
FILES = {
    'journal.pone.0320215.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0320215.s002',
        '134a5b885d33754b91645b7a4a0977c383bb4be97af3b046af827ac9b27b1303'),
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
    d = pd.read_excel(raw('journal.pone.0320215.s002.xlsx'))
    names = list(d.columns)
    first = names.index("Using VR in treatment sessions with my clients is a good idea")
    assert first == 108
    d = d.rename(columns={c: f"v{i}" for i, c in enumerate(names)})
    assert len(d) == 658
    d["id"] = range(1, 659)
    d["cov_age"] = d["v1"]
    d["cov_gender"] = d["v2"]
    d["cov_profession"] = d["v7"]
    scales = {
        'attitudes': (['v108', 'v109', 'v110', 'v111', 'v112', 'v113', 'v114', 'v115', 'v116', 'v117', 'v118'], 1, 9),
        'social_influence': (['v124', 'v125', 'v126', 'v127', 'v128', 'v129', 'v130'], 1, 9),
        'self_efficacy': (['v135', 'v136', 'v137', 'v138', 'v139', 'v140', 'v141', 'v142', 'v143', 'v144', 'v145', 'v146', 'v147'], 1, 9),
        'conditions': (['v131', 'v132', 'v133', 'v134', 'v148', 'v149', 'v150', 'v151', 'v152', 'v153', 'v154', 'v155', 'v156', 'v157', 'v158', 'v159', 'v160', 'v161', 'v162'], 1, 9),
        'intention': (['v163', 'v164', 'v165'], 1, 9),
    }
    d["cov_repeated_row"] = repeated(d, [c for v in scales.values() for c in v[0]])
    covs = ['cov_age', 'cov_gender', 'cov_profession', 'cov_repeated_row']
    for name, (items, lo, hi) in scales.items():
        write("felsberg_2025_vr_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
