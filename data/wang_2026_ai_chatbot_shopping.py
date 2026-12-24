#!/usr/bin/env python3
# Source: https://zenodo.org/records/24690310
# DOI: 10.5281/zenodo.24690310 (data)
#   Wang, J., Md Al, A., Al Mamun, A., Golam, M., Sadia, A., & Bhuiyan, M. R. I. (2026). The Impact of AI Chatbots on
#   E-commerce Customer Satisfaction: A Study Integrating Stimulus-Organism-Response (S-O-R) Framework, TAM, Trust
#   Theory, and Technology Readiness [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24690310
# License: CC BY 4.0
# Data: 374 online shoppers in Bangladesh and China who had used AI chatbots (Wang et al. 2026, Zenodo).
#   wang_2026_chatbot_attributes -- AI chatbot attributes: responsiveness and accuracy, 4 items.
#   wang_2026_chatbot_ease_of_use -- Perceived ease of use of AI chatbots, 4 items.
#   wang_2026_chatbot_ai_literacy -- AI literacy, 4 items.
#   wang_2026_chatbot_trust -- Trust in AI, 4 items.
#   wang_2026_chatbot_usefulness -- Perceived usefulness of AI chatbots, 4 items.
#   wang_2026_chatbot_value -- Perceived value of AI chatbots, 4 items.
#   wang_2026_chatbot_tech_readiness -- Technology readiness, 4 items.
#   wang_2026_chatbot_satisfaction -- E-commerce customer satisfaction, 4 items.
# Repeated rows: 1 row gives the same varied answers as an earlier row on every item. The source does not explain it:
#   gender and two other background columns differ. Every row is kept, and cov_repeated_row is 1 on the later one
#   (irw#4142).
# Covariates: none; the file's five background columns are coded without a key. PII: none carried.
# Item text: not shipped; the file has no wording.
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
URL = "https://zenodo.org/records/24690310/files/Cleaned_dataset_CSV.csv?download=1"
N_ROWS = 374
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_FLAGGED = 1
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "wang_2026_chatbot_attributes": rng("AIC", 1, 4),
    "wang_2026_chatbot_ease_of_use": rng("PEOU", 1, 4),
    "wang_2026_chatbot_ai_literacy": rng("AIL", 1, 4),
    "wang_2026_chatbot_trust": rng("TAI", 1, 4),
    "wang_2026_chatbot_usefulness": rng("PUC", 1, 4),
    "wang_2026_chatbot_value": rng("PVAI", 1, 4),
    "wang_2026_chatbot_tech_readiness": rng("TRI", 1, 4),
    "wang_2026_chatbot_satisfaction": rng("ECS", 1, 4),
}
PERMITTED = {
    "wang_2026_chatbot_attributes": range(1, 6),
    "wang_2026_chatbot_ease_of_use": range(1, 6),
    "wang_2026_chatbot_ai_literacy": range(1, 6),
    "wang_2026_chatbot_trust": range(1, 6),
    "wang_2026_chatbot_usefulness": range(1, 6),
    "wang_2026_chatbot_value": range(1, 6),
    "wang_2026_chatbot_tech_readiness": range(1, 6),
    "wang_2026_chatbot_satisfaction": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'Gender': 'coded without a key',
 'Age': 'coded without a key',
 'Educational Level': 'coded without a key',
 'Fre_online_Shopping': 'coded without a key',
 'Experi_AIChatBot': 'coded without a key'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_csv(fetch(URL), sep=";", encoding="utf-8-sig")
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
    assert int(rep.sum()) == REPEATS_FLAGGED, int(rep.sum())
    d["cov_repeated_row"] = rep.astype(int)
    assert d["id"].is_unique
    d = d.rename(columns=COVS)
    covs = list(COVS.values()) + ["cov_repeated_row"]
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
