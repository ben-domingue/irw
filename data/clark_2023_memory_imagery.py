#!/usr/bin/env python3
# Source: https://doi.org/10.5061/dryad.2v6wwpzt3
# DOI: 10.5061/dryad.2v6wwpzt3
# Clark, I. A., & Maguire, E. A. (2023). Release of cognitive and multimodal MRI data including real-world tasks and hippocampal subfield segmentations  [Data set]. Dryad. https://doi.org/10.5061/dryad.2v6wwpzt3
# Data: questionnaires.xlsx, trials.xlsx, strategies.xlsx, results.xlsx
# License: CC0 1.0 (stated on the deposit)
# Codebook: README.md of the deposit
# 217 healthy adults aged 20 to 41 who also had brain scans. Answers to items marked "requires reverse scoring" are as given, not reversed. In sense_of_direction and visualizer_verbalizer 1 is agree or true. Left out: totals, scaled and normed copies, spatial coherence, strategy ranks, test totals and the text of "Other Description". Some strategy tables cover several tests; the item starts with the test.
# Item text: strategy tables shipped (headings of Strategies.xlsx). The headings also hold the wording of the eight questionnaires, all published scales without a located grant (hold rows in the register). The trial scores have short names only.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "clark_2023_memory_imagery")
FILES = {
    'questionnaires.xlsx': ('https://datadryad.org/api/v2/files/3061319/download',
        '2291b05c8676bd3c131c1ffc109778e620eb019d8cdf2283cf176678ce999cb0'),
    'trials.xlsx': ('https://datadryad.org/api/v2/files/3061317/download',
        '01afd09280d213c3f25620d5529b0e31a7c3db01e533f201f7d10d0d0121a1a1'),
    'strategies.xlsx': ('https://datadryad.org/api/v2/files/3061307/download',
        '4a0d63e8ab5e83cbad72e5a925248a77a4eab74d23c37421d21fc7adc1ec6568'),
    'results.xlsx': ('https://datadryad.org/api/v2/files/3061318/download',
        'c9ffb26fc9f6999103f35d6767d7561f8e53d095fbdb80d006a6519457298fc4'),
}

STRATEGY = {
    "scene": ["Scene Construction"],
    "autobio": ["AI Early Childhood", "AI Teenage", "AI Adulthood", "AI Last Year"],
    "future": ["Future Thinking"],
    "navigation": ["Navigation Learning", "Navigation Clip Recog", "Navigation Scene Recog", "Navigation Proximity", "Navigation Route Knowledge", "Navigation Sketch Map"],
    "rey_figure": ["Rey Figure Delay"],
    "object_place": ["Object-Place Learning", "Object-Place IR", "Object-Place DR"],
    "ravlt": ["RAVLT Learning", "RAVLT IR", "RAVLT DR"],
    "logical_memory": ["Logical Memory Learning", "Logical Memory IR", "Logical Memory DR"],
    "paired_assoc": ["WMS VPA Learning", "WMS VPA IR", "WMS VPA DR", "Concrete VPA Learning", "Concrete VPA IR", "Concrete VPA DR", "Abstract VPA Learning", "Abstract VPA IR", "Abstract VPA DR"],
    "recognition": ["Warrington RMT Words Learning", "Warrington RMT Words Recog", "Warrington RMT Faces Learning", "Warrington RMT Faces Recog", "Warrington RMT Scenes Learning", "Warrington RMT Scenes Recog"],
    "dead_or_alive": ["Dead or Alive"],
}


def clean(x):
    return "" if pd.isna(x) else " ".join(str(x).split())


def slug(x):
    return re.sub("[^a-z0-9]+", "_", x.lower()).strip("_")


def sheet(file, name):
    return next(v for k, v in pd.read_excel(raw(file), sheet_name=None, header=None).items() if k.strip() == name)


def people(x):
    """Rows of the 217 participants, id as numbered in the deposit."""
    n = pd.to_numeric(x[0], errors="coerce")
    x = x[n.notna()].copy()
    x["id"] = n[n.notna()].astype(int)
    assert sorted(x["id"]) == list(range(1, 218))
    return x


def questionnaire(name):
    """(frame, {item: wording}). The item is the subscale (or prefix) and its running number in the sheet."""
    prefix, head, subscales = {"MEQ": ("meq", 2, True), "OSIVQ": ("osivq", 2, True), "PSIQ": ("psiq", 1, True), "SantaBarbaraSenseOfDirection": ("sbsod", 1, False),
                               "SpontaneousUseOfImageryScale": ("suis", 0, False), "Subjective Memory Questionnaire": ("smq", 2, False), "SAM": ("sam", 1, True), "Visuliser-Verbaliser": ("vvq", 2, True)}[name]
    x = sheet("questionnaires.xlsx", name)
    sub, text, count = prefix, {}, {}
    ren = {}
    for c in range(1, x.shape[1]):
        if subscales and clean(x.iat[0, c]):
            sub = slug(clean(x.iat[0, c]).split(" Items")[0])
        if clean(x.iat[head, c]):
            count[sub] = count.get(sub, 0) + 1
            ren[c] = f"{sub}_{count[sub]}"
            text[ren[c]] = clean(x.iat[head, c])
    return people(x).rename(columns=ren), text


