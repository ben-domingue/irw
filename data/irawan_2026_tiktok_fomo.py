#!/usr/bin/env python3
# Source: https://zenodo.org/records/21482584
# DOI: 10.5281/zenodo.21482584 (data)
#   Irawan, A. P., Goenawan, J. S., & Nurcahyo, R. (2026). TikTok Recommendation Algorithm and Interactivity: Driving
#   Gen Z Impulsive Buying Behavior Through FoMO [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21482584
# License: CC BY 4.0
# Data: 255 Generation Z buyers of fashion through TikTok live streams in Greater Jakarta, Indonesia (Irawan et al.
#   2026, Zenodo).
#   irawan_2026_tiktok_algorithm -- Perceived TikTok recommendation algorithm, 4 items.
#   irawan_2026_streamer_interactivity -- Interactivity of live-stream sellers, 4 items.
#   irawan_2026_shopping_fomo -- Fear of missing out on fashion purchases, 5 items.
#   irawan_2026_impulse_buying -- Impulsive buying during live streams, 3 items.
#   irawan_2026_influencer_role -- Influence of influencers on purchases, 4 items.
# Item codes are assigned here; the file heads each column with the question.
# Repeated rows: 9 rows give the same varied answers as an earlier row on every item. The source does not explain
#   them: all nine differ in time and residence, and most in gender, occupation and income. Every row is kept, and
#   cov_repeated_row is 1 on the later one (irw#4142).
# Covariates: gender. PII: none carried.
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
URL = "https://zenodo.org/records/21482584/files/Sample%20Respondents.xlsx?download=1"
N_ROWS = 255
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_FLAGGED = 9
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "irawan_2026_tiktok_algorithm": rng("ALG", 1, 4),
    "irawan_2026_streamer_interactivity": rng("INT", 1, 4),
    "irawan_2026_shopping_fomo": rng("FOMO", 1, 5),
    "irawan_2026_impulse_buying": rng("IB", 1, 3),
    "irawan_2026_influencer_role": rng("INF", 1, 4),
}
PERMITTED = {
    "irawan_2026_tiktok_algorithm": range(1, 6),
    "irawan_2026_streamer_interactivity": range(1, 6),
    "irawan_2026_shopping_fomo": range(1, 6),
    "irawan_2026_impulse_buying": range(1, 6),
    "irawan_2026_influencer_role": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'gender': 'cov_gender'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'time': 'timestamp',
 'in_age_range': 'screening, all yes',
 'has_account': 'screening, all yes',
 'has_bought': 'screening, all yes',
 'domicile': 'place of residence',
 'occupation': 'not needed',
 'income': 'income',
 'products': 'multiple response'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL))

    names = ["time", "in_age_range", "has_account", "has_bought", "gender", "domicile", "occupation", "income", "products"]
    items = rng("ALG", 1, 4) + rng("INT", 1, 4) + rng("FOMO", 1, 5) + rng("IB", 1, 3) + rng("INF", 1, 4)
    d = d.set_axis(names + items, axis=1)
    d["gender"] = d["gender"].map({"Laki-laki": "male", "Perempuan": "female"})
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
