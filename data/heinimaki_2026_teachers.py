#!/usr/bin/env python3
# Source: https://zenodo.org/records/22081410
# DOI: 10.5281/zenodo.22081410
# Heinimäki, O., Mäkinen, J., Niikkonen, I., Huttunen, I., Vinni-Laakso, J., Towns, M., & Hietajärvi, L. (2026). The Teachers' Occupational Wellbeing Study [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22081410
# Data: 2020_Spring.zip, 2020_Autumn.zip, 2021_Spring.zip, 2021_Autumn.zip, 2022_Spring.zip, 2022_Autumn.zip
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/22081410/files/Scale%20documentation%202020-2022%20open.xlsx/content
# Members of the Trade Union of Education in Finland, six anonymous surveys, spring 2020 to autumn 2022; 7,033 answer sheets.
# The surveys cannot be linked, so each sheet is its own id and cov_survey gives the survey. A teacher can appear in more than one survey.
# Influence: the spring 2020 survey stored 1 = always; it is turned round to match the later ones (5 = always). Leadership: 1 to a very large extent, 5 to a very small extent. Impairment: 1 all the time, 5 never.
# Stress: the list of sources and its numbering changed between the surveys, so the item code names the source and the script holds the column numbers.
# Digital skills: in autumn 2022 the same three columns ask about interaction skills (see the variable labels); they are a separate table.
# The 25th needs item (feeling safe in the work community), single questions, region and school level are not used.
# Item text: shipped for stress, digital_skills, interaction, remote_teaching, satisfaction and changes (the deposit's scale documentation gives Finnish and English wording by variable name, no source named). Not shipped for the other tables, which use published scales with no grant found; their wording is in the same workbook.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import tempfile
import urllib.request
import zipfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "heinimaki_2026_teachers")
FILES = {
    '2020_Spring.zip': ('https://zenodo.org/api/records/22081410/files/2020_Spring.zip/content',
        '8b53c0ce2ed79c4b863c52e101eb8995b078abf93502f33f28b5637d4bec3640'),
    '2020_Autumn.zip': ('https://zenodo.org/api/records/22081410/files/2020_Autumn.zip/content',
        '41e05b7f737d07b2b09b77342fdc4e95ebe3da45c09fd6861e3a3f1856885d6c'),
    '2021_Spring.zip': ('https://zenodo.org/api/records/22081410/files/2021_Spring.zip/content',
        'ca93f14b2889241cfae8e34771bf393d14edfc1a85f640fdf71c7f2db9ecd439'),
    '2021_Autumn.zip': ('https://zenodo.org/api/records/22081410/files/2021_Autumn.zip/content',
        'c02de8762ce30a6ae1c7263147f0cd8b22bf59518cc1aa528bcb5908ca3d3f01'),
    '2022_Spring.zip': ('https://zenodo.org/api/records/22081410/files/2022_Spring.zip/content',
        '3f944a0c9bbeaf5a5c321af39bf99e167187c443d08dfc31e785ca84c4a28002'),
    '2022_Autumn.zip': ('https://zenodo.org/api/records/22081410/files/2022_Autumn.zip/content',
        'c668724b3001a86c5e304b5a7ec2cb47971ee644bf623b8d8b9bb21b5916dc03'),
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


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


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
    waves = ['2020_Spring', '2020_Autumn', '2021_Spring', '2021_Autumn', '2022_Spring', '2022_Autumn']
    # column number of each source of stress in the six surveys; 0 = not asked
    stress = {
        'work_amount': [1, 1, 1, 1, 1, 1],
        'time_for_teaching': [2, 2, 2, 2, 0, 0],
        'hurry': [0, 0, 0, 0, 2, 2],
        'lack_of_resources': [3, 3, 4, 5, 3, 3],
        'employer_expectations': [4, 4, 5, 7, 0, 0],
        'student_issues': [5, 5, 6, 8, 0, 0],
        'work_community': [6, 6, 0, 0, 0, 0],
        'parent_issues': [7, 7, 7, 10, 0, 0],
        'student_coping': [8, 8, 13, 16, 10, 10],
        'covid_crisis': [9, 9, 9, 12, 6, 6],
        'teacher_coping': [10, 10, 14, 17, 11, 11],
        'guardian_coping': [11, 11, 15, 18, 12, 12],
        'personal_coping': [12, 12, 3, 15, 13, 13],
        'teacher_shortage': [0, 0, 8, 6, 4, 4],
        'covid_guidelines': [0, 0, 10, 13, 0, 0],
        'covid_exit': [0, 0, 11, 14, 0, 0],
        'student_mental_health': [0, 0, 12, 9, 0, 0],
        'administrative_work': [0, 0, 0, 3, 0, 0],
        'reforms': [0, 0, 0, 4, 0, 0],
        'family_inequality': [0, 0, 0, 11, 0, 0],
        'harassment': [0, 0, 0, 19, 0, 0],
        'cannot_disengage': [0, 0, 0, 0, 5, 5],
        'world_politics': [0, 0, 0, 0, 7, 7],
        'guardian_contacts': [0, 0, 0, 0, 8, 8],
        'work_conflicts': [0, 0, 0, 0, 9, 9],
    }
    parts = []
    for k, w in enumerate(waves):
        with zipfile.ZipFile(raw(w + ".zip")) as z, tempfile.TemporaryDirectory() as tmp:
            e = pd.read_spss(z.extract(w + ".sav", tmp), convert_categoricals=False)
        old = [c for c in e.columns if c.startswith("stressi_")]
        for name, cols in stress.items():
            e[name] = e[f"stressi_{cols[k]}"] if cols[k] else None
        e = e.drop(columns=old)
        if w == "2020_Spring":  # this survey stored 1 = always; the others 5 = always
            for i in (1, 2, 3):
                e[f"organisointi_{i}"] = 6 - e[f"organisointi_{i}"]
        if w == "2020_Autumn":
            e = e.rename(columns={"kokemus_1.0": "ty__1", "Q27_81": "ty__2", "Q27_82": "ty__3", "Q27_83": "ty__4"})
        if w == "2022_Autumn":  # these columns ask about interaction skills in this survey
            e = e.rename(columns={f"digitaidot_{i}": f"vuorovaikutus_{i}" for i in (1, 2, 3)})
        e["cov_survey"] = w.replace("_", " ").lower()
        parts.append(e)
    d = pd.concat(parts, ignore_index=True)
    assert len(d) == 7033
    d["id"] = range(1, 7034)
    d["cov_gender"] = d["gender"].map({1: "female", 2: "male"})
    bands = ["under 30", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60 or more"]
    d["cov_age_group"] = d["age_group"].map(dict(enumerate(bands, 1)))
    covs = ["cov_survey", "cov_gender", "cov_age_group"]
    scales = {
        'burnout': ([f"burnout_{i}" for i in range(1, 16)], 1, 6),
        'engagement': ([f"into_{i}" for i in range(1, 10)], 1, 6),
        'needs': ([f"kokemus_{i}" for i in range(1, 25)], 1, 7),
        'stress': (list(stress), 1, 10),
        'influence': ([f"organisointi_{i}" for i in range(1, 4)], 1, 5),
        'leadership': (['esihenkil_', 'oikeudenmukaisuus', 'p__m__r_t', 'vastuu'], 1, 5),
        'remote_teaching': ([f"siirtym__{i}" for i in range(1, 5)], 1, 5),
        'digital_skills': ([f"digitaidot_{i}" for i in range(1, 4)], 1, 5),
        'interaction': ([f"vuorovaikutus_{i}" for i in range(1, 4)], 1, 5),
        'satisfaction': ([f"ty__{i}" for i in range(1, 5)], 1, 7),
        'job_crafting': ([f"jobcrafting_{i}" for i in range(1, 22)], 1, 5),
        'impairment': ([f"cei_{i}" for i in range(1, 8)], 1, 5),
        'buoyancy': ([f"boyancy_{i}" for i in range(1, 4)], 1, 7),
        'changes': ([f"haasteet_{i}" for i in range(1, 8)], 1, 6),
        'flexibility': ([f"flexibility_{i}" for i in range(1, 8)], 1, 7),
        'recovery': ([f"recovery_{i}" for i in range(1, 13)], 1, 5),
        'self_undermining': (['selfundermining_1', 'selfundermining_2', 'selfundermining_3', 'selfundermining_4', 'selfundermining_7', 'selfundermining_8'], 1, 5),
        'illegitimate': (['turhakkeet1_1', 'turhakkeet1_2', 'turhakkeet1_3', 'turhakkeet1_4', 'turhakkeet2_1', 'turhakkeet2_2', 'turhakkeet2_3', 'turhakkeet2_4'], 1, 5),
        'meaning': ([f"merkitys_{i}" for i in range(1, 5)], 1, 5),
        'self_endangering': ([f"vaaraty__{i}" for i in range(1, 6)], 1, 5),
        'teacher_burnout': ([f"tbi_{i}" for i in range(1, 7)], 1, 7),
        'supervisor_style': ([f"rehtori_{i}" for i in range(1, 9)], 1, 7),
    }
    for name, (items, lo, hi) in scales.items():
        write("heinimaki_2026_teachers_" + name, d, items, list(range(lo, hi + 1)), covs)


if __name__ == "__main__":
    main()
