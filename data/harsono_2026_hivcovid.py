#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0342667
# DOI: 10.1371/journal.pone.0342667
# Harsono, D., Sklar, K., Silver, M., Frederick, M., Villanueva, M., Edelman, E. J., & Yager, J. E. (2026). Food insecurity and COVID-19-related experiences among people with HIV: A mixed methods analysis and conceptual framework. PLOS ONE, 21(2), e0342667. https://doi.org/10.1371/journal.pone.0342667
# Data: journal.pone.0342667.s002.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 283 people with HIV in the north-east of the United States, during the COVID-19 pandemic; the first survey only (four answered again). The file has no codebook; items are identified by their names. Dates are not kept.
# Item text: not shipped -- the coping items are the Brief COPE and the distress items follow published scales; the file has short names only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "harsono_2026_hivcovid")
FILES = {
    'journal.pone.0342667.s002.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0342667.s002',
        '09559067ed8e2abd85deec2deba9bd5d98bc51e0e672ac2f1e8cddfcde109df9'),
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
    d = pd.read_excel(raw('journal.pone.0342667.s002.xlsx'))
    d = d[d["redcap_event_name"].astype(str).str.startswith("baseline")].reset_index(drop=True)
    assert len(d) == 283
    d["id"] = range(1, 284)
    d["cov_sex_code"] = d["covid_birthsex"]
    c = [x for x in d.loc[:, "cope_work":"cope_makefun"].columns]
    o = [x for x in d.loc[:, "outcomes_worthless":"outcomes_tense"].columns]
    k = ["concern_getting", "concern_sick", "concern_likelysick", "concern_stress", "concern_lonely"]
    assert len(c) == 28 and len(o) == 12
    write("harsono_2026_hivcovid_cope", d, c, [1, 2, 3, 4], ["cov_sex_code"])
    write("harsono_2026_hivcovid_distress", d, o, [1, 2, 3, 4, 5], ["cov_sex_code"])
    write("harsono_2026_hivcovid_concern", d, k, [1, 2, 3, 4], ["cov_sex_code"])


if __name__ == "__main__":
    main()
