#!/usr/bin/env python3
# Source: https://zenodo.org/records/12706958
# DOI: 10.5281/zenodo.12706958
# Olivas Osuna, J. J., Ramiro, L., Vasilopoulou, S., Halikiopoulou, D., Zanotti, L., Santana, A., Rama, J., Clari, E., Gomez, et al. (2024). Socio-political attitudes in France (2023). Zenodo.
# Data: ES26341898_UNED_Survey_FR.sav
# License: CC BY 4.0 (Zenodo record)
# Codebook: none; the .sav labels document the columns, and ES26341898_UNED_Survey_Results_FR.xlsx prints the French questions
# Online panel of French adults, 1,537 people, 2023. item is the source column name.
#   self_description      Q4_4-18, 15 statements about oneself, 1-5
#   perceived_threat      Q6_22-29, eight sources of threat, 1-5
#   meaning_in_life       Q6_34-37, presence of and search for meaning, 1-5
#   political_attitudes   Q7_38-54, democracy, security, immigration and equality, 1-5
#   child_rearing         Q8_55-58, authoritarian child-rearing values, a choice between two qualities, 1-2
#   national_belonging    Q10_63-67, can such a person be a real national, 1 yes, 2 no
#   populism              Q11_68-83 and Q12_84-99, populist and anti-populist statements, 1-5
#   strong_government     Q13_100-103, acceptance of undemocratic measures, 1-5
#   satisfaction          Q14_104-109, satisfaction with services, economy, democracy, 0-10
#   institutional_trust   Q15_111-119, 0-10
#   party_vote_chance     Q19_FR_123-130, chance of ever voting for each party, 0-10
#   party_comfort         Q22_FR_135-142, comfort with each party, 1-5
# Left out: Q5, Q6_30-33 and Q9 (few, unrelated statements), single questions, region, panel identifier, weight.
# Item text: not shipped -- the French wording is in the .xlsx; several batteries adapt published scales and were not cleared.
# PII: none; the panel identifier is not carried over.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "olivasosuna_2024_france_attitudes")
FILES = {
    "ES26341898_UNED_Survey_FR.sav": ("https://zenodo.org/api/records/12706958/files/ES26341898_UNED_Survey_FR.sav/content",
        "ffc6c8eb4e05cdcea34e8594714364a198c590e76b531783422545d0d90e7b0d"),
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
    d, _ = pyreadstat.read_sav(raw("ES26341898_UNED_Survey_FR.sav"))
    assert len(d) == 1537, d.shape
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["AGE"].astype("Int64")
    d["cov_gender"] = d["GENDER"].map({1: "male", 2: "female"})
    d["cov_education"] = d["EDUCATION"].map({1: "no diploma", 2: "primary certificate", 3: "lower secondary certificate",
                                             4: "short vocational diploma", 5: "baccalaureate or equivalent",
                                             6: "first-cycle higher education", 7: "master's level or above", 8: "other"})
    covs = ["cov_age", "cov_gender", "cov_education"]
    r15, r010 = [1, 2, 3, 4, 5], list(range(11))
    blocks = [("self_description", [f"Q4_{i}" for i in range(4, 19)], r15),
              ("perceived_threat", [f"Q6_{i}" for i in range(22, 30)], r15),
              ("meaning_in_life", [f"Q6_{i}" for i in range(34, 38)], r15),
              ("political_attitudes", [f"Q7_{i}" for i in range(38, 55)], r15),
              ("child_rearing", [f"Q8_{i}" for i in range(55, 59)], [1, 2]),
              ("national_belonging", [f"Q10_{i}" for i in range(63, 68)], [1, 2]),
              ("populism", [f"Q11_{i}" for i in range(68, 84)] + [f"Q12_{i}" for i in range(84, 100)], r15),
              ("strong_government", [f"Q13_{i}" for i in range(100, 104)], r15),
              ("satisfaction", [f"Q14_{i}" for i in range(104, 110)], r010),
              ("institutional_trust", [f"Q15_{i}" for i in range(111, 120)], r010),
              ("party_vote_chance", [f"Q19_FR_{i}" for i in range(123, 131)], r010),
              ("party_comfort", [f"Q22_FR_{i}" for i in range(135, 143)], r15)]
    assert not repeated(d, [c for _, cols, _ in blocks for c in cols]).any()
    for table, cols, allowed in blocks:
        write("olivasosuna_2024_" + table, d, cols, allowed, covs)


if __name__ == "__main__":
    main()
