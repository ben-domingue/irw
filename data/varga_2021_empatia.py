#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0257719
# DOI: 10.1371/journal.pone.0257719
# Varga, K., MacDonncha, C., Blondel, L., Bozzano, E., Burlot, F., Costa, R., Debois, N., Delon, D., Figueiredo, A., Foerster, J., Gjaka, M., Gonçalves, C., Guidotti, F., Pesce, C., Pišl, A., Rheinisch, E., Rolo, A., Rozman, S., Ryan, G., Templet, A., Tessitore, A., Warrington, G., Capranica, L., & Doupona, M. (2021). Collective conceptualization of parental support of dual career athletes: The EMPATIA framework. PLOS ONE, 16(9), e0257719. https://doi.org/10.1371/journal.pone.0257719
# Data: journal.pone.0257719.s003.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 336 parents of athletes who combine sport and school. How important each of 80 statements on their needs is, 1 to 5; a few zeros are not answers and are dropped. The country is read from the code of the answer sheet.
# Item text: not shipped -- the file has item numbers only; the statements are listed in the article.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "varga_2021_empatia")
FILES = {
    'journal.pone.0257719.s003.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0257719.s003',
        '0b8324edd5e8a8e4f4779ed304d9d12a1883fb373bb588f4b720180b348d4391'),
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
    d = pd.read_excel(raw('journal.pone.0257719.s003.xlsx'))
    assert len(d) == 336
    d["id"] = range(1, 337)
    d["cov_country"] = d["ID"].str[:2].map({"SL": "Slovenia", "IT": "Italy", "FR": "France", "PT": "Portugal", "IR": "Ireland"})
    assert d["cov_country"].notna().all()
    write("varga_2021_empatia", d, [f"s{i}" for i in range(1, 81)], [1, 2, 3, 4, 5], ["cov_country"])


if __name__ == "__main__":
    main()
