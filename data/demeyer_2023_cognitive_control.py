#!/usr/bin/env python3
# Source: https://doi.org/10.17605/OSF.IO/VTPJB
# DOI: 10.17605/OSF.IO/VTPJB
# Demeyer, F., Pue, S. D., & Bussche, E. V. d. (2023). Miyake revisited: Validating the factor structure of an open-source cognitive control test battery [Data set]. OSF. https://doi.org/10.17605/OSF.IO/VTPJB
# Data: antisaccade.csv, gonogo.csv, stroop.csv, localglobal.csv, numberletter.csv, nback.csv
# License: CC BY 4.0 (stated on the deposit)
# Codebook: Data/ReadThisFirst_MiyakeRevisited.txt and Cognitive Control Test Battery - Task Description.txt
# resp is accuracy (1 correct); rt is in seconds and is empty where no key was pressed. The item is the stimulus and, where the same stimulus is used with two rules, the rule. The file shows a digit with the letter a as a time of day in some rows (6:00 AM is 6 a). The plus-minus, keep track, letter memory and simple reaction time tasks are not used: their stimuli are drawn at random for each person or there is one stimulus only.
# Item text: none needed: the item codes describe the stimuli.
# PII: none; participant numbers only.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "demeyer_2023_cognitive_control")
FILES = {
    'antisaccade.csv': ('https://osf.io/download/jb8yk/',
        '7daa7b7194321a579c405e5a5b8e234d96d39aa63ae7c24c8f26d175cb81c39e'),
    'gonogo.csv': ('https://osf.io/download/8tbvr/',
        '8b251d0fdc4163a7da11651488fe66eabba0f7eea4248da71b850558def5d031'),
    'stroop.csv': ('https://osf.io/download/egvyu/',
        '70c0cd582940f6b5a8a607534c1e67d3c70f93b6600e7db323fb4493269675f2'),
    'localglobal.csv': ('https://osf.io/download/baxdt/',
        '203ad83120e7b20f3d00f0335cd30b0969596d518ac7031b2288c7fba76bb671'),
    'numberletter.csv': ('https://osf.io/download/wj9x4/',
        '85e1b5fb7ae40d25976abaf4569716ddf64eb1937b94958066883255e5727033'),
    'nback.csv': ('https://osf.io/download/mkw8p/',
        '3a86bffa991a8c14fa81531a7e5233f980c9bebdf4759469361bdc3611ded9f2'),
}

def trials(table, d, covs, trial, floor=100, allowed=(0, 1)):
    """Write a table with one row per trial; `trial` lists the trial_ columns."""
    d = d.dropna(subset=["item", "resp"]).copy()
    d["resp"] = d["resp"].astype(int)
    assert d["resp"].isin(allowed).all()
    d.loc[~(d["rt"] > 0), "rt"] = float("nan")
    d["rt"] = d["rt"].round(4)
    d = d[["id", "item", "resp", "rt"] + trial + covs].sort_values(["id"] + trial)
    assert not d.duplicated(["id", "item"] + trial).any()
    assert d["id"].nunique() >= floor and d["item"].nunique() >= 3
    fails = [c for c in run_qc(d, permitted_values=list(allowed)) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    d.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {d['id'].nunique()} ids, {d['item'].nunique()} items, {len(d)} rows")


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=1200) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def write(table, wide, items, allowed, covs, undo=(), top=None):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(items.values()), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside", allowed)
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"] + (["wave"] if "wave" in covs else []))
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = {k: pd.read_csv(raw(k + ".csv"), encoding="latin1", low_memory=False) for k in ("antisaccade", "gonogo", "stroop", "localglobal", "numberletter", "nback")}
    who = d["antisaccade"].groupby("ParticipantNr")[["Gender", "Age", "Handedness"]].first().rename(columns={"Gender": "cov_gender", "Age": "cov_age", "Handedness": "cov_handedness"})
    covs = list(who.columns)
    for k, x in d.items():
        x["id"], x["resp"], x["rt"] = x["ParticipantNr"], x["ACC"], pd.to_numeric(x["RT"], errors="coerce")
        x["trial_number"] = x.groupby("ParticipantNr").cumcount() + 1
        x.drop(columns=[c for c in x if c in ("item",)], inplace=True)
        d[k] = x.join(who, on="ParticipantNr")
    x = d["antisaccade"]
    x["item"] = x["Cue"] + "__" + x["Target"]
    trials("demeyer_2023_antisaccade", x, covs, ["trial_number"])
    x = d["gonogo"]
    x["item"], x["trial_block"] = x["target"] + "_" + x["color"], x["Block"] + 1
    trials("demeyer_2023_go_nogo", x, covs, ["trial_number", "trial_block"])
    x = d["stroop"]
    x["item"] = x["Word"].str.lower() + "_in_" + x["Color"]
    trials("demeyer_2023_stroop", x, covs, ["trial_number"])
    x = d["localglobal"]
    rule = x["corResp"].eq(x["resp_global"]).map({True: "global", False: "local"})
    x["item"], x["trial_switch"], x["trial_block"] = x["image"] + "_" + rule, x["Switch"], x["Block"] + 1
    trials("demeyer_2023_local_global", x, covs, ["trial_number", "trial_block", "trial_switch"])
    x = d["numberletter"]
    pair = x["Target"].str.replace(":00 AM", "a").str.replace(" ", "")
    assert pair.str.fullmatch(r"[2-9][aeiugkmr]").all()
    x["item"], x["trial_block"], x["trial_switch"] = x["Task"].map({"Num": "number", "Let": "letter"}) + "_" + pair, x["Block"].map({"NUM": "number", "LET": "letter", "MIX": "mixed"}), x["Switch"]
    trials("demeyer_2023_number_letter", x, covs, ["trial_number", "trial_block", "trial_switch"])
    x = d["nback"]
    x["item"], x["trial_block"] = x["image"] + x["Hit"].map({0: "_no_match", 1: "_match"}), x["Block"] + 1
    trials("demeyer_2023_nback", x, covs, ["trial_number", "trial_block"])


if __name__ == "__main__":
    main()
