#!/usr/bin/env python3
# Source: Harvard Dataverse, "Assessment of Physical Function in Health and
#   Disease (Floor and Ceiling)".
#   https://doi.org/10.7910/DVN/UDMFYV  (four SAS files: neg1_may2014,
#   neg2_may2014, pos1_may2014, pos2_may2014; "Stanford data dictionary")
# Data DOI: 10.7910/DVN/UDMFYV
# License: CC0 1.0, no guestbook, no restricted files (Dataverse dataset API,
#   checked 2026-12-16). Approved for IRW by Ben, 2026-12-16.
# Study: the Stanford PROMIS physical-function site (Fries et al.) extended the
#   PROMIS Physical Function bank at its floor and ceiling. Two samples drawn
#   from Stanford-affiliated databanks: a low-function ("neg", floor) sample of
#   537 and a high-function ("pos", ceiling) sample of 645, each surveyed twice
#   (questnum 1/2; files *1 and *2; 449 and 294 at wave 2). No person is in
#   both samples. Paper: Fries, J. F., Lingala, B., Siemons, L., et al. (2014).
#   Extending the floor and the ceiling for assessment of physical function.
#   Arthritis & Rheumatology, 66(5), 1378-1387. doi:10.1002/art.38342
#
# Tables (both samples answered the same two instruments, so each instrument is
#   one table with cov_sample = floor / ceiling, and wave = questnum):
#   pf_floorceiling_sf36_pf10  SF-36 PF-10 as asked in the HDI (HDI_PF10_1-10;
#                              1 = limited a lot, 3 = not limited)
#   pf_floorceiling_promis_pf  the PROMIS physical function items (PROM_*,
#                              0 = without any difficulty ... 4 = unable;
#                              21 items, PROM_STAND asked of the floor sample
#                              only)
#   NOT built (held): the new candidate items each sample also answered -- 31
#   floor items (MVDRKRM ... WGHTLOST) and 31 ceiling items (PHYLAB8HRS ...
#   TIMRUNMIL, incl. EXHOUR/EXHLFHOUR, which the dictionary does not list). The
#   dictionary gives no instrument boundary for them: difficulty items written
#   for the bank sit beside frailty questions (falls, weight loss, exhaustion),
#   activity frequency and timed-run/walk categories, and which of them form
#   the extended PF item set is not documented in the deposit. The deposit's
#   description says 30 floor and 26 ceiling items were developed; the files
#   hold 31 and 31 non-PROMIS questions, so the developed sets cannot be read
#   off the columns either. PROM_ACTIV and
#   PROM_PAIN (the PROMIS Global physical-activity and pain items) are single
#   items from another instrument and are not built either.
#
# Responses are RAW as deposited; every value is checked against the codes the
#   dictionary lists (PF-10: 1-3; PROMIS: 0-4). No recoding.
#
# id: the deposit's mrno joins a databank code and a patient key; it is NOT
#   shipped. Persons are renumbered 1..N in sorted-mrno order (mrno is unique
#   per file and links waves 1 and 2). Covariates: sample, gender, age in whole
#   years at the first questionnaire (the deposit gives decimal age; coarsened),
#   education in years. NOT carried: date of birth, questionnaire date, databank,
#   race/ethnicity flags.
#
# Item text: NOT extracted (PROMIS wording is HealthMeasures', ruling
#   2026-09-05; SF-36 wording is licensed).

import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://dataverse.harvard.edu/api/access/datafile/{}?format=original"
FILES = {  # file: (Dataverse id, sample, wave, expected rows)
    "neg1": (4807700, "floor", 1, 537),
    "neg2": (4807704, "floor", 2, 449),
    "pos1": (4807703, "ceiling", 1, 645),
    "pos2": (4807701, "ceiling", 2, 294),
}
PF10 = [f"HDI_PF10_{i}" for i in range(1, 11)]
PROMIS = ["PROM_CHORES", "PROM_HVYDR", "PROM_WASH", "PROM_DRESS", "PROM_WASHBK",
          "PROM_DRYBK", "PROM_SITBED", "PROM_CAR", "PROM_SQUEZ", "PROM_PLATE",
          "PROM_SHDIST", "PROM_SHAMP", "PROM_TOILET", "PROM_TRANS",
          "PROM_PF10_1", "PROM_PF10_3", "PROM_PF10_5", "PROM_PF10_6",
          "PROM_PF10_7", "PROM_PHLAB", "PROM_STAND"]
