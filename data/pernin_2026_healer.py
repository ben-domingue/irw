#!/usr/bin/env python3
# Source: https://zenodo.org/records/22929927
# DOI: 10.5281/zenodo.22929927
# Pernin, J. L. (2026). Consulting a Healer: A Theory of Planned Behavior Dataset on Spiritual Identity and Alternative-Medicine Intentions [Data set]. Zenodo. https://doi.org/10.5281/zenodo.22929927
# Data: Théorie_du_comportement_planifié_étendue_aux_identités_périphériques_n_514_année_2018_.txt
# License: CC BY 4.0 (stated on the deposit)
# Codebook: https://zenodo.org/api/records/22929927/files/Codebook_Healer_TPB_2018_EN.xlsx/content
# Answers run 1 to 7, mostly 1 (strongly disagree) to 7 (strongly agree); the attitude items have a pair of words at the ends, and the barrier items run from 1 (very important barrier) to 7 (not a barrier at all), so a high answer is a weak barrier. The item codes are the column names of the file, spelling included. An age of 188 is missing. Frequency and recency of visits have different options and are not built; the free text answers are not used.
# Item text: shipped (the codebook in the deposit has the French wording and the author's English).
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "pernin_2026_healer")
FILES = {
    'Théorie_du_comportement_planifié_étendue_aux_identités_périphériques_n_514_année_2018_.txt': ('https://zenodo.org/api/records/22929927/files/Data%20Consultation%20de%20guerisseurs.%20Th%C3%A9orie%20du%20comportement%20planifi%C3%A9%20%C3%A9tendue%20aux%20identit%C3%A9s%20p%C3%A9riph%C3%A9riques%20(n=514,%20ann%C3%A9e%202018).txt/content',
        'cc75b1eee2fae66e5c263aa2c7011d9ed11ffd494b8d465c7c354e090f67e767'),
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
    d = pd.read_csv(raw('Théorie_du_comportement_planifié_étendue_aux_identités_périphériques_n_514_année_2018_.txt'), sep="\t")
    d.columns = [str(c).strip() for c in d.columns]
    ALT = ["homéopathie", "kinésiologie", "acupuncture", "chiropraxie", "réflexologie", "phytothérapie", "lithothérapie", "aromathérapie", "ostéophatie"]
    BEN = ["BenefRassurer", "BénéCroyances", "BénéDiagnostic", "bénéGuéri", "bénéPrévention", "bénéfMoral", "BénéfAlterMédClass"]
    BAR = ["FreinPrix", "FreinCroyance", "FreinConfiance", "freinDistance", "FreinConnaissance", "freinConnaissance2"]
    TPB = ["intention1", "intention2", "NDesc1", "NDesc2", "NInjonc1", "NInjonc2", "PCC1", "PCC2"]
    for c in ALT + BEN + BAR + TPB + [c for c in d.columns if c.startswith(("ID ", "Att "))]:
        d[c] = pd.to_numeric(d[c].astype(str).str.extract(r"(\d)", expand=False))
    assert len(d) == 514
    d["id"] = range(1, 515)
    d["cov_gender"] = d["sexe"].map({'Un homme': 'male', 'Une femme': 'female', 'Homme': 'male', 'Femme': 'female'})
    d["cov_age"] = pd.to_numeric(d["âge"], errors="coerce").where(lambda a: a < 110)
    d["cov_occupation"] = d["CSP"]
    covs = ['cov_gender', 'cov_age', 'cov_occupation']
    write("pernin_2026_healer_spiritual_identity", d, ["ID spriritualité", "ID astrologie", "ID esprits", "ID réincarnation"], list(range(1, 8)), covs)
    write("pernin_2026_healer_attitude", d, ["Att utile", "Att agréable", "Att positif"], list(range(1, 8)), covs)
    write("pernin_2026_healer_alternative_medicine", d, ALT, list(range(1, 8)), covs)
    write("pernin_2026_healer_benefits", d, BEN, list(range(1, 8)), covs)
    write("pernin_2026_healer_barriers", d, BAR, list(range(1, 8)), covs)
    write("pernin_2026_healer_planned_behavior", d, TPB, list(range(1, 8)), covs)


if __name__ == "__main__":
    main()
