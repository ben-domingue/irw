#!/usr/bin/env python3
# Source: https://zenodo.org/records/7487271 and eleven more records of the GREI series, listed in FILES
# DOI: 10.5281/zenodo.7487271, 7406467, 5594508, 5594491, 7496544, 7495251, 7496981, 7496912, 7495436, 7495563, 7499837, 7499782
# Garcia Bacete, F. J., Marande Perrin, G., Munoz Tinoco, M. V., & GREI Group (2023). GREI Longitudinal Project datasets. Zenodo.
# Data: one .sav per record (latin-1 strings)
# License: CC BY 4.0 (each Zenodo record)
# Codebook: the "Met-D" file in each record gives item wording and value codes
# Spanish primary school children (Castellon and Seville), rated by themselves, their parents or their teachers.
# One representative wave per instrument (2026-10 rule for this series), the one with the most answers among those checked.
#   qti_p            Questionnaire on Teacher Interaction - Primary, pupils, grade 4, 1-5
#   eqi_yv           Emotional Quotient Inventory: Youth Version, pupils, grade 6, 1-4
#   harter           Harter self-perception profile, pupils, grade 4, 1-4 (4 = most competent)
#   harter_pictorial Harter pictorial scale, pupils, grade 2, 1-4 (4 = most competent)
#   merrell_home     Home & Community Social Behavior Scales, parents, grade 6, 1-5
#   merrell_school   School Social Behavior Scales, teachers, grade 6, 1-5
#   parenting        Parenting Practices Questionnaire, mother's form, grade 6, 1-5
#   sdq_parent, sdq_teacher  Strengths and Difficulties Questionnaire, items 1-25, grade 6, 0-2
#   tops             Taxonomy of Problematic Social Situations, teachers, grade 1, 1-5
#   pti_parent       Parent-Teacher Involvement, parents, grade 6, 0-4
#   pti_teacher      Parent-Teacher Involvement, teachers, grade 1, 0-4
# Items the deposit had reverse-coded are returned to the answer given: 12 EQ-i:YV items and 3 parenting items (the codebook
#   gives their codes in reverse), and SDQ 7, 11, 14, 21, 25. For the SDQ the codebook does not say so, but the deposit's
#   subscale sums add these columns unreversed, and each correlates positively with the problem items of its subscale.
# Not shipped: factor and dimension scores, SDQ 26-34 (comments and impact questions), the PLAY-Q and peer nomination records.
# Item text: not shipped -- wording is in the Met-D files, but these are third-party instruments whose rights were not cleared.
# PII: comment fields are not used. id is the deposit's 6-digit study code, the same child across tables.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd
import pyreadstat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "garciabacete_2023_grei_battery")
FILES = {
    "QTI-P_Data_CC_T4-Post.sav": ("https://zenodo.org/api/records/7487271/files/QTI-P_Data_CC_T4-Post.sav/content",
        "fa27f03baa30c64a130b4648bef88b276219ec1f8a9a65ba7b3b6c754e1f6992"),
    "EMOTIONAL INTELLIGENCE-EQi-YV_Data_CC-CS_T6-Post.sav": ("https://zenodo.org/api/records/7406467/files/EMOTIONAL%20INTELLIGENCE-EQi-YV_Data_CC-CS_T6-Post.sav/content",
        "1e4cc63f4628c9a46f707a6c9f8d233f0f2dbc5a16cd4041b5c07f5ac8b954c5"),
    "HARTER_Data_CC-CS_T4-Post.sav": ("https://zenodo.org/api/records/5594508/files/HARTER_Data_CC-CS_T4-Post.sav/content",
        "4767a5699ef60dbc7e96aa8bf5b9e7c7846018bf12d142427500a57db418c265"),
    "HARTER-P_Data_CC-CS_T2-Post.sav": ("https://zenodo.org/api/records/5594491/files/HARTER-P_Data_CC-CS_T2-Post.sav/content",
        "d138a7794e8cedafb000e9c81824f7f2889a0f79a3a1d2a06add72e3ab240983"),
    "MERRELL-HOME_Data_CC_T6-Post.sav": ("https://zenodo.org/api/records/7496544/files/MERRELL-HOME_Data_CC_T6-Post.sav/content",
        "63788060ee347cea5c3405e1f7167dd36e254716752222d3b556a35049890465"),
    "MERRELL-SCHOOL_Data_CC-CS_T6-Post.sav": ("https://zenodo.org/api/records/7495251/files/MERRELL-SCHOOL_Data_CC-CS_T6-Post.sav/content",
        "e763f2fb464f3535eed30b41b44ff90ff9f2b4725d02938c8e31c97c77457399"),
    "PARENTING_Data_CC_T6-Post.sav": ("https://zenodo.org/api/records/7496981/files/PARENTING_Data_CC_T6-Post.sav/content",
        "0fd8472ab831005d202e0dde1fc21af4db6742a4fb7d86348c5b24082775832d"),
    "SDQ-P_Data_CC_T6-Post.sav": ("https://zenodo.org/api/records/7496912/files/SDQ-P_Data_CC_T6-Post.sav/content",
        "0ad8ea8c5c6ba326ca25e5f056d181ad51d6b145f72d37790f87bed815b56142"),
    "SDQ-T_Data_CC-CS_T6-Post.sav": ("https://zenodo.org/api/records/7495436/files/SDQ-T_Data_CC-CS_T6-Post.sav/content",
        "b48f84b6ff05c886f6ec0c90c26dedd6dd985513b3c75d5e1cb8690dee76b94f"),
    "TOPS_Data_CC-CS_T1-Pre.sav": ("https://zenodo.org/api/records/7495563/files/TOPS_Data_CC-CS_T1-Pre.sav/content",
        "16f81cb6a00064606eafa12ce010fa7df51f5779882c05de54fc679240aacd3c"),
    "PTI-P_Data_CC_T6-Post.sav": ("https://zenodo.org/api/records/7499837/files/PTI-P_Data_CC_T6-Post.sav/content",
        "c4e1356f0c6e22e78b75c7ae44d268871e348b7abed1ba92c6c09a8519d7028d"),
    "PTI-T_Data_CC-CS_T1-Pre.sav": ("https://zenodo.org/api/records/7499782/files/PTI-T_Data_CC-CS_T1-Pre.sav/content",
        "a18bf3f160c99a49c4038ba17578b2e8e7378ff440eabfe1cab151049abeb717"),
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
    eqi_rev = [6, 15, 21, 26, 28, 35, 37, 46, 49, 53, 54, 58]
    spec = [
        # table, file, wave suffix, item columns, allowed codes, reverse-coded columns, top
        ("qti_p", "QTI-P_Data_CC_T4-Post.sav", "_T4post", [f"QTI_P_{i:02d}" for i in range(1, 49)], range(1, 6), [], None),
        ("eqi_yv", "EMOTIONAL INTELLIGENCE-EQi-YV_Data_CC-CS_T6-Post.sav", "_T6post", [f"EQi_YV_{i:02d}" for i in range(1, 61)],
         range(1, 5), [f"EQi_YV_{i:02d}" for i in eqi_rev], 5),
        ("harter", "HARTER_Data_CC-CS_T4-Post.sav", "_T4post", [f"Harter{i}" for i in range(1, 37)], range(1, 5), [], None),
        ("harter_pictorial", "HARTER-P_Data_CC-CS_T2-Post.sav", "_T2post", [f"Harter_P{i}" for i in range(1, 25)], range(1, 5), [], None),
        ("merrell_home", "MERRELL-HOME_Data_CC_T6-Post.sav", "_T6post",
         [f"Merrell_Home_{s}{i}" for s in "AB" for i in range(1, 33)], range(1, 6), [], None),
        ("merrell_school", "MERRELL-SCHOOL_Data_CC-CS_T6-Post.sav", "_T6post",
         [f"Merrell_School_{s}{i}" for s in "AB" for i in range(1, 33)], range(1, 6), [], None),
        ("parenting", "PARENTING_Data_CC_T6-Post.sav", "_T6post", [f"Parenting{i}_M" for i in range(1, 63)], range(1, 6),
         ["Parenting24_M", "Parenting38_M", "Parenting52_M"], 6),
        ("sdq_parent", "SDQ-P_Data_CC_T6-Post.sav", "_T6post", [f"SDQ{i}_P" for i in range(1, 26)], range(0, 3),
         [f"SDQ{i}_P" for i in (7, 11, 14, 21, 25)], 2),
        ("sdq_teacher", "SDQ-T_Data_CC-CS_T6-Post.sav", "_T6post", [f"SDQ{i}_T" for i in range(1, 26)], range(0, 3),
         [f"SDQ{i}_T" for i in (7, 11, 14, 21, 25)], 2),
        ("tops", "TOPS_Data_CC-CS_T1-Pre.sav", "_T1pre", [f"TOPS{i}" for i in range(1, 45)], range(1, 6), [], None),
        ("pti_parent", "PTI-P_Data_CC_T6-Post.sav", "_T6post", [f"PTI{i}_P" for i in range(1, 27)], range(0, 5), [], None),
        ("pti_teacher", "PTI-T_Data_CC-CS_T1-Pre.sav", "_T1pre", [f"PTI{i}_T" for i in range(1, 22)], range(0, 5), [], None),
    ]
    for table, name, suffix, items, allowed, undo, top in spec:
        d, _ = pyreadstat.read_sav(raw(name), encoding="LATIN1")
        d.columns = [c[:-len(suffix)] if c.endswith(suffix) else c for c in d.columns]
        assert d["ID"].is_unique
        d["id"] = d["ID"].astype(int)
        d["cov_sex"] = d["Sex"].map({0: "boy", 1: "girl"})
        d["cov_site"] = d["Sample"].map({11: "Castellon", 13: "Seville"})
        assert d["cov_site"].notna().all()
        d["cov_classroom"] = d["Classroom"].astype("Int64")
        write("garciabacete_2023_" + table, d, items, list(allowed), ["cov_sex", "cov_site", "cov_classroom"], undo, top)


if __name__ == "__main__":
    main()
