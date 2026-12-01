#!/usr/bin/env python3
# Source: https://osf.io/ezbv2/
# DOI: none for the deposit (OSF project ezbv2)
#   Rebolledo-Aburto G, Severino-Gonzalez P, Dote-Pardo J, Saavedra-Espinosa P, Jara-Moraga M, Munoz-Romero B,
#   Espinosa-Jaramillo MT (2026). Corporate Social Responsibility and Purchase Intention in the Fashion Industry:
#   Dataset and Materials (Chilean University Consumers). OSF.
# License: CC BY 4.0 (OSF licence object 563c1cf88c5e4a3877f9e96a, and the project description)
# Data: data_numeric.csv, 455 Chilean university students, 26 items, six-point agreement scale 1-6 (codebook:
#   1 muy en desacuerdo .. 6 muy de acuerdo; forced response, no missing). Codebook_CSR_Fashion.xlsx gives every
#   code's Spanish wording, English wording, construct and dimension: CSR perception (economic REC, legal RLE,
#   ethical RET, philanthropic RFI; four items each), purchase preference (PPC1-5), purchase intention (IPC1-5).
#   One table per construct; the four CSR dimensions stay together as the codebook's single construct.
# Covariates: none in the file.
# Screens: no timestamp column. 24 whole-row duplicates: 22 straightliners and pairs differing from straight by a
#   block (e.g. 5 on every CSR item, 4 on every purchase item), scattered through the file; kept, pinned.
# PII: none.
# Item text: not shipped this batch -- the codebook carries Spanish and English wording for every item.
import io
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
URL = "https://osf.io/download/6a78aa1aa95344bc3a76cd4f/"
N_ROWS = 455
EXPECTED_DUP_ROWS = 24
ID_COL = "ID"
BLOCKS = {
    "rebolledo_2026_csr_perception": [f"{p}{i}" for p in ("REC", "RLE", "RET", "RFI") for i in range(1, 5)],
    "rebolledo_2026_purchase_preference": [f"PPC{i}" for i in range(1, 6)],
    "rebolledo_2026_purchase_intention": [f"IPC{i}" for i in range(1, 6)],
}
RANGES = {k: (1, 6) for k in BLOCKS}
COVS = {}
COV_FUNCS = {}
NOT_CARRIED = {}


def load(content):
    d = pd.read_csv(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    return d



def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load(get(URL))
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicate submissions, over the substantive columns (items + covariate sources)
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = list(COVS.values())
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
