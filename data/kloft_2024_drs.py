#!/usr/bin/env python3
# Source: OSF project "Measuring the Variability of Personality Traits With
#   Interval Responses: Psychometric Properties of the Dual-Range Slider
#   Response Format", https://osf.io/gfzew/ (files
#   empirical_study/data/cleaned_wide_df.rds and item_names_keys.xlsx).
# Paper: Kloft M, Snijder J-P, Heck DW (2024). Behavior Research Methods,
#   56(4), 3469-3486. https://doi.org/10.3758/s13428-024-02394-4
# License: CC BY 4.0 on the OSF node (OSF API, checked 2026-12-16).
#   Issue: ben-domingue/irw#142.
#
# Design (paper, sections 2.2-2.4): German students at Marburg and Heidelberg,
#   summer 2022, online (SoSci Survey). 42 IPIP adjectives for Extraversion and
#   42 for Conscientiousness (the authors' German translations). For EACH
#   respondent each scale was randomly split in half, one half answered on a
#   visual analogue scale (VAS, one slider) and the other on a dual-range
#   slider (DRS: a lower and an upper bound, "how well the adjective described
#   their behaviors and attitudes over the past 12 months", from "not at all"
#   to "fully"). Same split at both occasions; T2 six to eight weeks after T1.
#   So every respondent answers every adjective exactly once per occasion, in
#   one of the two formats.
#
# Sample: the authors' CLEANED file (cleaned_wide_df.rds): 308 respondents,
#   532 person-occasions (224 at both occasions), after their exclusions
#   (multiple entries, no T1 data, not answered seriously, too fast/slow,
#   outliers). df_master_raw.rds (580 entries) is not used.
#
# ENCODING (the interval choice, #142): four tables.
#   kloft_2024_extraversion_vas / _conscientiousness_vas: item = the VAS item
#     ID (E101..E142 / C101..C142), resp = slider position.
#   kloft_2024_extraversion_drs / _conscientiousness_drs: each interval is TWO
#     items, "<DRS ID>_lo" (lower bound) and "<DRS ID>_up" (upper bound), with
#     item_family = the DRS ID, so the two bounds of one interval can be
#     re-paired (and are flagged as locally dependent). lo <= up always.
#   The VAS and DRS IDs of the same adjective share their last two digits
#     (C101 <-> C201); itemcov_adjective_en gives the IPIP adjective, so the
#     formats can be joined on it.
#   resp is the deposit's slider value, 1-101 (SoSci's coding of a 0-100
#     slider), as deposited; not rescaled.
# wave = occasion (1 = T1, 2 = T2). Item covariates from item_names_keys.xlsx:
#   itemcov_keying (+1 / -1; responses are RAW, reverse-keyed adjectives are
#   not recoded), itemcov_facet, itemcov_adjective_en (IPIP original),
#   itemcov_adjective_de (the authors' German translation, as administered).
# Covariates (recorded at T1; carried to T2 for the same id): gender (weiblich
#   -> female, maennlich -> male, divers -> diverse), age, education (the
#   SoSci label text, German, as deposited), device. NOT carried: start/end
#   times, durations, per-item timing/count paradata (CC*, TC*), the
#   seriousness check, block order. Response times are not shipped: the
#   deposit has three per-item timings whose definitions the paper does not
#   give.

import io
import sys
import tempfile
import urllib.request
from pathlib import Path

import pandas as pd
import pyreadr

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
UA = {"User-Agent": "IRW-Finder/1.0"}
URLS = {"wide": "https://osf.io/download/4nxsg/", "keys": "https://osf.io/download/rmepq/"}
GENDER = {"weiblich": "female", "männlich": "male", "divers": "diverse"}


def fetch(key, local_dir):
    name = {"wide": "cleaned_wide_df.rds", "keys": "item_names_keys.xlsx"}[key]
    if local_dir:
        return str(Path(local_dir) / name)
    with urllib.request.urlopen(urllib.request.Request(URLS[key], headers=UA)) as r:
        raw = r.read()
    tmp = tempfile.NamedTemporaryFile(suffix=Path(name).suffix, delete=False)
    tmp.write(raw)
    tmp.close()
    return tmp.name