TABLES = {
    "pf_floorceiling_sf36_pf10": (PF10, [1, 2, 3], "SF-36 physical functioning (PF-10)"),
    "pf_floorceiling_promis_pf": (PROMIS, [0, 1, 2, 3, 4], "PROMIS physical function"),
}


def fetch(fid: int, local: str | None = None) -> bytes:
    if local:
        return Path(local).read_bytes()
    for attempt in range(5):
        r = requests.get(API.format(fid), headers=UA, timeout=180)
        if r.status_code == 200 and len(r.content) > 1000:
            return r.content
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"file {fid} failed after 5 attempts")


def read(name, raw_dir=None):
    fid, sample, wave, nrow = FILES[name]
    local = str(Path(raw_dir) / f"{name}.sas7bdat") if raw_dir else None
    with tempfile.NamedTemporaryFile(suffix=".sas7bdat") as tmp:
        tmp.write(fetch(fid, local))
        tmp.flush()
        d = pd.read_sas(tmp.name, encoding="latin1")
    d.columns = [c.upper() for c in d.columns]
    assert len(d) == nrow and d["MRNO"].is_unique, name
    assert (d["QUESTNUM"] == wave).all(), name
    d["sample"], d["wave"] = sample, wave
    return d


def build(raw_dir=None):
    d = pd.concat([read(f, raw_dir) for f in FILES], ignore_index=True).copy()
    assert not (set(d.loc[d["sample"] == "floor", "MRNO"])
                & set(d.loc[d["sample"] == "ceiling", "MRNO"]))
    ids = {m: i + 1 for i, m in enumerate(sorted(d["MRNO"].unique()))}
    d["id"] = d["MRNO"].map(ids)
    # person-level covariates from the first questionnaire with a value
    d = d.sort_values(["id", "wave"])
    first = lambda s: s.dropna().iloc[0] if s.notna().any() else pd.NA  # noqa: E731
    per = d.groupby("id").agg(
        cov_sample=("sample", "first"),
        cov_gender=("GENDER", first),
        cov_age=("AGE", first),
        cov_education_years=("EDLEVEL", first)).reset_index()
    per["cov_gender"] = per["cov_gender"].map({"Fema": "female", "Male": "male"})
    per["cov_age"] = pd.to_numeric(per["cov_age"]).apply(
        lambda a: int(a) if pd.notna(a) else pd.NA).astype("Int64")
    per["cov_education_years"] = pd.to_numeric(per["cov_education_years"]).astype("Int64")
    tables = {}
    for name, (items, codes, construct) in TABLES.items():
        present = [c for c in items if c in d.columns]
        assert present == items, set(items) - set(present)
        long = d.melt(id_vars=["id", "wave"], value_vars=items, var_name="item",
                      value_name="resp").dropna(subset=["resp"])
        assert (long["resp"] == long["resp"].round()).all(), name
        long["resp"] = long["resp"].astype(int)
        for item, g in long.groupby("item"):
            bad = set(g["resp"]) - set(codes)
            assert not bad, (name, item, bad)
        t = long.merge(per, on="id", how="left", validate="many_to_one")
        t = t[["id", "item", "resp", "wave", "cov_sample", "cov_gender",
               "cov_age", "cov_education_years"]]
        tables[name] = (t, {i: codes for i in items}, {i: construct for i in items})
    return tables


def finish(name, t, pv, cl):
    t = t.sort_values(["id", "wave", "item"]).reset_index(drop=True)
    assert not t.duplicated(["id", "wave", "item"]).any(), name
    if t["id"].nunique() < 100:
        return f"{name}: SKIPPED, {t['id'].nunique()} ids (< 100)"
    checks = run_qc(t, permitted_values=pv, item_constructs=cl)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(
        t, label=name, profile="upload",
        context={"permitted_values": pv, "item_constructs": cl})
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.findings:
        print(f"    [{f.severity}] {name} {f.check}: {f.message}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    return (f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
            f"items={t['item'].nunique()} resp={t['resp'].min()}-{t['resp'].max()}")


def convert(argv) -> None:
    # optional: a directory holding neg1/neg2/pos1/pos2 .sas7bdat already downloaded
    tables = build(*argv[:1])
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
