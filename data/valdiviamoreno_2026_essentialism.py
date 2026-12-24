#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.25213726
# DOI: 10.5281/zenodo.25213726 (data)
#   Valdivia-Moreno C, Waniak M, Nook E (2026). Investigating essentialist beliefs about body states, emotions, and
#   cognitive states across development [Data set]. Zenodo.
# License: CC BY 4.0
# Data: valdiviamoreno_2026_essentialism -- 193 people aged 7 to 25 rate 15 states (body states, emotions, cognitive states)
#   on 8 essentialist beliefs, 120 items, slider 1-100. Item names are the source's state-belief pairs; five states change
#   word form on the infancy question (daydream-infancy, daydreaming-bodysig). itemcov_belief and itemcov_state give the two
#   parts, with the word form made the same.
# Covariates: age in whole years (the source gives decimals), gender identity, joined on public_id. PII: none; US state,
#   income, race and household answers are not carried.
# Item text: the file has no wording.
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
URL = "https://zenodo.org/api/records/25213726/files/processed_essentialism_publicids.csv/content"
N_ROWS = 193
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


URL_DEMO = "https://zenodo.org/api/records/25213726/files/processed_demographics.csv/content"
BELIEFS = ["bodysig", "brainsig", "facial", "immutability", "infancy", "informativeness", "temporal", "universality"]
FORMS = {"daydream": "daydreaming", "decide": "deciding", "plan": "planning", "remember": "remembering", "think": "thinking"}
STATES = ["afraid", "angry", "awake", "cold", "daydreaming", "deciding", "excited", "happy", "hungry", "planning",
          "remembering", "sad", "sleepy", "thinking", "thirsty"]
INFANCY = {v: k for k, v in FORMS.items()}
ITEMS = [f"{INFANCY.get(s, s) if b == 'infancy' else s}-{b}" for s in STATES for b in BELIEFS]
BLOCKS = {
    "valdiviamoreno_2026_essentialism": ITEMS,
}
PERMITTED = {
    "valdiviamoreno_2026_essentialism": range(1, 101),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = ['itemcov_belief', 'itemcov_state']
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'age_exact': 'cov_age', 'gender_identity': 'cov_gender'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'public_id': 'public study number; the row number is used'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_csv(fetch(URL), index_col=0)
    demo = pd.read_csv(fetch(URL_DEMO))[["public_id", "age_exact", "gender_identity"]]
    assert d["public_id"].is_unique and demo["public_id"].is_unique
    d = d.merge(demo, on="public_id", how="left", validate="1:1")
    d["age_exact"] = d["age_exact"].floordiv(1).astype("Int64")
    d["gender_identity"] = d["gender_identity"].replace({"__other": "other"})
    return d


def explained(col):
    return any(col == k or (k.endswith("*") and col.startswith(k[:-1])) for k in NOT_CARRIED)


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    left = [c for c in d.columns if c not in items_all and c not in COVS and c != "id" and not explained(c)]
    assert not left, ("source columns neither shipped nor explained", left)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    d[items_all] = d[items_all].apply(pd.to_numeric, errors="raise")
    if "id" not in d.columns:
        d["id"] = range(1, len(d) + 1)
    rep = d.duplicated(items_all) & (d[items_all].nunique(axis=1) >= MIN_DISTINCT)
    if REPEATS_DROPPED is not None:
        assert int(rep.sum()) == REPEATS_DROPPED, int(rep.sum())
        d = d[~rep].copy()
    d = d.rename(columns=COVS)
    covs = list(COVS.values())
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and len(items) >= 3, name
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        bad = ~t["resp"].isin(perm)
        assert int(bad.sum()) == CELLS_DROPPED.get(name, 0), (name, int(bad.sum()), sorted(t.resp[bad].unique())[:9])
        t = t[~bad].copy()
        t["resp"] = t["resp"].astype(int)
        t["itemcov_belief"] = t["item"].str.rsplit("-", n=1).str[1]
        t["itemcov_state"] = t["item"].str.rsplit("-", n=1).str[0].replace(FORMS)
        kept = [c for c in covs if t[c].notna().any()]  # a covariate may be empty in one sample of several
        t = t[["id", "item", "resp"] + kept + ITEMCOVS].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
