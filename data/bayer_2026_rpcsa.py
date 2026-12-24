#!/usr/bin/env python3
# Source: https://zenodo.org/records/19593830 (main survey) and https://zenodo.org/records/20411973 (pilot survey)
# DOI: 10.5281/zenodo.19593830 (data, main survey); 10.5281/zenodo.20411973 (data, pilot survey)
#   Bayer L, Cigelski M, Eilfgang J, Mensing F, Puelschen S (2026). Datensatz der Haupterhebung im Projekt RPSKM /
#   Dataset of the main questionnaire survey in the project RPCSA [Data set]. Zenodo.
#   Bayer L, Cigelski M, Eilfgang J, Mensing F, Puelschen S (2026). Datensatz der Pilotierungserhebung im Projekt
#   RPSKM / Dataset of the pilot questionnaire survey in the project RPCSA [Data set]. Zenodo.
#   (Europa-Universitaet Flensburg, junior research group "Becoming a reference person in schools for handling
#   cases of child sexual abuse".)
# License: CC BY 4.0 (both Zenodo records)
# Data: RPSKM_mainsurvey_completed.csv (608 professionals: teachers, school social workers, counsellors, police and
#   others) and RPSKM_Pilot_completed.csv (697 adults), German online questionnaires; the "completed" files, not
#   the "_all" files, which add break-offs. The two codebooks (EN_Codebook.pdf in each record) give identical
#   response formats for the instruments both surveys used, so those ship as ONE table with cov_study
#   (same-instrument rule); `id` is the row index over the stacked files (main 1-608, pilot 609-1305).
#   Both surveys:
#     bayer_2026_ghq12 -- GHQ_01-12, 1 = not at all to 4 = almost every day.
#     bayer_2026_cecsa -- CE_01-23, cognitions and emotions about child sexual abuse (Gewehr et al. 2025), 1-4.
#     bayer_2026_kusiv3 -- KUSIV_01-03, interpersonal trust (Beierlein et al. 2014), 1-4. The pilot file names
#       these KUSIV_1-3; renamed to the main file's names.
#     bayer_2026_csams -- CSAMS_01-19, Child Sexual Abuse Myth Scale, German version (Bayer et al. 2025), 1-4.
#     bayer_2026_values_importance, bayer_2026_values_consistency -- 19 values, each rated for importance
#       (.._01) and for how consistently the respondent lives by it (.._02), 1-6. The main file names the
#       columns Vevl_NN_0k and the pilot file WewL_NN_0k; the main file's names are used.
#   Main survey only:
#     bayer_2026_etras_main -- ETRAS_01-23, adapted Teacher Reporting Attitude Scale for CSA, 1-4.
#     bayer_2026_police_trust_main -- TSiPo_11-27: trust in the police (after Berthelot et al. 2018, items 11-18)
#       and nine added statements on police, prosecution and courts in child sexual abuse cases, 1-4.
#     bayer_2026_csase -- CSASE_01-09, teachers' self-efficacy for addressing CSA (Mensing et al. 2024), 1-4.
#   Pilot survey only (different item sets from the main survey, so separate tables and distinct item names):
#     bayer_2026_etras_pilot -- the 50-statement ETRAS item pool, shipped as ETRASP_01-50.
#     bayer_2026_police_trust_pilot -- TSiPo_11-21 of the pilot (six Berthelot statements and five added ones),
#       shipped as TSiPoP_11-21.
#   -99 is the files' missing code and is dropped. Responses ship as stored.
# Covariates: study (main / pilot), age in years, gender (1 male, 2 female, 3 other per the codebooks).
# Not carried: education, occupation and school questions, collaboration ratings, the personal-victimisation and
#   professional-experience questions (PD_13, PD_14), resource checklists (Res_*), police-contact questions
#   (TSiPo_04-10), v_375 (not in the codebook), and every open-answer column (*_t).
# Screens: 0 rows give one answer to every item they answered; 0 repeated answer rows over all item columns.
# PII: no names, emails or locations in the "completed" files. Open-answer columns (occupation, gender
#   self-description, police-contact descriptions; 14 text columns examined) are short free text and are not carried.
# Item text: not shipped -- the data files carry codes only. The codebooks give wording only for the added
#   police-trust statements; the rest are named instruments described in the cited articles.
import io
import json
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "irw-pipeline/1.0"}
URL_MAIN = "https://zenodo.org/api/records/19593830/files/RPSKM_mainsurvey_completed.csv/content"
URL_PILOT = "https://zenodo.org/api/records/20411973/files/RPSKM_Pilot_completed.csv/content"
N_ROWS = 1305
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "bayer_2026_"
R = lambda pre, n, a=1: [f"{pre}_{i:02d}" for i in range(a, n + 1)]  # noqa: E731
BLOCKS = {P + "ghq12": R("GHQ", 12), P + "cecsa": R("CE", 23), P + "kusiv3": R("KUSIV", 3),
          P + "csams": R("CSAMS", 19),
          P + "values_importance": [f"Vevl_{i:02d}_01" for i in range(1, 20)],
          P + "values_consistency": [f"Vevl_{i:02d}_02" for i in range(1, 20)],
          P + "etras_main": R("ETRAS", 23), P + "police_trust_main": R("TSiPo", 27, 11), P + "csase": R("CSASE", 9),
          P + "etras_pilot": R("ETRASP", 50), P + "police_trust_pilot": R("TSiPoP", 21, 11)}
