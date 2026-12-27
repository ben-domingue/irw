#!/usr/bin/env python3
# Source: https://figshare.com/articles/Seeing_beyond_political_affiliations_The_mediating_role_of_perceived_moral_foundations_on_the_partisan_similarity-liking_effect/6972392
# DOI: 10.6084/m9.figshare.6972392
# Bruchmann, K., Koopmann-Holm, B., & Scherer, A. (2018). Seeing beyond political affiliations: The mediating role of perceived moral foundations on the partisan similarity-liking effect. PLOS ONE, 13(8), e0202101. https://doi.org/10.1371/journal.pone.0202101
# Data: Study_2a_Data.sav, Study_2b_Data.sav, Study_1_Data.sav
# License: CC BY 4.0 (stated on the deposit)
# Codebook: none
# Adults in the United States on Amazon Mechanical Turk, who saw a Facebook profile of a Democrat or a Republican. Study 1: 504 people; studies 2a and 2b: 164 and 486 people, given the same short questionnaire (cov_study).
# Moral Foundations Questionnaire: 32 items (30 and two checks) in study 1, 20 items in studies 2a and 2b, 1 to 6, for oneself and as the owner of the profile would answer. The profile owner is rated on five questions, 1 to 7.
# Not built: closure, dangerous world, dominance and system justification items, because some names end in R and the files do not say whether those answers were reversed. Free-text answers are not used.
# Item text: not shipped -- a published questionnaire (Moral Foundations Questionnaire); its wording is in the variable labels.
# PII: none in the file.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "bruchmann_2018_mfq")
FILES = {
    'Study_2a_Data.sav': ('https://ndownloader.figshare.com/files/12788777',
        'a67ef19457b8b62fd6cf6f98fb1f8f5c1f347abfd6d006bf9e1c05bb8f35a976'),
    'Study_2b_Data.sav': ('https://ndownloader.figshare.com/files/12788780',
        '86479c9704abf5e97bb301181bb65e3b7e50c6ce5be75f824d87e0503278960b'),
    'Study_1_Data.sav': ('https://ndownloader.figshare.com/files/12788954',
        '5e7d2c1ef582f9e68fa01e0d6afe1a8878d076d02485ac04449dddf7628009fb'),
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
    f = {n[:8]: n for n in FILES}
    one = pd.read_spss(raw(f["Study_1_"]), convert_categoricals=False)
    assert len(one) == 504
    one["id"] = range(1, 505)
    one["cov_age"] = one["age"]
    one["cov_gender"] = one["ParticipantGender"].map({1: "male", 2: "female"})
    covs = ["cov_age", "cov_gender"]
    for who in ("Self", "Target"):
        items = [f"MFT_{who}{p}_{i}" for p in (1, 2) for i in range(1, 17)]
        write("bruchmann_2018_mfq_" + who.lower(), one, items, [1, 2, 3, 4, 5, 6], covs)
    two = []
    for name, study, n in (("Study_2a", "2a", 164), ("Study_2b", "2b", 486)):
        d = pd.read_spss(raw(f[name]), convert_categoricals=False)
        assert len(d) == n
        d = d.rename(columns={"positive": "positive_negative", "neighbor": "wantasneighbor"})
        d["cov_study"] = study
        d["cov_age"] = pd.to_numeric(d["age"], errors="coerce")
        d["cov_gender"] = d["gender"].map({1: "male", 2: "female"})
        d["cov_profile"] = d["FACEBOOK_CONDITION" if study == "2a" else "facebook"]
        two.append(d)
    d = pd.concat(two, ignore_index=True)
    d["id"] = range(1, 651)
    covs = ["cov_study", "cov_profile", "cov_age", "cov_gender"]
    short = [f"MFQ{i}" for i in range(1, 21)]
    write("bruchmann_2018_mfq20_target", d, short, [1, 2, 3, 4, 5, 6], covs)
    write("bruchmann_2018_mfq20_self", d, ["Self_" + c for c in short], [1, 2, 3, 4, 5, 6], covs)
    write("bruchmann_2018_mfq20_liking", d, ["likeable", "intelligent", "positive_negative", "becomefriends", "wantasneighbor"], list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
