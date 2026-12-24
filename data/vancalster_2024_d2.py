#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.10527033 ("Data from a cross-sectional
#   study of fifth grade children in a sample of primary schools in Belgium that
#   differ in amount of greenness at school and landscape level", Van Calster et
#   al., Zenodo, 2024; the B@SEBALL project).
# Licence: CC BY 4.0 (Zenodo record, checked 2026-12-23).
# Paper: Aerts, Van Calster et al. 2025, Urban Forestry & Urban Greening 105,
#   128680, doi:10.1016/j.ufug.2025.128680.
# Data: data_packages.zip, datapackage_an_zenodo_cleaned_data/
#   wp4_d2_data_by_line.csv (the d2 Test of Attention scored line by line: 478
#   children x 14 lines) and wp2_participants_metadata.csv (513 children).
#
# Count tables for the `count` collection (irw#4079). The d2 is a cancellation
# test: 14 lines of 47 characters, 20 seconds per line; the child strikes out
# every "d" with two dashes. item = the line (d2_line_01 ... d2_line_14).
#
#   vancalster_2024_d2_processed    resp = `gz`, characters processed on the line
#       (all characters up to the last one marked). exposure_n = 47.
#   vancalster_2024_d2_correct      resp = `correctly_marked`, target characters
#       struck out. exposure_n = `line_d2`, the number of targets on the line (21
#       or 22).
#   vancalster_2024_d2_omissions    resp = `f1`, targets not marked, counted only
#       up to the last marked character. exposure_n = `gz_d2`, the number of
#       targets within the processed part of the line, so it differs by child and
#       line.
#   vancalster_2024_d2_commissions  resp = `f2`, characters marked in error.
#       exposure_n = `gz` - `gz_d2`, the non-target characters within the
#       processed part of the line (my subtraction of two source columns).
#
# exposure_sec = 20 in all four. The data package does not state it; the paper
#   does (section 2.2: "The participant gets 20 seconds to process a line"), and
#   also the 47 characters per line. The largest `gz` in the file is 47.
# Rows left out, because the source has no usable value there:
#   - correct, omissions, commissions: the 4 child-lines with gz = 0 (nothing
#     marked; `gz_d2` is empty), and 2 more child-lines where `f2` is empty for
#     commissions. A line on which nothing was marked stays in d2_processed as 0.
#   - correct, omissions: 2 child-lines where `f1` exceeds `gz_d2` (more
#     omissions than targets reached), which makes `correctly_marked` negative.
#   - omissions: 2 child-lines where `gz_d2` is 0 (two characters processed, no
#     target among them): no opportunity, so no observation.
#   One child-line (22A03, line 11) has gz = 0 but f1 = 22; it is among the four
#   gz = 0 lines and so is in d2_processed only.
# Not shipped: f, kl_d2, kl_d2_r and the *_rel columns (sums, differences and
#   ratios of the columns above); the by-linegroup and by-child files (aggregates).
# date = the test day as Unix seconds (midnight UTC; the source gives a date
#   only). cluster_id = the class (school and class id), block_id = the school.
# Covariates: cov_sex (Female/Male), cov_age (`age_202205`, age in years on
#   1 May 2022; empty for about a third of children, whose birth date is not in
#   the file).
# The same data package holds item-level KIDSCREEN, ISAAC and outdoor-play
#   questionnaires for these children; they are not built here.
# Item text: none. The items are test lines.

import io
import os
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "zenodo_10527033"
UA = {"User-Agent": "IRW-Finder/1.0"}
URL = "https://zenodo.org/api/records/10527033/files/data_packages.zip/content"
PKG = "datapackage_an_zenodo_cleaned_data/"
LINE_SECONDS = 20
LINE_CHARS = 47


