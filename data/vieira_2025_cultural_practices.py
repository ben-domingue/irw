#!/usr/bin/env python3
# Source: https://doi.org/10.25824/redu/FN5XFV
# DOI: 10.25824/redu/FN5XFV
# Vieira, G. S., & Nicolau Netto, M. (2025). Práticas culturais e consumo de audiovisual entre discentes da UNICAMP [Data set]. Repositório de Dados de Pesquisa da Unicamp. https://doi.org/10.25824/redu/FN5XFV
# Data: Praticas_culturais_e_consumo_de_audiovisua_l_19.04.25_-_11h15_-_Co_pia_para_Redu.xlsx
# License: CC BY-NC 4.0 (stated on the deposit)
# Codebook: none
# Unicamp students, Brazil, 604 rows of which 601 agreed to take part. Survey of cultural practices and audiovisual consumption. Ten question blocks, each with one stem and one row per item; the item is the block prefix and the position of the row, and the source column and the block's stem are checked.
# resp is the number that opens each answer label. Series preferences were asked of the 558 who watch series.
# Not used: single questions, yes/no questions, the film directors block (its answers mix knowing and liking) and all free text. Course, year of entry and towns are left out.
# Item text: shipped (column headings hold the stem and the row; answer labels are in the cells).
# Files are the deposit's originals (format=original); the site's download address moves to a storage server that is not always reachable.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vieira_2025_cultural_practices")
FILES = {
    'Praticas_culturais_e_consumo_de_audiovisua_l_19.04.25_-_11h15_-_Co_pia_para_Redu.xlsx': ('https://redu.unicamp.br/api/access/datafile/14929',
        '3fa613f5c030a1b3e4f0f54c2ef547b84906c170ed4b6df28589851f15344d2b'),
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
    d = pd.read_excel(raw('Praticas_culturais_e_consumo_de_audiovisua_l_19.04.25_-_11h15_-_Co_pia_para_Redu.xlsx'))
    assert len(d) == 604
    head = [" ".join(str(c).split()) for c in d.columns]
    cols = list(d.columns)
    d["id"] = range(1, 605)
    d = d[d[cols[1]].str.startswith("Concordo")].copy()
    assert len(d) == 601
    d["cov_age"] = pd.to_numeric(d[cols[2]], errors="coerce")
    d["cov_level"] = d[cols[5]].map({"Graduação": "undergraduate", "Pós-graduação": "postgraduate"})
    for table, a, b, p, top in [
            ('vieira_2025_leisure_activities', 39, 58, 'act', 4),
            ('vieira_2025_culture_info_sources', 69, 76, 'src', 4),
            ('vieira_2025_desired_activities', 77, 96, 'des', 4),
            ('vieira_2025_reading_tastes', 111, 123, 'read', 5),
            ('vieira_2025_exhibition_tastes', 124, 133, 'exh', 5),
            ('vieira_2025_music_tastes', 134, 154, 'mus', 5),
            ('vieira_2025_social_media_use', 155, 164, 'soc', 4),
            ('vieira_2025_film_tastes', 169, 187, 'film', 5),
            ('vieira_2025_tv_tastes', 212, 230, 'tv', 5),
            ('vieira_2025_series_tastes', 235, 254, 'ser', 5),
    ]:
        stem = head[a].split("[")[0]
        assert all(head[i].startswith(stem) and head[i].endswith("]") for i in range(a, b + 1))
        assert not head[a - 1].startswith(stem) and not head[b + 1].startswith(stem)
        x = d.copy()
        for i in range(a, b + 1):
            x[cols[i]] = pd.to_numeric(x[cols[i]].astype(str).str.extract(r"^(\d)")[0])
        write(table, x, {cols[i]: f"{p}{i - a + 1}" for i in range(a, b + 1)}, list(range(1, top + 1)), ["cov_age", "cov_level"])


if __name__ == "__main__":
    main()