def finish(name, t, keys):
    t = t.sort_values(keys).reset_index(drop=True)
    assert not t.duplicated(keys).any(), name
    assert t["id"].nunique() >= 100, name
    assert t["resp"].between(1, 101).all(), name
    checks = run_qc(t)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.findings:
        print(f"    [{f.severity}] {name} {f.check}: {f.message}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
          f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g}")


def convert(argv):
    local = argv[0] if argv else None
    w = pyreadr.read_r(fetch("wide", local))[None]
    keys = pd.read_excel(fetch("keys", local))
    w["wave"] = w["time_point"].astype(str).map({"t1": 1, "t2": 2})
    assert w["wave"].notna().all()
    assert not w.duplicated(["id", "wave"]).any()
    w["id"] = w["id"].astype(int)

    # person covariates from T1, carried to T2
    cov = w.loc[w["wave"] == 1, ["id", "gender", "age", "education", "device"]].copy()
    cov["cov_gender"] = cov["gender"].astype(str).map(GENDER)
    cov["cov_age"] = pd.to_numeric(cov["age"], errors="coerce")
    cov["cov_education"] = cov["education"].astype("string")
    cov["cov_device"] = cov["device"].astype("string")
    cov = cov[["id", "cov_gender", "cov_age", "cov_education", "cov_device"]]
    assert cov["id"].is_unique and set(w["id"]) <= set(cov["id"])

    ic = keys.rename(columns={"coding": "itemcov_keying", "Facette": "itemcov_facet",
                              "original name": "itemcov_adjective_en",
                              "name": "itemcov_adjective_de"})
    ic["itemcov_adjective_en"] = ic["itemcov_adjective_en"].str.replace("_", "-")
    ic_cols = ["itemcov_keying", "itemcov_facet", "itemcov_adjective_en", "itemcov_adjective_de"]

    for trait, letter in (("extraversion", "E"), ("conscientiousness", "C")):
        k = ic[ic["ID_VAS"].str.startswith(letter)]
        assert len(k) == 42
        # VAS
        vas_cols = {f"{v}_01": v for v in k["ID_VAS"]}
        long = w.melt(id_vars=["id", "wave"], value_vars=list(vas_cols),
                      var_name="col", value_name="resp")
        long["item"] = long["col"].map(vas_cols)
        long = long.dropna(subset=["resp"])
        long = long.merge(cov, on="id").merge(
            k[["ID_VAS"] + ic_cols].rename(columns={"ID_VAS": "item"}), on="item")
        finish(f"kloft_2024_{trait}_vas",
               long[["id", "item", "resp", "wave", "cov_gender", "cov_age", "cov_education",
                     "cov_device"] + ic_cols], ["id", "wave", "item"])
        # DRS: lower bound = <ID>_01, upper bound = <ID>_01a
        parts = []
        for suffix, bound in (("_01", "lo"), ("_01a", "up")):
            cols = {f"{d}{suffix}": d for d in k["ID_DRS"]}
            p = w.melt(id_vars=["id", "wave"], value_vars=list(cols),
                       var_name="col", value_name="resp")
            p["item_family"] = p["col"].map(cols)
            p["item"] = p["item_family"] + "_" + bound
            parts.append(p.dropna(subset=["resp"]))
        drs = pd.concat(parts)
        piv = drs.pivot_table(index=["id", "wave", "item_family"],
                              columns=drs["item"].str[-2:], values="resp")
        assert piv.notna().all().all(), "a DRS interval is missing one bound"
        assert (piv["lo"] <= piv["up"]).all(), "lower bound above upper bound"
        drs = drs.merge(cov, on="id").merge(
            k[["ID_DRS"] + ic_cols].rename(columns={"ID_DRS": "item_family"}), on="item_family")
        finish(f"kloft_2024_{trait}_drs",
               drs[["id", "item", "resp", "wave", "cov_gender", "cov_age", "cov_education",
                    "cov_device"] + ic_cols + ["item_family"]], ["id", "wave", "item"])


if __name__ == "__main__":
    convert(sys.argv[1:])