PERMITTED = {k: ([1, 2, 3, 4, 5, 6] if "values" in k else [1, 2, 3, 4]) for k in BLOCKS}
RECODE = {}
COVS = {"study": ("cov_study", None), "PD_01": ("cov_age", None),
        "PD_02": ("cov_gender", {1: "male", 2: "female", 3: "other"})}
DERIVED = {}
NOT_CARRIED = {}


def load():
    m = pd.read_csv(io.BytesIO(get(URL_MAIN)), sep=";")
    p = pd.read_csv(io.BytesIO(get(URL_PILOT)), sep=";")
    assert (len(m), len(p)) == (608, 697), (len(m), len(p))
    ren = {f"KUSIV_{i}": f"KUSIV_{i:02d}" for i in (1, 2, 3)}
    ren.update({c: c.replace("WewL", "Vevl") for c in p.columns if c.startswith("WewL")})
    ren.update({c: c.replace("ETRAS", "ETRASP") for c in p.columns if c.startswith("ETRAS")})
    ren.update({f"TSiPo_{i}": f"TSiPoP_{i}" for i in range(11, 22)})
    p = p.rename(columns=ren)
    items = [c for v in BLOCKS.values() for c in v]
    keep = ["PD_01", "PD_02"]
    for nm, x in (("main", m), ("pilot", p)):
        for c in x.columns:
            if c not in items and c not in keep:
                NOT_CARRIED[c] = f"{nm} file: background, checklist, contact question or open answer"
    m = m[[c for c in m.columns if c in items or c in keep]].assign(study="main")
    p = p[[c for c in p.columns if c in items or c in keep]].assign(study="pilot")
    d = pd.concat([m, p], ignore_index=True)
    assert set(items) <= set(d.columns), set(items) - set(d.columns)
    num = d[items + keep].apply(pd.to_numeric, errors="raise")
    d[items + keep] = num.mask(num == -99)
    return d.copy()




WAVE_COL = None


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    # whole-row duplicates over the item columns; every one was examined (see header)
    dups = int(num.duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("repeated answer rows", dups)
    straight = int((num.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any(), "missing ids"
        assert not d.duplicated([ID_COL] + ([WAVE_COL] if WAVE_COL else [])).any(), "duplicate ids"
        d["id"] = d[ID_COL].astype(int)
    else:
        d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        if mapping is None:
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(mapping)
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
        covs.append(cov)
    if WAVE_COL:
        d["wave"] = d[WAVE_COL].astype(int)
        covs = ["wave"] + covs
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, WAVE_COL, "id", "wave"} | set(covs) | set(DERIVED)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert len(items) >= 3, (name, "fewer than three items")
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        if name in RECODE:
            t["resp"] = t["resp"].map(RECODE[name])
            assert t["resp"].notna().all(), (name, "unmapped response")
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
