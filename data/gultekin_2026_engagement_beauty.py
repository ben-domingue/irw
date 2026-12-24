#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.18428038
# DOI: 10.5281/zenodo.18428038 (data)
#   Gültekin MH (2026). Adaptation of the Engagement with Beauty Scale-Revised (EBS-R) into Turkish and analysis of its
#   psychometric properties [Data set]. Zenodo.
# License: CC BY 4.0
# Data: three separate Turkish adult samples, one per file; the 18 EBS-R items, 1-7, carry different names in each.
#   gultekin_2026_ebsr_efa (303 people), gultekin_2026_ebsr_cfa (343), gultekin_2026_ebsr_validity (160).
#   Sample 3 also has gultekin_2026_life_satisfaction (d1-5, 1-5), gultekin_2026_gratitude (min1-6, 1-7) and
#   gultekin_2026_social_desirability (sos1-13, coded 1/2 in the file, unlabelled).
# Filled-in values: the files hold SPSS series means in place of missing answers (columns labelled SMEAN). Every
#   fractional cell is dropped. min3r and min6r arrive already reversed by the author and are shipped as they are.
# Not shipped: the ten k items (personality), whose answers never go below 3 on a 1-7 scale in 160 people; the retest
#   file, which has totals only for 53 people beside student numbers.
# Covariates: age, and gender where labelled. PII: only in the retest file, which is not read. Item text: no wording.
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
URL = "https://zenodo.org/api/records/18428038/files/I.EBR_R%20AFA.sav/content"
N_ROWS = 806
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


URL_CFA = "https://zenodo.org/api/records/18428038/files/II.EBS_R_DFA.sav/content"
URL_VAL = "https://zenodo.org/api/records/18428038/files/IV.EBS_R_ewb_convergent_divergent.sav/content"
SEG = {"efa": 303, "cfa": 343, "val": 160}
EFA = [f"EWB{g}{i}_1" for g, i in zip("aaaabbbbccccccdddd", [1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20])]
CFA = [f"{g}{i}" for g, k in (("n", 4), ("a", 4), ("m", 6), ("i", 4)) for i in range(1, k + 1)]
BLOCKS = {
    "gultekin_2026_ebsr_efa": EFA,
    "gultekin_2026_ebsr_cfa": CFA,
    "gultekin_2026_ebsr_validity": rng("V", 1, 18, "_1"),
    "gultekin_2026_life_satisfaction": rng("d", 1, 5, "_1"),
    "gultekin_2026_gratitude": ["min1_1", "min2_1", "min3r_1", "min4_1", "min5_1", "min6r_1"],
    "gultekin_2026_social_desirability": rng("sos", 1, 13, "_1"),
}
PERMITTED = {
    "gultekin_2026_ebsr_efa": range(1, 8),
    "gultekin_2026_ebsr_cfa": range(1, 8),
    "gultekin_2026_ebsr_validity": range(1, 8),
    "gultekin_2026_life_satisfaction": range(1, 6),
    "gultekin_2026_gratitude": range(1, 8),
    "gultekin_2026_social_desirability": range(1, 3),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {'gultekin_2026_ebsr_cfa': 2,
 'gultekin_2026_ebsr_efa': 15,
 'gultekin_2026_ebsr_validity': 28,
 'gultekin_2026_gratitude': 8,
 'gultekin_2026_life_satisfaction': 48,
 'gultekin_2026_social_desirability': 31}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'age': 'cov_age', 'gender': 'cov_gender'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'k*': 'personality items with no answer below 3 on a 1-7 scale',
 'EWBtop': 'scale total',
 'doyum_top': 'scale total',
 'disadön_top': 'scale total',
 'denacik_top': 'scale total',
 'minnettar_top': 'scale total',
 'sosbeg_top': 'scale total',
 'ekodurum': 'income, education or interest rating without labels',
 'sanatailgi': 'income, education or interest rating without labels',
 'eko': 'income, education or interest rating without labels',
 'eğtm': 'income, education or interest rating without labels',
 'sanat': 'income, education or interest rating without labels',
 'felse': 'income, education or interest rating without labels',
 'soseko': 'income, education or interest rating without labels',
 'EğitimDurumu': 'education',
 'Geliriniz': 'income',
 'Sanatlailgidüzeyiniznedir': 'interest in art',
 'cinsiyet': 'gender codes unlabelled in the first file'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    parts = []
    for seg, url in (("efa", URL), ("cfa", URL_CFA), ("val", URL_VAL)):
        with tempfile.NamedTemporaryFile(suffix=".sav") as f:
            f.write(fetch(url).getvalue())
            f.flush()
            s, _ = pyreadstat.read_sav(f.name)
        assert len(s) == SEG[seg], (seg, len(s))
        if seg == "cfa":
            s["gender"] = s["Cinsiyet"].map({"1- Kadın": "female", "2- Erkek": "male"})
        if seg == "val":
            s["gender"] = s["cins"].map({0: "male", 1: "female"})
        s = s.rename(columns={"yas": "age", "Yaş": "age", "yaş": "age"}).drop(columns=["Cinsiyet", "cins"], errors="ignore")
        parts.append(s)
    d = pd.concat(parts, ignore_index=True)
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
