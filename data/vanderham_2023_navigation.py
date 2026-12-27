#!/usr/bin/env python3
# Source: https://doi.org/10.34894/C7WCZW
# DOI: 10.34894/C7WCZW
# van der Ham, I., Claessen, M., Evers, A., & van der Kuil, M. (2023). Large-scale assessment of human navigation ability across the lifespan [Data set]. DataverseNL. https://doi.org/10.34894/C7WCZW
# Data: data_files.zip
# License: CC BY 4.0 (CC BY 4.0 on the DataverseNL record)
# Codebook: none (question text in the first data row)
# Visitors to a Dutch public science event who took an online navigation test, 11,887 people aged 8 to 100, 2017-2018. A virtual route, then: recognising landmarks (LMR, 8 per person in one of two sets), pointing to the end point (EgoLoc), placing landmarks on a map (AlloLoc), choosing the turn (RouteEgo) and choosing the two closest landmarks (RouteAllo), all scored 0/1; the first four parts give each person a random half of their items. Also the 22-item Wayfinding Questionnaire (1-7, about 7,900 people) and the three of its questions that everyone answered first.
# The deposit's own scored columns are used. A few RouteEgo cells hold 2 or 3 where a score belongs and are dropped. The questionnaire was shown in a mobile (mWFQ) and a desktop (WFQ) layout with the same questions; the two are joined under WFQ1-WFQ22 with cov_modality. The deposit recodes mobile item 2 to 1-7 and that column is used.
# Item text: not shipped; the desktop column headings carry the Dutch questions but cut the long ones short.
# PII: province, start time and free text are left out.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request
import zipfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vanderham_2023_navigation")
FILES = {
    "data_files.zip": ("https://dataverse.nl/api/access/datafile/381630?format=original",
        "c43f2370903ffba292090d18ffe1e5d7bf72c6b6ffb9cc6a07690e5faf253cb0"),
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


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    with zipfile.ZipFile(raw("data_files.zip")) as z:
        with z.open(next(n for n in z.namelist() if n.endswith("grote groep-main set.xlsx"))) as fh:
            s = pd.read_excel(fh, sheet_name=0)
    label = s.iloc[0].astype(str).str.strip()
    d = s.iloc[1:].reset_index(drop=True).copy()
    assert len(d) == 11887
    d["id"] = range(1, 11888)
    d["cov_age"] = pd.to_numeric(d["age_corrected"])
    for c, k in (("gender_combined", "cov_gender"), ("education_Verhagen", "cov_education")):
        d[k] = pd.to_numeric(d[c])
    d["cov_modality"] = d["Modality"]
    covs = ["cov_age", "cov_gender", "cov_education", "cov_modality"]
    # the scored columns have no header; their names stand in the first data row
    want = [f"LMR{v}_{i}" for v, n in (("A", ("f1", "f2", "f3", "f4", "1", "3", "5", "7")), ("B", ("f1", "f2", "f3", "f4", "2", "4", "6", "8"))) for i in n]
    want += ["EgoLoc1", "EgoLoc2", "LocEgo3", "EgoLoc4", "LocEgo5", "EgoLoc6", "EgoLoc7", "EgoLoc8"] + [f"AlloLoc{i}" for i in range(1, 9)]
    items = {}
    for w in want:
        hit = [c for c in s.columns if label[c] == w and set(pd.to_numeric(d[c], errors="coerce").dropna().unique()) <= {0, 1}]
        assert len(hit) == 1, (w, hit)
        items[hit[0]] = w
    items.update({f"RouteEgo{i}.2": f"RouteEgo{i}" for i in range(1, 9)})
    items.update({("RouteAllo 1" if i == 1 else f"Route Allo {i}"): f"RouteAllo{i}" for i in range(1, 5)})
    write("vanderham_2023_navigation", d, items, [0, 1], covs)
    for i in range(1, 23):
        m = pd.to_numeric(d["mWFQ2_corrected" if i == 2 else f"mWFQ{i}"], errors="coerce")
        w = pd.to_numeric(d[f"WFQ{i}_1"], errors="coerce")
        assert not (m.notna() & w.notna()).any()
        d[f"WFQ{i}"] = m.fillna(w)
    write("vanderham_2023_wayfinding", d, [f"WFQ{i}" for i in range(1, 23)], [1, 2, 3, 4, 5, 6, 7], covs)
    write("vanderham_2023_wayfinding_short", d, ["Navi_1", "Navi_2", "Navi_3"], [1, 2, 3, 4, 5, 6, 7], covs)


if __name__ == "__main__":
    main()
