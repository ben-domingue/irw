#!/usr/bin/env python3
# Source: https://osf.io/4n7uh/
#   Li J (2026). De-identified dataset on professional identity, perceived value of English learning in the AI era,
#   self-efficacy, and English learning engagement [Data set]. OSF.
# License: CC BY 4.0
# Data: 325 first-year, non-English-major undergraduates at a university of traditional Chinese medicine in China. All 1-5,
#   strongly disagree to strongly agree.
#   li_2026_tcm_identity -- professional identity, 6 items. Over half the respondents give one answer to all six.
#   li_2026_tcm_english_value -- perceived value of English learning in the AI era, 5 items. PVEL5 is worded in reverse and is
#     not reversed; the authors left it out of their model.
#   li_2026_tcm_english_efficacy -- College English self-efficacy, 5 items.
#   li_2026_tcm_engagement -- engagement in learning English, 12 items: behavioural BE, cognitive CE, emotional EE, agentic AE.
# Covariates: gender, degree programme, CET-4 status, frequency of AI use, decoded from the codebook. PII: none.
# Item text: the file has no wording; the codebook points to a table of the paper.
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
URL = "https://osf.io/download/2gt4w/"
N_ROWS = 325
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "li_2026_tcm_identity": rng("PI", 1, 6),
    "li_2026_tcm_english_value": rng("PVEL", 1, 5),
    "li_2026_tcm_english_efficacy": rng("SE", 1, 5),
    "li_2026_tcm_engagement": rng("BE", 1, 3) + rng("CE", 1, 3) + rng("EE", 1, 3) + rng("AE", 1, 3),
}
PERMITTED = {
    "li_2026_tcm_identity": range(1, 6),
    "li_2026_tcm_english_value": range(1, 6),
    "li_2026_tcm_english_efficacy": range(1, 6),
    "li_2026_tcm_engagement": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Gender': 'cov_gender', 'Program': 'cov_program', 'CET4_status': 'cov_cet4', 'AI_use': 'cov_ai_use'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'Group': 'follows from Program'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL), sheet_name="Data").rename(columns={"ID": "id"})
    d["Gender"] = d["Gender"].map({1: "male", 2: "female"})
    d["Program"] = d["Program"].map({1: "Traditional Chinese Medicine", 2: "Acupuncture and Tuina", 3: "Chinese Materia Medica",
                                     4: "Clinical Integrative TCM-Western Medicine"})
    d["CET4_status"] = d["CET4_status"].map({1: "passed", 2: "attempted, not passed", 3: "not attempted"})
    d["AI_use"] = d["AI_use"].map({1: "almost never", 2: "occasionally", 3: "often", 4: "almost always"})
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
