#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/769sj5bzxx
# DOI: 10.17632/769sj5bzxx (data)
#   de Oliveira Moraes R (2026). Acceptance of Generative Artificial Intelligence Technologies Among Office
#   Employees [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley record)
# Data: Dados.xlsx, 144 office employees (Obs runs to 174: the depositor's screening). Codes only, no codebook;
#   every response is within 1-5. Seven blocks named by their Portuguese prefixes: Facil(idade de uso) = ease of
#   use, Util(idade) = usefulness, Atit(ude), Intenc(ao) = intention, Calid(ade) = quality, NormSub(jetiva) =
#   subjective norm, Conf(ianca) = trust. The record says the data feed the article's structural equation model.
# Covariates: none in the file.
# Screens: no timestamp column. 3 whole-row duplicates, all straightliners (one value on every item); kept, pinned.
# PII: none.
# Item text: not shipped -- codes only in the deposit.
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
URL = "https://data.mendeley.com/public-files/datasets/769sj5bzxx/files/6f9c652c-2983-4680-badc-ed5eecd29f18/file_downloaded"
N_ROWS = 144
EXPECTED_DUP_ROWS = 3
ID_COL = "Obs"
PREF = {"Facil": "ease_of_use", "Util": "usefulness", "Actit": "attitude", "Intenc": "intention",
        "Calid": "quality", "NormSub": "subjective_norm", "Conf": "trust"}
SIZES = {"Facil": 5, "Util": 4, "Actit": 4, "Intenc": 5, "Calid": 3, "NormSub": 4, "Conf": 4}
BLOCKS = {f"moraes_2026_genai_{v}": [f"{k}_{i}" for i in range(1, SIZES[k] + 1)] for k, v in PREF.items()}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {}
COV_FUNCS = {}
NOT_CARRIED = {}


def load(content):
    d = pd.read_excel(io.BytesIO(content))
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
