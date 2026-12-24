#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.25248888
# DOI: 10.5281/zenodo.25248888 (data)
#   González-García H, Martinent G, García-Bastida J, Asencio P, Álvarez-Kurogi L, López-Gajardo MÁ, Rivilla I, Gallardo J,
#   Ramírez-Muñoz A (2026). Psychometric validation of the Spanish Revised Version of the Coach Behaviour Scale for Sports
#   (CBS-SR): A two-study investigation [Data set]. Zenodo.
# License: CC BY 4.0
# Data: two samples of Spanish athletes, _s1 (200 people) and _s2 (216). Everything as answered.
#   gonzalezgarcia_2026_cbs_s1 / _s2 -- Coach Behaviour Scale, 48 items, 1-7: physical training (PF), technical skills (TEC),
#     mental preparation (MEN), goal setting (GOAL), competition strategies (COMP), rapport (RAP1-6 positive, RAP7-15 negative).
#   gonzalezgarcia_2026_flow_s1 / _s2 -- flow state, 36 items, 1-5.
#   gonzalezgarcia_2026_perfection_s1 / _s2 -- perfectionism in sport (MIPS), 10 items, 1-6.
#   gonzalezgarcia_2026_coping_s1 / _s2 -- coping in competition, 31 items, 1-5; item 1 is empty in study 1.
#   gonzalezgarcia_2026_anger_s1 -- STAXI-2, 49 items, 1 no, en absoluto to 4 mucho.
#   gonzalezgarcia_2026_bfptsq_s2 -- Big Five BFPTSQ, 50 items, 0-4. Nineteen have lost their number in the source and keep its
#     names (V29, V31, ...), because which item each is can only be guessed.
# Items: study 1 columns are Spanish sentences and are named by scale and position, to match study 2. In study 2 V88 and V96
#   are MIPS1 and MIPS4, the only two numbers missing from their blocks.
# Left out: one study 1 respondent who declined consent.
# Covariates: age (one of 654 is blanked), sport status (federated), study 2 sex. PII: none; residence, sport and dates are
#   not carried.
# Item text: not shipped; study 1 has the Spanish wording as labels (STAXI-2 is a commercial instrument).
import io
import sys
from pathlib import Path

import pandas as pd
import pyreadstat
import tempfile
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://zenodo.org/api/records/25248888/files/Study%201.sav/content"
N_ROWS = 416
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


URL_2 = "https://zenodo.org/api/records/25248888/files/Study%202.sav/content"
CBS = (("PF", 7), ("TEC", 8), ("MEN", 5), ("GOAL", 6), ("COMP", 7), ("RAP", 15))
CBS_2 = ("item{}PF", "ITEM{}HAB", "ITEM{}MEN", "ITEM{}EST", "ITEM{}compestr", None)
BF_V = [29, 31, 36, 39, 41, 49, 52, 54, 57, 62, 63, 66, 68, 71, 75, 78, 80, 81, 82]


BF_N = [1, 6, 11, 16, 21, 26, 36, 2, 12, 17, 27, 37, 42, 47, 5, 15, 20, 30, 40, 45, 50, 3, 13, 28, 38, 48, 19, 9, 24, 44, 49]
BFPTSQ = [f"BFPTSQ{i}_s2" for i in BF_N] + [f"V{i}_s2" for i in BF_V]


def cbs(study):
    return [f"CBS_{s}{i}_{study}" for s, k in CBS for i in range(1, k + 1)]


def tagged(prefix, k, study):
    return [f"{prefix}{i}_{study}" for i in range(1, k + 1)]
