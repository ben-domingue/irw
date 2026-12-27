#!/usr/bin/env python3
# Source: https://zenodo.org/records/16754080
# DOI: 10.5281/zenodo.16754080
# Ferrin Pereira, M., García-Albacete, G. M., Calvo, A., Sánchez-Vítores, I., et al. (2025). GENPOL project. Political participation of women in politics. Individual data from five waves [Data set]. Zenodo. https://doi.org/10.5281/zenodo.16754080
# Data: genpol.dta
# License: CC BY 4.0 (stated on the deposit)
# Codebook: codebook. genpol. individual data. 5waves. FINAL.xlsx (10.5281/zenodo.16754573)
# Online panel in Spain on gender and politics: 16,272 interviews with 6,977 people in five waves (2020, 2021, 2022, 2023, 2025), with new people added at each wave. id is one number per panel member, in order of first interview; the member codes of the panel are not kept. "Do not know" and "do not remember" are left out. Yes and no are given as 1 and 0; every other answer is as coded in the file, where 1 is often the strongest agreement. B5F is not used: a follow-up question of waves 4 and 5 shows that its wording was not the one in the codebook. Not built: the activity diary, household members, employment, the single questions, and the candidate choice experiment of wave 4 (listed for the conjoint collection). Postcode, municipality and region are left out.
# Item text: shipped for the lists of activities, memberships, services, housework, childcare and parties and the questions on the pandemic; the codebook also has the wording of the items taken from published surveys and scales (European Social Survey, International Social Survey Programme, BFI-10, Ambivalent Sexism Inventory, populist attitudes, Bem Sex Role Inventory), held
# PII: member codes of the survey panel (replaced), postcode and municipality (left out); no names, e-mail or addresses. Free-typed answers are not used.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ferrin_2025_genpol")
FILES = {
    'genpol.dta': ('https://zenodo.org/api/records/16754080/files/genpol.%20individual%20data.%205waves.%20FINAL.dta/content',
        '8f8b65c79bb55db62d8c91ba027055d6383e5fce6d6fd4e384cb394023fe458c'),
}

