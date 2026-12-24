#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpsyg.2021.659062.s002
# DOI: 10.3389/fpsyg.2021.659062.s002 (data)
# DOI: 10.3389/fpsyg.2021.659062 (paper)
#   Hilsdorf, M., & Bullerjahn, C. (2021). Modulation of negative affect predicts acceptance of music streaming
#   services, while personality does not. Frontiers in Psychology. https://doi.org/10.3389/fpsyg.2021.659062
# License: CC BY 4.0
# Data: 979 people answering a German online survey on music streaming, most of them students (Hilsdorf & Bullerjahn
#   2021, Frontiers in Psychology supplement).
#   hilsdorf_2021_openness -- Openness to experience, 12 items; 1 is full agreement and 5 none, so a higher value is
#     less of the trait.
#   hilsdorf_2021_neuroticism -- Neuroticism, 12 items; 1 is full agreement and 5 none, so a higher value is less of
#     the trait.
#   hilsdorf_2021_affect_modulation -- Use of music to modulate affect: relaxation RX, cognitive problem solving CP,
#     reduction of negative activation RA, 33 items; same direction of answers.
#   hilsdorf_2021_streaming_usefulness -- Perceived usefulness of music streaming services, 11 items; same direction
#     of answers.
#   hilsdorf_2021_streaming_intention -- Intention to use music streaming services, 6 items; same direction of
#     answers; BI3, BI4 and BI5 run against the rest.
#   hilsdorf_2021_streaming_attitude -- Attitude towards using music streaming services, 10 items; word pairs, 1 for
#     the left-hand word; the favourable word stands left in some pairs and right in others.
# Codes follow the paper's codebook (data sheet 4). Nothing is reversed. All 979 records of the file are kept, 87 of
#   them unfinished; the two attention checks are carried as covariates and not applied. rt is the response time of the
#   single item, in seconds; the word pairs were not timed. Ages are as typed and include 12, 14 and 99. Listening
#   habits, open answers and page times are left out.
# Covariates: age, gender, education, student or not, device, two attention checks. PII: none carried.
# Item text: not shipped; the codebook gives scale and number only for the statements. The word pairs are in the German codebook.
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
URL = "https://ndownloader.figshare.com/files/28891116"
N_ROWS = 979
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


BLOCKS = {
    "hilsdorf_2021_openness": rng("O", 1, 12),
    "hilsdorf_2021_neuroticism": rng("N", 1, 12),
    "hilsdorf_2021_affect_modulation": rng("RX", 1, 11) + rng("CP", 1, 11) + rng("RA", 1, 11),
    "hilsdorf_2021_streaming_usefulness": rng("PU", 1, 11),
    "hilsdorf_2021_streaming_intention": rng("BI", 1, 6),
    "hilsdorf_2021_streaming_attitude": rng("AT", 1, 10),
}
PERMITTED = {
    "hilsdorf_2021_openness": range(1, 6),
    "hilsdorf_2021_neuroticism": range(1, 6),
    "hilsdorf_2021_affect_modulation": range(1, 6),
    "hilsdorf_2021_streaming_usefulness": range(1, 6),
    "hilsdorf_2021_streaming_intention": range(1, 6),
    "hilsdorf_2021_streaming_attitude": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'SD02_01': 'cov_age',
 'SD03': 'cov_gender',
 'SD04': 'cov_education',
 'SD05': 'cov_student',
 'QUESTNNR': 'cov_device',
 'MS06': 'cov_attention_check_1',
 'AC2': 'cov_attention_check_2'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    global RT
    text = fetch(URL).getvalue().decode("utf-16")
    d = pd.read_csv(io.StringIO(text), dtype=str).rename(columns={"CASE": "id"})
    items = {f"PE01_{i:02d}": f"{'O' if i % 2 else 'N'}{(i + 1) // 2}" for i in range(1, 25)}
    items |= {f"EM01_{i:02d}": f"{('RX', 'CP', 'RA')[(i - 1) // 11]}{(i - 1) % 11 + 1}" for i in range(1, 34)}
    items |= dict(zip([f"TA01_{i:02d}" for i in range(1, 19)], rng("PU", 1, 6) + rng("BI", 1, 6) + rng("PU", 7, 11) + ["AC2"]))
    items |= {f"TA02_{i:02d}": f"AT{i}" for i in range(1, 11)}
    # response time of each item, milliseconds; -1 means not measured
    rt = d[["id"] + [c + "a" for c in items if not c.startswith("TA02")]].rename(columns=lambda c: items.get(c[:-1], c))
    RT = rt.melt(id_vars="id", var_name="item", value_name="rt")
    RT["rt"] = pd.to_numeric(RT["rt"])
    RT.loc[RT["rt"] < 0, "rt"] = None
    RT["rt"] = RT["rt"] / 1000
    d = d.rename(columns=items)
    d = d[["id", "SD02_01", "SD03", "SD04", "SD05", "QUESTNNR", "MS06", "AC2"] + [c for v in BLOCKS.values() for c in v]]
    d["SD03"] = d["SD03"].map({"1": "male", "2": "female", "3": "other"})
    d["SD04"] = d["SD04"].map({"1": "no certificate", "2": "Hauptschule", "3": "Realschule", "4": "Gymnasium (Abitur)",
                              "5": "university of applied sciences", "6": "university degree", "7": "doctorate"})
    d["SD05"] = d["SD05"].map({"1": "student", "2": "not a student"})
    d["QUESTNNR"] = d["QUESTNNR"].map({"MUS_Desktop": "desktop", "MUS_Mobil": "mobile"})
    d["MS06"] = d["MS06"].map({"5": "passed"}).fillna("failed").where(d["MS06"].notna())
    d["AC2"] = d["AC2"].map({"2": "passed"}).fillna("failed").where(d["AC2"].notna())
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
        itemcovs = []
        if not name.endswith("_attitude"):
            t = t.merge(RT, on=["id", "item"], how="left", validate="one_to_one")
        itemcovs = ["rt"] if "rt" in t else []
        kept = [c for c in covs if t[c].notna().any()]  # a covariate may be empty in one sample of several
        t = t[["id", "item", "resp"] + kept + ITEMCOVS + itemcovs].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
