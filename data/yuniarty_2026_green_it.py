#!/usr/bin/env python3
# Source: https://zenodo.org/records/22095226
# DOI: 10.5281/zenodo.22095226 (data)
#   Yuniarty, Y. (2026). Data for Green IT Ambidexterity and Dynamic Capability for Green Innovation Performance: The
#   Moderating Role of Effectuation in Indonesian Creative-Industry SMEs [Data set]. Zenodo. (No article located.)
# License: CC BY 4.0 (Zenodo record)
# Data: DataCSV.csv, 176 Indonesian creative-industry SME respondents x 40 items on 1-5 (anchors not given), no
#   covariates. Eleven blocks, one table each, named from the column prefixes and the record title: green IT
#   exploitation (GITE) and exploration (GITX); dynamic capability sensing (DC-S), seizing (DC-Z) and reconfiguring
#   (DC-R); effectuation experimentation (EF-E), affordable loss (EF-A), flexibility (EF-F) and pre-commitment (EF-P),
#   Chandler et al. (2011)'s four dimensions; green product (GPI) and process (GPC) innovation performance.
# Covariates: none in the file.
# Screens: 0 straightliners; 1 repeated answer row (rows 24 and 26 give the same 40 answers).
# PII: none.
# Item text: not shipped -- the deposit holds codes only.
import io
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
URL = "https://zenodo.org/api/records/22095226/files/DataCSV.csv/content"
N_ROWS = 176
EXPECTED_DUP_ROWS = 1
EXPECTED_STRAIGHTLINERS = 0
ID_COL = None
P = "yuniarty_2026_"
PARTS = [("GITE", "git_exploitation", 4), ("GITX", "git_exploration", 4), ("DC-S", "dc_sensing", 4),
         ("DC-Z", "dc_seizing", 4), ("DC-R", "dc_reconfiguring", 4), ("EF-E", "eff_experimentation", 3),
         ("EF-A", "eff_affordable_loss", 3), ("EF-F", "eff_flexibility", 3), ("EF-P", "eff_precommitment", 3),
         ("GPI", "green_product_innov", 4), ("GPC", "green_process_innov", 4)]
BLOCKS = {P + name: [f"{p}{i}" for i in range(1, n + 1)] for p, name, n in PARTS}
PERMITTED = {k: [1, 2, 3, 4, 5] for k in BLOCKS}
RECODE = {}
COVS = {}
DERIVED = {}
NOT_CARRIED = {}


def load():
    return pd.read_csv(io.BytesIO(get(URL)), sep=";")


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
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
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
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs) | set(DERIVED)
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
