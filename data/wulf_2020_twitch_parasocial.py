#!/usr/bin/env python3
# Source: https://osf.io/jwxdz/
# DOI: 10.1089/cyber.2020.0546 (paper)
#   Wulf, T., Schneider, F. M., & Queck, J. (2021). Exploring viewers' experiences of parasocial interactions with
#   videogame streamers on Twitch. Cyberpsychology, Behavior, and Social Networking.
#   https://doi.org/10.1089/cyber.2020.0546. Data: https://osf.io/jwxdz/
# License: CC BY 4.0
# Data: 251 viewers of a mock Twitch stream in an online experiment in German (Wulf et al. 2021).
#   wulf_2020_twitch_parasocial -- Experience of parasocial interaction with a streamer, 6 items.
#   wulf_2020_twitch_enjoyment -- Enjoyment of a video-game stream, 5 items; Enjoyment_02 and Enjoyment_04 are worded
#     in reverse and marked recoded; they correlate positively with the rest.
#   wulf_2020_twitch_norms -- Commitment to social norms while watching a stream, 6 items.
#   wulf_2020_twitch_manip_check -- Perceived attention of a streamer to the viewer (A) and to the chat (C), 8 items;
#     items 02 and 08 are worded in reverse and marked recoded.
# Of 286 rows, 251 answer the scales. The pilot (17 people) is left out.
# Covariates: the two experimental factors (does the streamer attend to the chat; whom does he address), gender and age
#   band. PII: none carried.
# Item text: not shipped; the file's labels carry the German wording.
import io
import sys
from pathlib import Path

import pandas as pd
import tempfile
import pyreadstat
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://osf.io/download/kmevd/"
N_ROWS = 286
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "wulf_2020_twitch_parasocial": rng("EPSI_0", 1, 6),
    "wulf_2020_twitch_enjoyment": rng("Enjoyment_0", 1, 5),
    "wulf_2020_twitch_norms": rng("CommitmentNorms_0", 1, 6),
    "wulf_2020_twitch_manip_check": ["TreatmentCheck_01_A", "TreatmentCheck_02_C", "TreatmentCheck_03_A", "TreatmentCheck_04_C", "TreatmentCheck_05_A", "TreatmentCheck_06_C", "TreatmentCheck_07_C", "TreatmentCheck_08_A"],
}
PERMITTED = {
    "wulf_2020_twitch_parasocial": range(1, 6),
    "wulf_2020_twitch_enjoyment": range(1, 6),
    "wulf_2020_twitch_norms": range(1, 6),
    "wulf_2020_twitch_manip_check": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'IV_chat': 'cov_chat_condition',
 'IV_addressing': 'cov_addressing_condition',
 'Gender': 'cov_gender',
 'Age': 'cov_age'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'CASE': 'not unique',
 'Treatment_*': 'scale mean',
 'EPSI_mean': 'scale mean',
 'Enjoyment_mean': 'scale mean',
 'CommitmentNorms_mean': 'scale mean'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(fetch(URL).getvalue())
        f.flush()
        d, meta = pyreadstat.read_sav(f.name)
    for c in ("IV_chat", "IV_addressing", "Gender", "Age"):
        d[c] = d[c].map(meta.variable_value_labels[c]).str.lower()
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