# table: (items, lowest and highest answer; None = yes or no, given as 1 and 0)
BLOCKS = {
    'interest': (['A1B_1', 'A1B_2', 'A1B_3', 'A1B_4', 'A1B_5'], (1, 4)),
    'efficacy': (['A2', 'A3', 'A4', 'A5'], (1, 5)),
    'participation': (['A6A', 'A6B', 'A6C', 'A6D', 'A6E', 'A6F', 'A6G', 'A6H'], None),
    'local_participation': (['A6_2A', 'A6_2B', 'A6_2C', 'A6_2D', 'A6_2E', 'A6_2G'], None),
    'membership': (['A6_3_1A', 'A6_3_1B', 'A6_3_1C', 'A6_3_1D', 'A6_3_1E', 'A6_3_1F', 'A6_3_1G', 'A6_3_1H', 'A6_3_1I', 'A6_3_1J', 'A6_3_1K', 'A6_3_1L', 'A6_3_1M', 'A6_3_1N', 'A6_3_1O', 'A6_3_1P'], None),
    'gender_roles': (['B1A_1', 'B1A_2', 'B1A_3', 'B1A_4', 'B1A_9', 'B1B_5', 'B1B_6', 'B1B_7', 'B1B_8', 'B1B_11'], (1, 4)),
    'women_politics': (['B5B', 'B5D', 'B5E'], (1, 4)),
    'trust': (['B7_1', 'B7_2', 'B7_3', 'B7_4', 'B7_5', 'B7_6', 'B7_7', 'B7_8', 'B7_9'], (0, 10)),
    'policy_attitudes': (['B9_1', 'B9_2', 'B9_3', 'B9_4', 'B10_1', 'B10_2'], (1, 5)),
    'values': (['G7_1', 'G7_2', 'G7_3'], (1, 6)),
    'mood': (['G4A', 'G4B', 'G4C', 'G4D', 'G4E', 'G4F', 'G4G', 'G4H', 'G4I'], (1, 5)),
    'satisfaction': (['H1A', 'H1B', 'H1C', 'H1D', 'H1E', 'H1F'], (0, 10)),
    'housework_couple': (['F4A', 'F4B', 'F4C', 'F4D', 'F4E', 'F4F'], (1, 5)),
    'housework_household': (['F5A', 'F5B', 'F5C', 'F5D', 'F5E', 'F5F'], (1, 5)),
    'childcare': (['F7A', 'F7B', 'F7C', 'F7D', 'F7E'], (1, 5)),
    'work_family_conflict': (['F13A', 'F13B', 'F13C', 'F13D'], (1, 6)),
    'covid_change': (['G5A', 'G5B', 'G5C'], (1, 5)),
    'service_use': (['F12_1', 'F12_2', 'F12_3', 'F12_4', 'F12_5', 'F12_6', 'F12_7', 'F12_8', 'F12_9'], None),
    'gender_traits': (['G6A', 'G6B', 'G6C', 'G6D', 'G6E'], (1, 7)),
    'campaign_media': (['A13_1', 'A13_2', 'A13_3', 'A13_4'], (1, 6)),
    'campaign_activities': (['A14_1', 'A14_2', 'A14_3', 'A14_4', 'A14_5', 'A14_6', 'A14_7', 'A14_8', 'A14_9'], None),
    'party_vote_propensity': (['B6_1', 'B6_2', 'B6_3', 'B6_4', 'B6_5', 'B6_6', 'B6_7', 'B6_8', 'B6_9', 'B6_10', 'B6_11', 'B6_12', 'B6_13', 'B6_14', 'B6_15', 'B6_16', 'B6_17', 'B6_18', 'B6_19', 'B6_20', 'B6_21', 'B6_22', 'B6_23', 'B6_24', 'B6_25', 'B6_26', 'B6_27', 'B6_28', 'B6_29', 'B6_30', 'B6_31', 'B6_32', 'B6_33', 'B6_34', 'B6_35', 'B6_36'], (0, 10)),
    'bfi10': (['G9_1', 'G9_2', 'G9_3', 'G9_4', 'G9_5', 'G9_6', 'G9_7', 'G9_8', 'G9_9', 'G9_10'], (1, 5)),
    'populism': (['B11_1', 'B11_2', 'B11_3', 'B11_4', 'B11_5', 'B11_6'], (1, 5)),
    'sexism': (['K1_1', 'K1_2', 'K1_3', 'K1_4', 'K1_5', 'K1_6', 'K1_7', 'K1_8'], (1, 5)),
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
    d = pd.read_stata(raw("genpol.dta"), convert_categoricals=False)
    assert len(d) == 16272 and not d.duplicated(["CodPanelista", "wave"]).any()
    d = d.sort_values("caseID")
    d["id"] = pd.factorize(d["CodPanelista"])[0] + 1
    assert d["id"].nunique() == 6977
    d["wave"] = d["wave"].astype(int)
    d["cov_age"] = d["J2"].astype(int)
    d["cov_gender"] = d["J3"].map({1: "male", 2: "female"})
    d["cov_education"] = d["EDUCATION"].map({1: "primary", 2: "secondary", 3: "university"})
    d["cov_work_status"] = d["LABORAL"].map({1: "working", 2: "retired or on a pension", 3: "unemployed, has worked", 4: "unemployed, looking for first job", 5: "student", 6: "unpaid work at home"})
    covs = ["wave", "cov_age", "cov_gender", "cov_education", "cov_work_status"]
    for name, (items, ends) in BLOCKS.items():
        x = d[["id"] + covs + items].copy()
        if ends is None:
            x[items] = x[items].apply(lambda s: s.map({1: 1, 2: 0}))
            ends = (0, 1)
        write("ferrin_2025_genpol_" + name, x, items, list(range(ends[0], ends[1] + 1)), covs)


if __name__ == "__main__":
    main()
