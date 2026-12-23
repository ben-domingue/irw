#!/usr/bin/env python3
# Source: https://rdr.ucl.ac.uk/articles/dataset/_/14743347
# DOI: 10.5522/04/14743347 (data)
#   Hollis H (2021). Fiction and Nonfiction print exposure, Narrative Transportation, Critical Thinking Disposition,
#   and Epistemological Orientation, questionnaire responses [Data set]. University College London.
#   Pre-registration: osf.io/97pmj. (PhD research, "The influence of reading fiction upon critical thinking".)
# License: CC BY-NC 4.0 (UCL Research Data Repository record)
# Data: RawData.csv, 335 adults, item-level answers; RawData_ReadMe.txt names every block. Four tables:
#   author_recognition -- ART001-ART200, the Author Recognition Test list of Mar & Rain (2015), 1 = name ticked.
#     The list mixes fiction authors, non-fiction authors and foils and the file does not say which is which; six
#     columns were ticked by nobody.
#   narrative_transport -- NT1-NT4 and RCNT1-RCNT2, the fantasy items of the Interpersonal Reactivity Index, 1-5.
#     The two RCNT items are the reverse-keyed ones and are stored as answered (they correlate negatively with
#     the NT items, r -.18 to -.48).
#   critical_thinking_disp -- CO1-CO7 critical openness and RS1-RS4 reflective scepticism (Critical Thinking
#     Disposition Scale, Sosu 2013), 1-5.
#   epistemic_orientation -- Abs1-6, Mul1-6, Eval1-7: absolutism, multiplism, evaluativism (McGinnis 2016), 1-6.
#   `item` is the source column name.
# Covariates: age, gender (0 female, 1 male, 2 not specified, 3 non-binary), education (ReadMe labels).
# Screens: 0 straightliners over all 230 columns; 0 repeated answer rows.
# PII: none; 0 text columns (239 numeric columns).
# Item text: not shipped -- codes only; four named third-party instruments (IRI, ART, CTDS, the McGinnis inventory).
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
URL = "https://ndownloader.figshare.com/files/28325517"
N_ROWS = 335
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "hollis_2021_"
EO = ["Abs1", "Eval1", "Abs2", "Eval2", "Mul1", "Abs3", "Eval3", "Abs4", "Eval4", "Mul2", "Eval5", "Mul3", "Abs5",
      "Eval6", "Mul4", "Mul5", "Eval7", "Mul6", "Abs6"]
BLOCKS = {P + "author_recognition": [f"ART{i:03d}" for i in range(1, 201)],
          P + "narrative_transport": ["NT1", "RCNT1", "RCNT2", "NT2", "NT3", "NT4"],
          P + "critical_thinking_disp": [f"CO{i}" for i in range(1, 8)] + [f"RS{i}" for i in range(1, 5)],
          P + "epistemic_orientation": EO}
PERMITTED = {P + "author_recognition": [0, 1], P + "narrative_transport": [1, 2, 3, 4, 5],
             P + "critical_thinking_disp": [1, 2, 3, 4, 5], P + "epistemic_orientation": [1, 2, 3, 4, 5, 6]}
RECODE = {}
COVS = {"Age": ("cov_age", None),
        "Gen": ("cov_gender", {0: "female", 1: "male", 2: "not_specified", 3: "non_binary"}),
        "Edu": ("cov_education", {1: "gcse_or_vocational", 2: "a_level", 3: "bachelor", 4: "master", 5: "doctoral"})}
DERIVED = {}
NOT_CARRIED = {}


def load():
    return pd.read_csv(io.BytesIO(get(URL)))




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
