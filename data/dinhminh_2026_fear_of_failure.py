#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.23969462
# DOI: 10.5281/zenodo.23969462 (data)
#   Dinh Minh V (2026). Fear of Failure (FoF) measurement dataset: Fear of ambiguity, academic self-doubt, and assessment
#   anxiety [Data set]. Zenodo.
# License: CC BY 4.0
# Data: 414 university students in Vietnam. dinhminh_2026_fear_ambiguity (FA1-7), dinhminh_2026_self_doubt (ASD1-8),
#   dinhminh_2026_assessment_anxiety (AA1-8). The file holds Vietnamese answer labels, coded here
#   1 not at all true of me, 2 mostly untrue, 3 undecided, 4 mostly true, 5 completely true of me.
# Covariates: gender, cohort (K66-K70), whether they have taken part in projects. PII: none; the free-text major and faculty
#   is not carried. Item text: the file has no wording.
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
URL = "https://zenodo.org/api/records/23969462/files/Data%20for%20FoF%20Measurement.xlsx/content"
N_ROWS = 414
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


CODES = {"Hoàn toàn không đúng với tôi": 1, "Phần lớn không đúng": 2, "Phân vân/ Khó xác định": 3, "Phân vân/Khó xác định": 3,
         "Phần lớn đúng": 4, "Hoàn toàn đúng với tôi": 5}
BLOCKS = {
    "dinhminh_2026_fear_ambiguity": rng("FA", 1, 7),
    "dinhminh_2026_self_doubt": rng("ASD", 1, 8),
    "dinhminh_2026_assessment_anxiety": rng("AA", 1, 8),
}
PERMITTED = {
    "dinhminh_2026_fear_ambiguity": range(1, 6),
    "dinhminh_2026_self_doubt": range(1, 6),
    "dinhminh_2026_assessment_anxiety": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'Giới tính': 'cov_gender',
 'Bạn đang là sinh viên khoá nào?': 'cov_cohort',
 'Dự án': 'cov_project_experience'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'ID': 'row number', 'Chuyên ngành*': 'free-text major and faculty'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_excel(fetch(URL))
    d.columns = [str(c).strip() for c in d.columns]
    for c in rng("FA", 1, 7) + rng("ASD", 1, 8) + rng("AA", 1, 8):
        code = d[c].astype("string").str.strip().map(CODES)
        assert code.notna().sum() == d[c].notna().sum(), ("unknown answer label", c)
        d[c] = code
    d["Giới tính"] = d["Giới tính"].map({"Nam": "male", "Nữ": "female", "Khác": "other"})
    d["Dự án"] = d["Dự án"].str.startswith("Đã").map({True: "yes", False: "no"})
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