BLOCKS = {
    "gonzalezgarcia_2026_cbs_s1": cbs("s1"),
    "gonzalezgarcia_2026_cbs_s2": cbs("s2"),
    "gonzalezgarcia_2026_flow_s1": tagged("FLOW", 36, "s1"),
    "gonzalezgarcia_2026_flow_s2": tagged("FLOW", 36, "s2"),
    "gonzalezgarcia_2026_perfection_s1": tagged("MIPS", 10, "s1"),
    "gonzalezgarcia_2026_perfection_s2": tagged("MIPS", 10, "s2"),
    "gonzalezgarcia_2026_coping_s1": tagged("COPING", 31, "s1"),
    "gonzalezgarcia_2026_coping_s2": tagged("COPING", 31, "s2"),
    "gonzalezgarcia_2026_anger_s1": tagged("STAXI", 49, "s1"),
    "gonzalezgarcia_2026_bfptsq_s2": BFPTSQ,
}
PERMITTED = {
    "gonzalezgarcia_2026_cbs_s1": range(1, 8),
    "gonzalezgarcia_2026_cbs_s2": range(1, 8),
    "gonzalezgarcia_2026_flow_s1": range(1, 6),
    "gonzalezgarcia_2026_flow_s2": range(1, 6),
    "gonzalezgarcia_2026_perfection_s1": range(1, 7),
    "gonzalezgarcia_2026_perfection_s2": range(1, 7),
    "gonzalezgarcia_2026_coping_s1": range(1, 6),
    "gonzalezgarcia_2026_coping_s2": range(1, 6),
    "gonzalezgarcia_2026_anger_s1": range(1, 5),
    "gonzalezgarcia_2026_bfptsq_s2": range(0, 5),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'age': 'cov_age', 'sex': 'cov_sex', 'federated': 'cov_federated'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    s = {}
    for k, u in ((1, URL), (2, URL_2)):
        with tempfile.NamedTemporaryFile(suffix=".sav") as f:
            f.write(fetch(u).getvalue())
            f.flush()
            s[k], _ = pyreadstat.read_sav(f.name)
    a, b = s[1], s[2]
    assert a.shape == (201, 197) and b.shape == (216, 244)
    cols = list(a.columns)
    names = cbs("s1") + tagged("COPING", 31, "s1") + tagged("FLOW", 36, "s1") + tagged("MIPS", 10, "s1") + tagged("STAXI", 49, "s1")
    first = {23: "@1.Ellos", 56: "@1.MiEntrenador", 71: "@1.Imagin", 102: "@1.Sab", 138: "@1.Meesfuerzo", 148: "@1.Estoyfurioso"}
    assert len(names) == 197 - 23 and all(cols[i].startswith(v) for i, v in first.items())
    a = a[a[cols[1]] == "Acepto"].reset_index(drop=True)
    p1 = a[cols[23:]].set_axis(names, axis=1)
    for c in tagged("COPING", 31, "s1"):
        p1[c] = p1[c].astype("string").str.extract(r"^(\d)")[0].astype(float)
    staxi = {"No, en absoluto": 1, "Algo": 2, "Moderadamente": 3, "Mucho": 4}
    for c in tagged("STAXI", 49, "s1"):
        p1[c] = p1[c].map(staxi)
    p1["age"] = a["Edad"].where(a["Edad"] < 100)
    p1["federated"] = a["¿Estásfederado"].map({1: "yes", 2: "no"})
    ren = {"V88": "MIPS1", "V96": "MIPS4"}
    for (sub, k), pat in zip(CBS, CBS_2):
        for i in range(1, k + 1):
            src = pat.format(i) if pat else f"ITEM{i}{'POPRAP' if i <= 6 else 'NEGRAP'}"
            ren[src] = f"CBS_{sub}{i}"
    b = b.rename(columns=ren)
    keep = [c[:-3] for n, v in BLOCKS.items() if n.endswith("_s2") for c in v]
    p2 = b[keep].add_suffix("_s2")
    p2["age"] = pd.to_numeric(b["Edad"].str.extract(r"(\d+)")[0])
    p2["federated"] = b["¿Estásfederado"].map({"Si": "yes", "No": "no"})
    p2["sex"] = b["Sexo"].map({"Hombre": "male", "Mujer": "female"})
    d = pd.concat([p1, p2], ignore_index=True)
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
        t["item"] = t["item"].str.replace(r"_s[12]$", "", regex=True)
        kept = [c for c in covs if t[c].notna().any()]  # a covariate may be empty in one sample of several
        t = t[["id", "item", "resp"] + kept + ITEMCOVS].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
