#!/usr/bin/env python3
# Source: https://doi.org/10.5683/SP3/YYKRDC
# DOI: 10.5683/SP3/YYKRDC
# Fouqueray, T. (2024). Adaptation of Canadian private forest owners to climate change: questionnaire form, response dataset, and variable description [Data set]. Borealis. https://doi.org/10.5683/SP3/YYKRDC
# Data: questionnaire_full_responses.xlsx
# License: CC0 1.0 (CC0 1.0 on the Borealis record)
# Codebook: 2022_Fouqueray-et-al_Questionnaire_English.pdf
# Owners of private woodlots in Canada, online survey, 2022, in French (382 people) or English (229), 611 in all. Twelve question blocks: reasons for owning a woodlot (15 items), information sources (8), reasons for past changes in management (9), views on the future of the woodlot (8), planned adaptation measures (10), reasons for not adapting (9), how well measures work (10), help needed (5), climate change beliefs (4), expected changes on the woodlot (5), rules, cooperation and what others expect (6), and events already seen on the woodlot (7, no/yes).
# Items keep the question codes of the file. Answers are words in the file and are numbered in the order of the questionnaire, 1 lowest: importance, agreement, efficacy, need and certainty 1-7. Planned measures: 1 no, 2 unlikely, 3 in 6 to 10 years, 4 within 5 years; "I do not know this action" is left out. The option "None of the above" in the event list is left out.
# Item text: shipped for eleven tables, from the column headings of the file (English wording). Not shipped for the climate change beliefs: they look adapted from the Yale Climate Change Communication knowledge questions, whose terms are not established.
# PII: free text, referring web page, province and Indigenous identity are left out. id is the number in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "fouqueray_2024_forest_owners")
FILES = {
    "questionnaire_full_responses.xlsx": ("https://borealisdata.ca/api/access/datafile/826349?format=original",
        "360a812a7d63715b71943b9b985ddefc37f577ed8e252f1e724592ded6f720f0"),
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
    d = pd.read_excel(raw("questionnaire_full_responses.xlsx"), sheet_name=0)
    assert len(d) == 611 and d["id"].is_unique
    code = {str(c).split(". ")[0]: c for c in d.columns}
    d = d.copy()
    d["cov_language"] = d["language"]
    for c, k in (("age", "cov_age_group"), ("gender", "cov_gender"), ("education", "cov_education")):
        d[k] = d[code[c]].where(~d[code[c]].astype(str).str.startswith("I prefer not"))
    covs = ["cov_language", "cov_age_group", "cov_gender", "cov_education"]
    SCALES = {
        "IMP": ["Not at all important", "Not important", "Rather not important", "Neutral", "Rather important", "Important", "Extremely important"],
        "AGR": ["Absolutely disagree", "Disagree", "Somewhat disagree", "Neutral", "Somewhat agree", "Agree", "Absolutely agree"],
        "AGR2": ["Strongly disagree", "Disagree", "Somewhat disagree", "Neither agree or disagree", "Somewhat agree", "Agree", "Strongly agree"],
        "EFF": ["Absolutely ineffective", "Ineffective", "Somehow ineffective", "Uncertain efficacy", "Somehow effective", "Effective", "Very effective"],
        "NEED": ["Not at all needed", "Not needed", "Somewhat not needed", "Neutral", "Somewhat needed", "Needed", "Definitely needed"],
        "SURE": ["Not at all", "No", "Rather no", "Neutral", "Rather yes", "Yes", "Yes, I\u2019m really sure"],
        "INT": ["No", "Unlikely", "Yes, in 6 to 10 years", "Yes, within the next 5 years"],
        "YN": ["No", "Yes"],
    }
    BLOCKS = [
        ('reasons', 'forestReasons', 15, 'IMP'),
        ('info_sources', 'infoSources', 8, 'IMP'),
        ('change_reasons', 'pastChangeReasons', 9, 'IMP'),
        ('outlook', 'future', 8, 'AGR'),
        ('intentions', 'mgmtChangeACC', 10, 'INT'),
        ('barriers', 'mgmtChangeACCWhyNo', 9, 'IMP'),
        ('efficacy', 'ACCEfficiency', 10, 'EFF'),
        ('assistance', 'ACCAssistance', 5, 'NEED'),
        ('climate_beliefs', 'climateKnower', 4, 'AGR'),
        ('impacts', 'CCImpacts', 5, 'SURE'),
        ('norms', 'ACCSocial', 6, 'AGR2'),
        ('events', 'climateExperience', 7, 'YN'),
    ]
    for name, stem, n, scale in BLOCKS:
        cols = [k for k in code if k.startswith(stem + "[") and code[k].find("[None_of_the_above]") < 0]
        assert len(cols) == n, (name, cols)
        first = 0 if scale == "YN" else 1
        number = {w: i for i, w in enumerate(SCALES[scale], first)}
        for k in cols:
            text = d[code[k]].dropna().astype(str).str.strip()
            assert set(text) <= set(number) | {"I do not know this action"}, (k, set(text) - set(number))
            d[k] = text.map(number)
        write("fouqueray_2024_" + name, d, cols, list(number.values()), covs)


if __name__ == "__main__":
    main()
