#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0239444
# DOI: 10.1371/journal.pone.0239444
# Bushuven, S., Dettenkofer, M., Sippel, S., Koenig, S., Bushuven, S., & Schneider-Brachert, W. (2020). Speaking up behavior and cognitive bias in hand hygiene: Competences of German-speaking medical students. PLOS ONE, 15(9), e0239444. https://doi.org/10.1371/journal.pone.0239444
# Data: journal.pone.0239444.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 1,156 started the survey and up to 1,095 answered a block. Suggestions in free text are not kept.
# Agreement is scored as in the article: no 0, poor 1, partial 2, fair 3, complete 4.
# Hand disinfection in 12 situations: 1 is in 99% of cases or more often and 5 is never, so a low number is the good answer; 0 is no answer and is dropped. The eight items on speaking up have the same layout.
# Item text: shipped (English headings of the file; the survey was in German).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bushuven_2020_handhygiene")
FILES = {
    'journal.pone.0239444.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0239444.s001',
        '2007b2b5e5bb2eb6d63d4ce2752be930dee7852eefb534f4bd47207e81658b30'),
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
    d = pd.read_excel(raw('journal.pone.0239444.s001.xlsx'))
    assert len(d) == 1156
    d["id"] = range(1, 1157)
    cols = [str(c).strip() for c in d.columns]
    d.columns = [*range(len(cols) - 1), "id"]  # some headings appear twice, so columns are taken by place
    agree = {"do not  agree": 0, "poor agree": 1, "partially agree": 2, "fair agree": 3, "complete agree": 4}
    def block(first, n, code):
        i = cols.index(first)
        return {i + k - 1: f"{code}{k}" for k in range(1, n + 1)}
    own = block("I conduct hand hygiene if indicated in a situation", 6, "self")
    other = block("Fellow students conduct hand hygiene if indicated in a situation", 11, "others")
    for c in [*own, *other]:
        d[c] = d[c].map(agree).where(d[c].notna())
    write("bushuven_2020_handhygiene_self", d, own, [0, 1, 2, 3, 4], [])
    write("bushuven_2020_handhygiene_others", d, other, [0, 1, 2, 3, 4], [])
    write("bushuven_2020_handhygiene_when", d, block("Before greeting a patient with a handshake (WHO-1)", 12, "when"), [1, 2, 3, 4, 5], [])
    write("bushuven_2020_handhygiene_speakup", d, block("Visitors", 8, "speakup"), [1, 2, 3, 4, 5], [])


if __name__ == "__main__":
    main()
