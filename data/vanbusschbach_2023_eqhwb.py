#!/usr/bin/env python3
# Source: https://doi.org/10.17026/DANS-X9U-HUCA
# DOI: 10.17026/DANS-X9U-HUCA
# van Busschbach, J. (2023). The uniqueness and overlap of the EQ-HWB and the EQ-5D-5L in four diseases, healthy subjects, and caregivers [Data set]. DANS Data Station Life Sciences. https://doi.org/10.17026/DANS-X9U-HUCA
# Data: 27_online_dataset.ods
# License: CC0 1.0 (CC0 1.0 on the DANS Data Station Life Sciences record)
# Codebook: none
# Adults in China recruited online, 500 people: healthy, or with chronic hepatitis B, HIV/AIDS, depression or anxiety. EQ-5D-5L (5 items, 1-5) and the experimental version of the EQ Health and Wellbeing questionnaire (EQ-HWB, 27 items, 1-5).
# Items keep the column names. Difficulty and severity items run from 1 none to 5 worst; the file does not label the answers.
# Item text: not shipped; the file has short column names only, and EuroQol does not allow its questionnaires to be copied.
# PII: the response code is replaced by the row position; ethnicity and schooling in the person's own words are left out.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "vanbusschbach_2023_eqhwb")
FILES = {
    "27_online_dataset.ods": ("https://lifesciences.datastations.nl/api/access/datafile/30954?format=original",
        "835824a444103344e3b4ade811bed035704eeedf5a78a8d236a57d941bee8a8b"),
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
    import xml.etree.ElementTree as ET
    ns = "{urn:oasis:names:tc:opendocument:xmlns:%s:1.0}"
    with zipfile.ZipFile(raw("27_online_dataset.ods")) as z:
        sheet = next(ET.fromstring(z.read("content.xml")).iter(ns % "table" + "table"))
    rows = []
    for tr in sheet.iter(ns % "table" + "table-row"):
        cells = []
        for c in tr:
            if c.tag.endswith("table-cell"):
                value = c.get(ns % "office" + "value") or "".join(c.itertext())
                cells += [value] * min(int(c.get(ns % "table" + "number-columns-repeated", "1")), 300)
        if any(cells):
            rows.append(cells)
    n = rows[0].index("Q22r6_see") + 1
    d = pd.DataFrame([r[:n] for r in rows[1:]], columns=rows[0][:n])
    assert len(d) == 500 and d["URN"].is_unique
    d["id"] = range(1, 501)
    for c, k in (("Q2_age", "cov_age"), ("Q3_gender", "cov_gender"), ("Q8_carer", "cov_carer"), ("Q1_ls_healthcondition", "cov_health_condition")):
        d[k] = pd.to_numeric(d[c])
    covs = ["cov_age", "cov_gender", "cov_carer", "cov_health_condition"]
    col = list(d.columns)
    eq5d = [c for c in col if c.startswith("Q9_EQ5D5L_")]
    hwb = [c for c in col[col.index("Q23_difficult_wash"):col.index("Q22r6_see") + 1] if c not in eq5d]
    assert len(eq5d) == 5 and len(hwb) == 27
    write("vanbusschbach_2023_eq5d5l", d, eq5d, [1, 2, 3, 4, 5], covs)
    write("vanbusschbach_2023_eqhwb", d, hwb, [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
