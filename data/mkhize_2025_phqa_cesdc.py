#!/usr/bin/env python3
# Source: https://doi.org/10.25375/uct.30529310
# DOI: 10.25375/uct.30529310 (data)
#   Mkhize M, Sorsdahl K, Van Der Westhuizen C (2025). Investigating the psychometric properties of the PHQ-A and CES-DC
#   among young adolescents in South Africa [Data set]. ZivaHub, University of Cape Town.
# License: CC BY 4.0 (DataCite record; the figshare API returns an empty licence field)
# Data: 500 pupils aged 10-14 from 10 South African schools, 2022, English survey.
#   mkhize_2025_phqa -- PHQ-A, 9 items, 0-3.  mkhize_2025_cesdc -- CES-DC, 20 items, 0 not at all to 3 a lot, as answered;
#     items 4, 8, 12 and 16 are positively worded in the CES-DC and are not reversed.
# Not shipped: the MINI-KID interview answers, which exist for a subset of about 60 to 123 pupils.
# Covariates: age, gender, grade, and home language yes/no flags. PII: none.
# Item text: the file has no wording.
# Screens: no row is removed; 103 of 500 PHQ-A rows repeat another over only 9 items.
import io
import sys
from pathlib import Path

import pandas as pd
import pyreadstat
import tempfile
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://ndownloader.figshare.com/files/59285204"
N_ROWS = 500
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "mkhize_2025_phqa": rng("phqa_", 1, 9, "_e"),
    "mkhize_2025_cesdc": rng("cesdc_", 1, 20, "_e"),
}
PERMITTED = {
    "mkhize_2025_phqa": range(0, 4),
    "mkhize_2025_cesdc": range(0, 4),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Age_cont': 'cov_age',
 'gender_e': 'cov_gender',
 'Grade_cont': 'cov_grade',
 'homelang_e_eng': 'cov_home_english',
 'homelang_e_xh': 'cov_home_xhosa',
 'homelang_e_af': 'cov_home_afrikaans'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'record_id': 'study number; the row number is used',
 'survey_language_preference': 'constant',
 'homelang_e_oth': 'other home language',
 'Living_*': 'household composition',
 'siblings_FS': 'household composition',
 'extended_family_FS': 'household composition',
 'Gender_MK': 'interview subset',
 'Age_MK': 'interview subset',
 'MINI_*': 'diagnostic interview, subset only'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(fetch(URL).getvalue())
        f.flush()
        d, meta = pyreadstat.read_sav(f.name)
    d["gender_e"] = d["gender_e"].map(meta.variable_value_labels["gender_e"])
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
