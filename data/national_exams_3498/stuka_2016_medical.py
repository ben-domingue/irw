#!/usr/bin/env python3
# Czech medical school admission test (national exams v1 package chequia_datamedical).
# Table: stuka_2016_medical (nominal companion stuka_2016_medical_nom,
#   data/nominal/national_exams_3498.py)
#
# Source data: dataMedical and dataMedicaltest in the ShinyItemAnalysis R package,
#   version 1.6.0 on CRAN (published 2026-06-08), maintainer Patricia Martinkova
#   (Czech Academy of Sciences). https://cran.r-project.org/package=ShinyItemAnalysis
#   Built from the CRAN source tarball ShinyItemAnalysis_1.6.0.tar.gz (Ben, 2026-12-17),
#   kept in oneoff/national-exams-3498/source_deposits/; its SHA-256 is checked below.
#   The help page (man/dataMedical.Rd) cites: Stuka, C., Vejrazka, M., Martinkova, P.,
#   Komenda, M., & Stepanek, L. (2016). The use of test and item analysis for improvement
#   of tests. Workshop at MEFANET 2016, Brno, Czech Republic.
# Licence: GPL-3, the package licence (CRAN page and DESCRIPTION, checked 2026-12-17).
#   Nothing on record from the medical school. Ben ruled 2026-12-17 to host it under the
#   package licence, on the same basis as difNLR_msatb (irw#3498).
# Not a duplicate of difNLR_msatb, which is a different extract (difNLR's MSATB:
#   1,407 people, 20 selected items).
#
# Design:
#   id         row number in the package data (1-2,392). The source has no person id.
#              dataMedical and dataMedicaltest have the same rows in the same order: the
#              script checks that scoring dataMedicaltest against dataMedicalkey
#              reproduces dataMedical in every cell.
#   item       the package's column name without R's "X" prefix (X2001 -> 2001). The codes
#              come in two runs, 2001-2050 and 50 codes between 1 and 611 (probably bank
#              codes); the package doesn't explain them.
#   resp       1 = the marked set of options equals the key exactly, else 0. Items are
#              multiple-response: options A-D, any combination of which can be keyed.
#              Omitted items are scored 0, as in the package.
#   resp_raw   the marked combination (A, AB, ..., ABCD). It's empty where the item was
#              omitted: 1,255 cells are NA in the source, and 2 cells (item 479) are an
#              empty string. The source doesn't say how the two differ. Both are scored 0,
#              and both become "omitted" in the nominal table.
#   cov_female         the package's gender (0 male, 1 female); missing for 9 people.
#   cov_study_success  the package's StudySuccess criterion: 1 = studies normally, 0 =
#              left or interrupted studies; known for 285 people, missing otherwise.
# Not built: dataMedicalgraded, the 0-4 partial-credit scoring of the same responses.
#   It can be derived from resp_raw and the key.

import hashlib
import os
import sys
import tarfile
import tempfile

import pandas as pd
import pyreadr

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO_ROOT)
from irw_validate._checks import run_qc  # noqa: E402

NAME = "stuka_2016_medical"
DEPOSITS = os.environ.get(
    "IRW_NATEXAMS_DEPOSITS",
    os.path.expanduser("~/Dropbox/projects/irw/oneoff/national-exams-3498/source_deposits"))
TARBALL = os.path.join(DEPOSITS, "ShinyItemAnalysis_1.6.0.tar.gz")
TARBALL_SHA256 = "068dd89121ea203c0c9d25adcd43f644b8ae33d89625bdbff2803467652a0bbb"
OUT_DIR = os.environ.get("OUT_DIR", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "automated_finding", "irw_output"))


def qc(df, name):
    """Refuse to write a table that fails any validator check; print the warnings."""
    checks = run_qc(df)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    for c in checks:
        if c.status == "warn":
            print(f"  [qc warn] {name} {c.name}: {c.detail[:160]}")


def load():
    with open(TARBALL, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == TARBALL_SHA256, "tarball differs"
    out = {}
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(TARBALL) as tar:
        for f in ("dataMedical", "dataMedicaltest", "dataMedicalkey"):
            path = os.path.join(tmp, f + ".rda")
            with open(path, "wb") as dst:
                dst.write(tar.extractfile(f"ShinyItemAnalysis/data/{f}.rda").read())
            out[f] = pyreadr.read_r(path)[f].reset_index(drop=True)
    return out["dataMedical"], out["dataMedicaltest"], out["dataMedicalkey"]


def convert():
    scored, test, key = load()
    items = list(scored.columns[:100])
    assert list(test.columns[:100]) == items and len(key) == 100
    assert list(scored.columns[100:]) == ["gender", "StudySuccess"] == list(test.columns[100:])
    assert len(scored) == len(test) == 2392

    raw = test[items].astype(object).where(test[items].notna(), None)
    raw = raw.apply(lambda c: c.map(lambda v: None if v is None or str(v) == "" else str(v)))
    keys = key["key"].astype(str).tolist()
    rescored = pd.DataFrame({it: (raw[it] == k).astype(int) for it, k in zip(items, keys)})
    assert (rescored.values == scored[items].values).all(), "dataMedical is not dataMedicaltest scored"
    for c in ("gender", "StudySuccess"):
        assert scored[c].astype(float).equals(test[c].astype(float)), c

    n_empty_string = int((test[items].astype(str) == "").sum().sum())
    n_na = int(test[items].isna().sum().sum())

    wide = raw.copy()
    wide["id"] = range(1, len(wide) + 1)
    long_raw = wide.melt(id_vars="id", var_name="item", value_name="resp_raw")
    sc = scored[items].copy()
    sc["id"] = range(1, len(sc) + 1)
    long = sc.melt(id_vars="id", var_name="item", value_name="resp")
    long = long.merge(long_raw, on=["id", "item"], validate="one_to_one")
    person = pd.DataFrame({
        "id": range(1, len(scored) + 1),
        "cov_female": pd.array(scored["gender"].astype(float), dtype="Float64").astype("Int64"),
        "cov_study_success": pd.array(scored["StudySuccess"].astype(float),
                                      dtype="Float64").astype("Int64"),
    })
    long = long.merge(person, on="id", validate="many_to_one")
    long["item"] = long["item"].str.replace(r"^X", "", regex=True)
    long["resp"] = long["resp"].astype(int)
    out = long[["id", "item", "resp", "resp_raw", "cov_female", "cov_study_success"]] \
        .sort_values(["id", "item"], key=lambda s: s if s.name == "id" else s.astype(int))
    assert not out.duplicated(["id", "item"]).any()
    assert out.loc[out.resp_raw.isna(), "resp"].eq(0).all()
    os.makedirs(OUT_DIR, exist_ok=True)
    qc(out, NAME)
    out.to_csv(os.path.join(OUT_DIR, NAME + ".csv"), index=False)
    print(NAME, len(out), "rows", out.id.nunique(), "people", out.item.nunique(), "items;",
          n_na, "NA and", n_empty_string, "empty-string omissions; female",
          out.drop_duplicates("id").cov_female.value_counts(dropna=False).to_dict())


if __name__ == "__main__":
    convert()