def strategies(name):
    """(frame, {item: wording}). The item is the test and the running number of the strategy in the sheet."""
    x = sheet("strategies.xlsx", name)
    top = [clean(v) for v in x.iloc[0]]
    a = next(i for i, v in enumerate(top) if v.startswith("Strategy Response"))
    b = next(i for i, v in enumerate(top) if v.startswith("Strategy Rank"))
    ren, text, stem = {}, {}, ""
    for c in range(a, b):
        upper, lower = clean(x.iat[2, c]), clean(x.iat[3, c])
        if upper.startswith(("Vague Visual:", "Aural with visual imagery:")):
            stem = upper
        elif upper or not lower.startswith(("had multiple", "involved single", "I cannot describe the image", "the visual imagery")):
            stem = ""
        words = " ".join(w for w in (stem or upper, lower) if w)
        if not words or words == "Other Description":
            continue
        ren[c] = f"{slug(name)}_{len(ren) + 1}"
        text[ren[c]] = words
    return people(x).rename(columns=ren), text


def trials(name):
    """(frame, {column title: [items]}) of the tests scored trial by trial; the item is the trial and the score."""
    x = sheet("trials.xlsx", name)
    ren, by, trial = {}, {}, ""
    for c in range(1, x.shape[1]):
        trial = clean(x.iat[0, c]) or trial
        title = clean(x.iat[1, c])
        if title:
            ren[c] = slug(trial)[:34].strip("_") + "_" + slug(title.split(":")[-1])
            by.setdefault(title, []).append(ren[c])
    return people(x).rename(columns=ren), by


def raw(name):
    """Download once (Dryad needs an API token in DRYAD_TOKEN), check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "irw-pipeline/1.0", "Authorization": "Bearer " + os.environ["DRYAD_TOKEN"]})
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
    p = pd.read_excel(raw("results.xlsx"), sheet_name="Demographics")
    p.columns = ["id", "cov_age", "cov_sex", "scanner", "cov_years_education"]
    p["cov_sex"] = p["cov_sex"].map({1: "male", 2: "female"})
    covs = ["cov_age", "cov_sex", "cov_years_education"]
    p = p[["id"] + covs]

    def out(table, x, items, allowed):
        x = x[["id"] + items].merge(p, on="id", validate="one_to_one")
        x[items] = x[items].apply(pd.to_numeric, errors="coerce")
        write("clark_2023_" + table, x, items, allowed, covs)

    for name, table, lo, hi, n in (("MEQ", "memory_experiences", 1, 5, 63), ("OSIVQ", "osivq", 1, 5, 45), ("PSIQ", "psiq", 0, 10, 21), ("SantaBarbaraSenseOfDirection", "sense_of_direction", 1, 7, 15),
                                   ("SpontaneousUseOfImageryScale", "suis", 1, 5, 12), ("Subjective Memory Questionnaire", "subjective_memory", 1, 5, 43), ("SAM", "autobio_memory_survey", 1, 5, 26), ("Visuliser-Verbaliser", "visualizer_verbalizer", 1, 2, 30)):
        x, text = questionnaire(name)
        assert len(text) == n, (name, len(text))
        out(table, x, list(text), list(range(lo, hi + 1)))

    for name, table in (("Scene Construction Test", "scene"), ("Future Thinking Test", "future")):
        x, by = trials(name)
        out(table + "_details", x, by["Spatial References"] + by["Entities Present"] + by["Sensory Details"] + by["Thoughts Emotions Actions"], list(range(41)))
        out(table + "_self_ratings", x, [i for t, v in by.items() if t.startswith("Participant") and "Scaled" not in t for i in v], [1, 2, 3, 4, 5])
        out(table + "_quality", x, by["Experimenter Rating: Quality"], list(range(11)))
    x, by = trials("Autobiographical Interview")
    out("autobio_details", x, [i for t, v in by.items() if t.startswith(("Internal", "External")) and "Total" not in t for i in v], list(range(41)))
    out("autobio_self_ratings", x, [i for t, v in by.items() if t.startswith("Participant") for i in v], [1, 2, 3, 4, 5, 6])
    out("autobio_expert_ratings", x, [i for t, v in by.items() if t.startswith("Experimenter") and "Richness" not in t for i in v], [0, 1, 2, 3])
    out("autobio_richness", x, by["Experimenter Rating: Episodic Richness"], [1, 2, 3, 4, 5, 6])

    for table, names in STRATEGY.items():
        x, items = None, []
        for name in names:
            y, text = strategies(name)
            items += list(text)
            y = y[["id"] + list(text)]
            x = y if x is None else x.merge(y, on="id", validate="one_to_one")
        out("strategy_" + table, x, items, [0, 1])


if __name__ == "__main__":
    main()
