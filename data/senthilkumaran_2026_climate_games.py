#!/usr/bin/env python3
# Source: https://doi.org/10.5683/SP3/IG0A4Y
# DOI: 10.5683/SP3/IG0A4Y
# Senthilkumaran, A., Tomaselli, F., & Russell, S. J. S. (2026). Replication Data for: Collaborative Board Games Increase Climate Agency, Boost Positive Emotions and Influence Climate Change Vocabulary [Data set]. Borealis. https://doi.org/10.5683/SP3/IG0A4Y
# Data: PrePostTestResponses.xlsx
# License: CC BY 4.0 (CC BY 4.0 on the Borealis record)
# Codebook: DataDictionary.pdf
# Undergraduates who played one of two cooperative board games, 113 people with answers before (wave 1) and after (wave 2) play. Seventeen climate emotions (0-5) and twelve statements about being able to take climate action (1-5), plus five questions on discussion during play (1-5, after play only).
# Two rows share one participant code and are left out. The attention check is left out.
# Item text: not shipped; the data dictionary describes each column and does not give the wording.
# PII: the participant code is replaced by the row position; free text is left out.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "senthilkumaran_2026_climate_games")
FILES = {
    "PrePostTestResponses.xlsx": ("https://borealisdata.ca/api/access/datafile/1176126?format=original",
        "e259e236fcc0b0973f54086a74be2e561a846d124105effd1d3dd7b92537068c"),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs, undo=(), top=None, floor=100):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(dict.fromkeys(items.values())), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside the scale:", sorted(long.loc[bad, "resp"].unique())[:8])
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    key = ["id", "item"] + (["wave"] if "wave" in covs else [])
    long = long[["id", "item", "resp"] + covs].sort_values(key)
    assert not long.duplicated(key).any()
    assert long["id"].nunique() >= floor and long["item"].nunique() == len(set(items.values()))
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw("PrePostTestResponses.xlsx"))
    assert len(d) == 115
    d["id"] = range(1, 116)
    d = d[~d["UniqueCodes"].duplicated(keep=False)].copy()
    assert len(d) == 113
    d["cov_game"] = d["Group_pre"]
    emo = ["Anxious", "Afraid", "Isolated", "Powerless", "Depressed", "Guilty", "Angry", "Exhausted", "Indifferent",
           "Motivated", "Joyous", "Hopeful", "Empowered", "Determined", "Compassionate", "Connected", "Resilient"]
    act = ["VoiceConcern", "JoinLocalSolutions", "TakeLocalAction", "JoinCoalition", "ParticipateInMovements",
           "PersuadeCommunity", "MobilizeAction", "CommunicateWithLeaders", "ProvideLanduseInput", "Climate",
           "ClimateCareer", "InfluencingPeers"]
    parts = []
    for w, end in ((1, "_pre"), (2, "_post")):
        x = d[["id", "cov_game"] + [c + end for c in emo + act]].rename(columns=lambda c: c[:-len(end)] if c.endswith(end) else c)
        parts.append(x.assign(wave=w))
    two = pd.concat(parts, ignore_index=True)
    write("senthilkumaran_2026_climate_emotions", two, emo, [0, 1, 2, 3, 4, 5], ["wave", "cov_game"])
    write("senthilkumaran_2026_climate_agency", two, act, [1, 2, 3, 4, 5], ["wave", "cov_game"])
    write("senthilkumaran_2026_play_discussion", d, ["ListenToPointofView", "ExplainChoices", "ChangedMind", "UnderstandOthers", "ConvinceOther"], [1, 2, 3, 4, 5], ["cov_game"])


if __name__ == "__main__":
    main()
