#!/usr/bin/env python3
# Source: https://zenodo.org/records/11367936
# DOI: 10.5281/zenodo.11367936
# Held, J., Hamann, K. R., Jans, L., Masson, T., Fritsche, I., Goedkoop, F., Perlaviciute, G., Athenstaedt, U., & Corcoran, K. (2024). Energy citizenship as people's perceived (collective) rights and responsibilities in a just and sustainable energy transition - scale development and validation. PLOS ONE, 96(None), 102310. https://doi.org/10.1016/j.jenvp.2024.102310
# Data: Task_2.4_Energy_Citizenship_Scale_Study_3.sav, Task_2.4_Energy_Citizenship_Scale_Study_2.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/11367936/files/Codebook%20Energy%20Citizenship%20Scale%20Study%203.xlsx/content
# Energy citizenship: study 2 (1,542 adults in Austria) and study 3 (386 people, mostly students). Both studies gave the same 18 items: nine about the person ("Ich") and nine about EU citizens as a group ("Wir"), 1 (do not agree at all) to 7 (fully agree); cov_study marks the study and the ids of study 3 follow those of study 2. The item codes are the names in the codebook of study 2; study 3 has the same names with a prefix (ECIch_ECIch1 = Ich1). The other scales are from study 3 only. Items that the file also holds reversed are used as given (names ending in _I). Two attention checks (UBAK16, EcoC25) are left out. Environmental knowledge is scored 1 for the option marked 6, the right one in the codebook, and 0 for the others. Study 1 has 67 people and is not used.
# Item text: shipped for the energy citizenship tables (codebooks of the deposit); held for the others, which are published scales with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "held_2024_energy")
FILES = {
    'Task_2.4_Energy_Citizenship_Scale_Study_3.sav': ('https://zenodo.org/api/records/11367936/files/Task%202.4%20Energy%20Citizenship%20Scale%20Study%203.sav/content',
        '0e197947fc1c4ac83c75bfdfcd8029ad257156a77fe5f6a93552251fc8c98678'),
    'Task_2.4_Energy_Citizenship_Scale_Study_2.sav': ('https://zenodo.org/api/records/11367936/files/Task%202.4%20Energy%20Citizenship%20Scale%20Study%202.sav/content',
        '72091bf2f0630ad7f425af31d86f67577d064b2a36f3e81dc4484bc03c2a0e0d'),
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
    a = pd.read_spss(raw([n for n in FILES if "Study_2" in n][0]), convert_categoricals=False)
    b = pd.read_spss(raw([n for n in FILES if "Study_3" in n][0]), convert_categoricals=False)
    assert (len(a), len(b)) == (1542, 386)
    b = b.rename(columns={f"EC{p}_EC{p}{i}": f"{p}{i}" for p in ("Ich", "Wir") for i in range(1, 10)})
    a["id"], b["id"] = range(1, 1543), range(1543, 1929)
    a["cov_study"], b["cov_study"] = 2, 3
    sex = {1.0: "male", 2.0: "female", 3.0: "diverse"}
    a["cov_gender"], b["cov_gender"] = a["Gender"].map(sex), b["Geschlecht"].map({1.0: "male", 2.0: "female", 3.0: "diverse"})
    a["cov_birth_year"], b["cov_age"] = a["Birthyear"], b["Alter"]
    b["cov_education"] = b["Bildungsniveau"].map({1.0: "none", 2.0: "secondary school", 3.0: "apprenticeship", 4.0: "Matura", 5.0: "university"})
    b["cov_employment"] = b["Beschaeftigung"].map({1.0: "apprentice", 2.0: "student", 3.0: "job seeking", 4.0: "part time", 5.0: "full time", 6.0: "retired", 666666.0: "other"})
    b["cov_housing"] = b["Wohnsituation"].map({1.0: "rented apartment", 2.0: "owned apartment", 3.0: "rented house", 4.0: "owned house"})
    both = pd.concat([a, b], ignore_index=True)
    covs = ["cov_study", "cov_gender", "cov_age", "cov_birth_year"]
    write("held_2024_energy_individual", both, [f"Ich{i}" for i in range(1, 10)], list(range(1, 8)), covs)
    write("held_2024_energy_collective", both, [f"Wir{i}" for i in range(1, 10)], list(range(1, 8)), covs)
    covs = ["cov_gender", "cov_age", "cov_education", "cov_employment", "cov_housing"]
    b.columns = [c.split("_", 1)[1] if c.split("_")[0] in ("Wertealternativ", "UmweltBAffKog", "UmweltBVer", "Energieeinstellung", "EcoCitizenship") else c for c in b.columns]
    write("held_2024_energy_values", b, [f"W{i}" for i in range(1, 12)], list(range(1, 7)), covs)
    rev = {6, 8, 13, 14}
    write("held_2024_energy_env_awareness", b, [f"UBAK{i}" + ("_I" if i in rev else "") for i in range(1, 16)], list(range(1, 6)), covs)
    write("held_2024_energy_env_behavior", b, ["UBV1", "UBV2", "UBV3_I", "UBV4", "UBV5", "UBV6", "UBV7"], list(range(1, 6)), covs)
    know = [f"UW{i}" for i in (1, 2, 3, 4, 6, 7, 8)]
    b[know] = (b[know] == 6).astype(int).where(b[know].notna())
    write("held_2024_energy_env_knowledge", b, know, [0, 1], covs)
    write("held_2024_energy_attitude", b, [f"EE{i}" + ("_I" if i in (3, 5, 7, 8) else "") for i in range(1, 10)], list(range(1, 5)), covs)
    write("held_2024_energy_ecocitizenship", b, [f"EcoC{i}" for i in range(1, 25)], list(range(1, 6)), covs)


if __name__ == "__main__":
    main()
