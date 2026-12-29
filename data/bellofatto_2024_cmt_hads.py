#!/usr/bin/env python3
# Source: https://zenodo.org/records/10687591
# DOI: 10.5281/zenodo.10687591
# Bellofatto, M., Bertini, A., Tramacere, I., Calabrese, D., et al. (2024). Dataset related to article: Anxiety and depression in Charcot-Marie-Tooth disease: data from the Italian CMT national registry [Data set]. Zenodo. https://doi.org/10.5281/zenodo.10687591
# Data: raw_data.xlsx
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# 317 patients with Charcot-Marie-Tooth disease. Hospital Anxiety and Depression Scale in Italian, 14 items; the file has the answers as words. They are scored 0 to 3 as in the scale, high for more anxiety or depression; the sums give back the two totals of the file. The item code is hads and the number of the item. Odd items are anxiety, even items depression.
# Item text: not shipped -- the headings have the Italian wording of the Hospital Anxiety and Depression Scale, a licensed scale
# PII: none; the running numbers of the registry are not used.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bellofatto_2024_cmt_hads")
FILES = {
    'raw_data.xlsx': ('https://zenodo.org/api/records/10687591/files/Anxiety%20and%20depression%20in%20Charcot-Marie-Tooth%20disease%20data%20from%20the%20Italian%20CMT%20national%20registry-RAW%20DATA.xlsx/content',
        '28ea1473d777cbea1d02ab0c19b100b4f1c994e31adff3f102e568f33db46424'),
}

# answer words of each item, from 0 to 3
SCORES = {
    1: ["Mai", "Ogni tanto, a volte", "Spesso", "Quasi sempre"],
    2: ["Nello stesso modo", "Meno di prima", "Molto poco", "Quasi per niente"],
    3: ["Niente affatto", "In modo relativo e ciò non mi da preoccupazione", "Chiaramente ma in modo non troppo oppressivo", "Indiscutibilmente e in forma acuta"],
    4: ["Come ho sempre fatto", "Un pò meno di un tempo", "Indubbiamente molto meno di un tempo", "Niente affatto"],
    5: ["Solo ogni tanto", "A volte, non troppo spesso", "Spesso", "Molto spesso"],
    6: ["Quasi sempre", "Qualche volta", "Non spesso", "Mai"],
    7: ["Senza difficoltà", "Usualmente", "Non spesso", "Niente affatto"],
    8: ["Niente affatto", "Qualche volta", "Molto spesso", "Quasi sempre"],
    9: ["Niente affatto", "Qualche volta", "Abbastanza spesso", "Molto spesso"],
    10: ["Me ne curo quanto prima", "Forse me ne curo di meno", "Non me ne curo abbastanza", "Indubbiamente"],
    11: ["Niente affatto", "Non particolarmente", "In maniera marcata", "In maniera acuta"],
    12: ["Come ho sempre fatto", "Un bel pò meno di un tempo", "Molto meno di un tempo", "Quasi per niente"],
    13: ["Niente affatto", "Non molto spesso", "Abbastanza spesso", "Molto spesso"],
    14: ["Spesso", "Qualche volta", "Non spesso", "Molto raramente"],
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
    d = pd.read_excel(raw("raw_data.xlsx"))
    assert len(d) == 317
    d["id"] = range(1, len(d) + 1)
    for c in d.columns[2:16]:
        n = int(re.match(r"(\d+)\.", c)[1])
        assert set(d[c].dropna()) == set(SCORES[n]), c
        d[f"hads_{n}"] = d[c].map({w: v for v, w in enumerate(SCORES[n])})
    items = [f"hads_{n}" for n in range(1, 15)]
    full = d[items].notna().all(axis=1)
    for name, start in (("A", 0), ("D", 1)):
        total = d[[c for c in d.columns if str(c).strip() == f"PUNTEGGIO TOTALE {name}"][0]]
        same = (d.loc[full, items[start::2]].sum(axis=1) == total[full]).mean()
        print("totals of the file given back:", name, round(same, 3))
        assert same > 0.98
    write("bellofatto_2024_cmt_hads_anxiety", d, items[0::2], [0, 1, 2, 3], [])
    write("bellofatto_2024_cmt_hads_depression", d, items[1::2], [0, 1, 2, 3], [])


if __name__ == "__main__":
    main()