def fetch() -> zipfile.ZipFile:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / "data_packages.zip"
    if not path.exists():
        r = requests.get(URL, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return zipfile.ZipFile(path)


def emit(tables: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        assert len(name) <= 40 and not t.duplicated(["id", "item"]).any()
        assert t["id"].nunique() >= 100
        fails = [(c.name, c.detail) for c in run_qc(t) if c.status == "fail"]
        assert not fails, (name, fails)
        report = irw_validate.validate_frame(t, label=name, profile="upload")
        assert report.conforms and not report.errors, \
            (name, [(f.check, f.message) for f in report.errors])
        for f in report.warnings:
            print(f"    [validate warn] {name} {f.check}: {f.message[:160]}")
        t.to_csv(OUT_DIR / f"{name}.csv", index=False)
        print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
              f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g}")


def main() -> None:
    z = fetch()
    d = pd.read_csv(io.BytesIO(z.read(PKG + "wp4_d2_data_by_line.csv")),
                    dtype={"school_id": str, "class_id": str, "child_id": str})
    m = pd.read_csv(io.BytesIO(z.read(PKG + "wp2_participants_metadata.csv")),
                    dtype={"child_id": str})
    assert d.shape[0] == 6692 and d["child_id"].nunique() == 478
    assert not d.duplicated(["child_id", "line"]).any()
    assert (d.groupby("child_id")["line"].nunique() == 14).all()
    assert d["gz"].between(0, LINE_CHARS).all() and d["gz"].max() == LINE_CHARS
    assert set(d["line_d2"]) == {21, 22} and d.groupby("line")["line_d2"].nunique().max() == 1
    assert d.groupby("child_id")["date"].nunique().max() == 1
    assert m["child_id"].is_unique and set(d["child_id"]) <= set(m["child_id"])

    d = d.merge(m[["child_id", "biological_sex", "age_202205"]], on="child_id",
                how="left", validate="m:1")
    assert set(d["biological_sex"].dropna()) <= {"Female", "Male"}
    d["id"] = d["child_id"]
    d["item"] = "d2_line_" + d["line"].astype(int).astype(str).str.zfill(2)
    d["exposure_sec"] = LINE_SECONDS
    day = pd.to_datetime(d["date"], utc=True)
    d["date"] = (day - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds().astype(int)
    assert d["date"].between(1650000000, 1656000000).all()  # April-June 2022
    d["block_id"] = d["school_id"]
    d["cluster_id"] = d["school_id"] + "_" + d["class_id"]
    d["cov_sex"] = d["biological_sex"]
    d["cov_age"] = d["age_202205"]

    def table(resp, exposure_n):
        t = d.assign(resp=resp, exposure_n=exposure_n)
        t = t[t["resp"].notna() & t["exposure_n"].notna() & (t["exposure_n"] > 0)].copy()
        assert (t["resp"] % 1 == 0).all() and (t["resp"] >= 0).all()
        assert (t["resp"] <= t["exposure_n"]).all()
        t["resp"] = t["resp"].astype(int)
        t["exposure_n"] = t["exposure_n"].astype(int)
        cols = ["id", "item", "resp", "date", "exposure_sec", "exposure_n",
                "cluster_id", "block_id", "cov_sex", "cov_age"]
        return t[cols].sort_values(["id", "item"]).reset_index(drop=True)

    marked = d["gz"] > 0  # gz_d2 is empty on the four lines where nothing was marked
    assert (~marked).sum() == 4 and d.loc[~marked, "gz_d2"].isna().all()
    assert d.loc[marked, "gz_d2"].notna().all()
    ok = d.loc[marked]
    assert (ok["correctly_marked"] == ok["gz_d2"] - ok["f1"]).all()

    processed = table(d["gz"], LINE_CHARS)
    # Two child-lines record more omissions than there are targets in the
    # processed part of the line, which makes `correctly_marked` negative.
    sound = marked & (d["f1"] <= d["gz_d2"])
    assert (marked & ~sound).sum() == 2
    correct = table(d["correctly_marked"].where(sound), d["line_d2"])
    omissions = table(d["f1"].where(sound), d["gz_d2"])
    commissions = table(d["f2"].where(marked), d["gz"] - d["gz_d2"])
    assert (len(processed), len(correct), len(omissions), len(commissions)) == \
        (6692, 6686, 6684, 6686), (len(processed), len(correct), len(omissions), len(commissions))

    emit({
        "vancalster_2024_d2_processed": processed,
        "vancalster_2024_d2_correct": correct,
        "vancalster_2024_d2_omissions": omissions,
        "vancalster_2024_d2_commissions": commissions,
    })


if __name__ == "__main__":
    main()
