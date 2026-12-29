#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0275075
# DOI: 10.1371/journal.pone.0275075
# LaJoie, A. S., Holm, R. H., Anderson, L. B., Ness, H. D., & Smith, T. (2022). Nationwide public perceptions regarding the acceptance of using wastewater for community health monitoring in the United States. PLOS ONE, 17(10), e0275075. https://doi.org/10.1371/journal.pone.0275075
# Data: journal.pone.0275075.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0275075.s001
# 3,083 members of an online panel. Privacy item 15 is an attention check that everyone passed and is not used. The confidence and willingness questions (Q7) hold only three codes, 3 to 5, that do not match the questionnaire's 0 to 4 and are not used; the ranking (Q5.1) and tick-all questions are not used. The self-description items are stored 1 to 5 where the questionnaire shows 0 to 4. The postal code is dropped.
# Item text: shipped for awareness and support (the article's S1 file; the data file's own recoded copies, such as AirPollution for Q3.1_1, name each item). Not shipped for privacy, a published scale with no grant found, nor for self_other, where the file does not tie codes to wording; both are in S1 in the order of the codes.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "lajoie_2022_sewer")
FILES = {
    'journal.pone.0275075.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0275075.s002',
        '726acede49772b557bdc979488369e460151fab459f12db8c768d57ab6d7c83a'),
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
    d = pd.read_excel(raw('journal.pone.0275075.s002.xlsx'))
    assert len(d) == 3083
    d["id"] = range(1, 3084)
    scales = {
        'awareness': (['Q3.1_1', 'Q3.1_2', 'Q3.1_3', 'Q3.2_1', 'Q3.2_2', 'Q3.2_3'], 0, 4),
        'support': (['Q3.3_1', 'Q3.3_2', 'Q3.3_3', 'Q3.4_1', 'Q3.4_2', 'Q3.4_3', 'Q3.4_4', 'Q3.5_1', 'Q3.5_2', 'Q3.5_3'], 1, 5),
        'self_other': (['Q6.1_1', 'Q6.1_2', 'Q6.1_3', 'Q6.1_4', 'Q6.2_1', 'Q6.2_2'], 1, 5),
        'privacy': (['Q8.1', 'Q8.2', 'Q8.3', 'Q8.4', 'Q8.5', 'Q8.6', 'Q8.7', 'Q8.8', 'Q8.9', 'Q8.10', 'Q8.11', 'Q8.12', 'Q8.13', 'Q8.14', 'Q8.16', 'Q8.17', 'Q8.18', 'Q8.19', 'Q8.20', 'Q8.21', 'Q8.22', 'Q8.23', 'Q8.24', 'Q8.25', 'Q8.26', 'Q8.27', 'Q8.28', 'Q8.29', 'Q8.30', 'Q8.31', 'Q8.32', 'Q8.33', 'Q8.34', 'Q8.35', 'Q8.36', 'Q8.37'], 1, 5),
    }
    d["cov_repeated_row"] = repeated(d, [c for v in scales.values() for c in v[0]])
    covs = ['cov_repeated_row']
    for name, (items, lo, hi) in scales.items():
        write("lajoie_2022_sewer_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
