#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0273281
# DOI: 10.1371/journal.pone.0273281
# Kelly, P., Macêdo, T., Felipe, T., Maia, M., Suely, A., Herminia, G., Jatahy, M., Gomes, L., Barroso, L., Lima, T. Z., Holzinger, B., Ribeiro, S., & Mota-Rolim, S. (2022). Lucid dreaming increased during the COVID-19 pandemic: An online survey. PLOS ONE, 17(9), e0273281. https://doi.org/10.1371/journal.pone.0273281
# Data: journal.pone.0273281.s002.csv
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 1,773 adults in Brazil, online in the COVID-19 pandemic. The file has 1,857 rows; 84 are full copies of another row in all 93 columns and are left out. The answers are words in the file and are numbered here in their order.
# Sleep and dreams: 12 questions on how often something happens, asked for the time before (wave 0) and during (wave 1) the pandemic in the same questionnaire. 0 less than monthly, 1 less than weekly, 2 1-2 times a week, 3 3-5 times a week, 4 (almost) daily.
# Insomnia: the 7 questions of the Insomnia Severity Index. Distress: the 4 questions of the PHQ-4. Free answers and places are not kept.
# Item text: not shipped -- the Insomnia Severity Index is a published instrument with no grant found; for the others the file has short names only (in Portuguese).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kelly_2022_luciddream")
FILES = {
    'journal.pone.0273281.s002.csv': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0273281.s002',
        '15ce01fe554f8318a1995f03dc850bdadd68a48a5632d5a9eb57d77d944c393e'),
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
    d = pd.read_csv(raw('journal.pone.0273281.s002.csv'))
    assert len(d) == 1857
    d = d.drop_duplicates().reset_index(drop=True)
    assert len(d) == 1773
    d["id"] = range(1, 1774)
    norm = lambda s: s.astype("string").str.strip().str.lower()
    freq = {"less than monthly": 0, "less than weekly": 1, "1-2 times a week": 2, "3-5 times a week": 3, "(almost) daily": 4, "(almost) every night": 4, "(amolst) every night": 4}
    pairs = {"dific.adorm": 0, "dific.dorm": 0, "despertar.cedo": 0, "desconf.pernas": 0, "hipnotico": 0, "sonolento": 0, "freq.fadigado": 0, "fala.dormindo": 0, "canta.sono": 0, "lembra.sonhos": 0, "freq.pesadelos": 0, "sonho.lucido": 0}
    odd = {"hipnotico.durante": "hipinoticos.durante", "freq.fadigado.durante": "freq.fadiago.durante"}
    parts = []
    for w, when in ((0, "antes"), (1, "durante")):
        x = pd.DataFrame({"id": d["id"], "wave": w})
        for p in pairs:
            c = f"{p}.{when}"
            c = odd.get(c, c)
            x[p] = norm(d[c]).map(freq)
            assert x[p].notna().sum() == d[c].notna().sum(), c
        parts.append(x)
    write("kelly_2022_luciddream_sleep", pd.concat(parts, ignore_index=True), list(pairs), [0, 1, 2, 3, 4], ["wave"])
    amount = {"not at all": 0, "a little": 1, "moderately": 2, "a lot": 3, "extremely": 4, "too much": 4}
    isi = pd.DataFrame({"id": d["id"]})
    for c in ["severidade.dific.adormecer", "severidade.dific.dormir", "severidade.cordar.cedo", "satisfacao.sono", "problema.sono.perceptivel", "problema.sono.preocupado", "problema.sono.compromete"]:
        m = {"very satisfied": 0, "satisfied": 1, "neutral": 2, "unsatisfied": 3, "very unsatisfied": 4} if c == "satisfacao.sono" else amount
        isi[c] = norm(d[c]).map(m)
        assert isi[c].notna().sum() == d[c].notna().sum(), (c, set(norm(d[c]).dropna()) - set(m))
    write("kelly_2022_luciddream_isi", isi, [c for c in isi if c != "id"], [0, 1, 2, 3, 4], [])
    phq = pd.DataFrame({"id": d["id"]})
    for c in [c for c in d.columns if c.startswith("incomodado.")]:
        phq[c] = norm(d[c]).map({"not at all": 0, "some days": 1, "most days": 2, "almost daily": 3})
        assert phq[c].notna().sum() == d[c].notna().sum(), c
    write("kelly_2022_luciddream_phq4", phq, [c for c in phq if c != "id"], [0, 1, 2, 3], [])


if __name__ == "__main__":
    main()
