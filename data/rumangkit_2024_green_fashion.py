#!/usr/bin/env python3
# Source: https://zenodo.org/records/14039223
# DOI: 10.5281/zenodo.14039223 (data)
#   Rumangkit, S. (2024). Dataset Leveraging Social Media Marketing to Enhance Purchase Intention: The Role of
#   Parasocial Interaction and Brand Equity in Green Fashion [Data set]. Zenodo. https://doi.org/10.5281/zenodo.14039223
# License: CC BY 4.0
# Data: 113 Indonesian social-media users interested in green fashion (Rumangkit 2024, Zenodo).
#   rumangkit_2024_fashion_smm -- Social media marketing of green fashion, 10 items.
#   rumangkit_2024_fashion_parasocial -- Parasocial interaction with green fashion influencers, 4 items.
#   rumangkit_2024_fashion_brand_equity -- Brand equity of green fashion brands, 4 items.
#   rumangkit_2024_fashion_purchase -- Purchase intention for green fashion, 4 items.
# The recap sheet heads the four parasocial questions (feeling at ease with, relating to and resembling an influencer)
#   Brand Equity and the four brand questions Parasocial Interaction. The tables follow the wording, so the item codes
#   PSI and BEQ are assigned here and differ from the recap's.
# Covariates: gender, age band. PII: none carried.
# Item text: not shipped; the file's headers carry the Indonesian wording.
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
URL = "https://zenodo.org/records/14039223/files/24_Open%20Data_ICCED_2024.xlsx?download=1"
N_ROWS = 113
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "rumangkit_2024_fashion_smm": rng("SMM", 1, 10),
    "rumangkit_2024_fashion_parasocial": rng("PSI", 1, 4),
    "rumangkit_2024_fashion_brand_equity": rng("BEQ", 1, 4),
    "rumangkit_2024_fashion_purchase": rng("PUR", 1, 4),
}
PERMITTED = {
    "rumangkit_2024_fashion_smm": range(1, 6),
    "rumangkit_2024_fashion_parasocial": range(1, 6),
    "rumangkit_2024_fashion_brand_equity": range(1, 6),
    "rumangkit_2024_fashion_purchase": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'gender': 'cov_gender', 'age': 'cov_age'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'time': 'timestamp',
 'domicile': 'place of residence',
 'occupation': 'not needed',
 'budget': 'spending',
 'media': 'multiple response',
 'interested': 'screening, all yes'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL), sheet_name="Raw")
    names = ["time", "gender", "age", "domicile", "occupation", "budget", "media", "interested"]
    d = d.set_axis(names + rng("SMM", 1, 10) + rng("PSI", 1, 4) + rng("BEQ", 1, 4) + rng("PUR", 1, 4), axis=1)
    d["gender"] = d["gender"].map({"Laki-Laki": "male", "Perempuan": "female"})
    d["age"] = d["age"].str.replace("Tahun", "years")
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
        kept = [c for c in covs if t[c].notna().any()]  # a covariate may be empty in one sample of several
        t = t[["id", "item", "resp"] + kept + ITEMCOVS].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
