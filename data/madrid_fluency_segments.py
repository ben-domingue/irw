#!/usr/bin/env python3
# Source: six Mendeley Data deposits of the same student exercise, one per course
#   year, each by that year's class: Complutense University of Madrid (2020/21)
#   and Universidad Autonoma de Madrid (2022/23 to 2025/26, two groups in the
#   last year). People aged 14 to 89 were given verbal fluency tasks and the Boston Naming Test.
#     arrogante_sanchez_2022  https://data.mendeley.com/datasets/f8t67cnsbs/2
#     martin_rey_2023         https://data.mendeley.com/datasets/m5hpw9zfpx/1
#     valcarcel_2024          https://data.mendeley.com/datasets/p9gpnsdzx7/1
#     garcia_perez_2025       https://data.mendeley.com/datasets/tj7mgd6m3m/1
#     ternero_leon_2026       https://data.mendeley.com/datasets/8d7jpvybg2/1
#     delaplaza_2026          https://data.mendeley.com/datasets/tvjkyy4gfp/1
# Licence: CC BY 4.0 on all six (Mendeley Data record, checked 2026-12-24).
# Data: one workbook per deposit, one row per person.
# Sample: 89 to 139 people. One table is under the general floor of 100 and within
#   the 50-person floor for count tables (datastandard.md; Ben, 2026-12-23).
#
# Count tables for the `count` collection (irw#4079), all of one shape:
#
#   <source>_fluency_segments  Six verbal fluency tasks, each scored in four
#       consecutive 15-second segments (24 items): three letters (F, A, S in the
#       first two deposits; P, M, R in the other four) and the categories animals,
#       fruits and tools. resp = words correctly produced in the segment.
#       exposure_sec = 15, from the column names (`F_1-15"`, `F_16-30"`, ...) and
#       the deposit descriptions.
#       item_family = the task: its four segments are one 60-second performance and
#       are not independent.
#
# The deposits' own task totals are not shipped. They equal the sum of the
#   segments in four of the deposits; they differ in 62 person-task pairs (31
#   people) of martin_rey_2023 and 4 pairs of ternero_leon_2026, mostly by one or
#   two words. The segments ship as given.
# Repeated records: in the two 2026 deposits, five records have the same count as
#   an earlier record on at least 20 of the 24 segments (three in
#   ternero_leon_2026, two in delaplaza_2026); no other pair in any deposit agrees
#   on more than 14. The later record of each pair is dropped.
# No record appears in two deposits (checked on all 24 counts).
#
# Covariates: cov_age, cov_gender (as stored), cov_education_years.
# Not shipped: task totals; errors and perseverations per task; the Boston Naming
#   Test (four summary scores per person); verbal repetition and comprehension
#   items (accuracy scores, a different measure).
# Item text: none. The items are task segments.

import io
import itertools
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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "madrid_fluency"
UA = {"User-Agent": "irw-pipeline/1.0"}
ZIP = "https://data.mendeley.com/public-api/zip/"
FAS, PMR = ("F", "A", "S"), ("P", "M", "R")
# source: (Mendeley id, version, sheet, letters, people in file, records dropped,
#          person-task pairs whose stored total is not the segment sum)
SOURCES = {
    "arrogante_sanchez_2022": ("f8t67cnsbs", 2, "Respuestas de formulario 1", FAS, 89, 0, 0),
    "martin_rey_2023": ("m5hpw9zfpx", 1, "dataset", FAS, 111, 0, 62),
    "valcarcel_2024": ("p9gpnsdzx7", 1, "dataset", PMR, 110, 0, 0),
    "garcia_perez_2025": ("tj7mgd6m3m", 1, "Dataset", PMR, 139, 0, 0),
    "ternero_leon_2026": ("8d7jpvybg2", 1, "Dataset", PMR, 135, 3, 4),
    "delaplaza_2026": ("tvjkyy4gfp", 1, "Dataset", PMR, 108, 2, 0),
}
CATEGORIES = ("Animals", "Fruits", "Tools")
SEGMENTS = {"1-15": "s1", "16-30": "s2", "31-45": "s3", "46-60": "s4"}
SECONDS = 15
SAME = 20  # of 24 segment counts
COVS = {"Age": "cov_age", "Gender": "cov_gender", "Education": "cov_education_years"}


def fetch(mid: str, version: int) -> io.BytesIO:
    """Download a deposit's zip (cached) and return its one workbook."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"{mid}_v{version}.zip"
    if not path.exists():
        r = requests.get(f"{ZIP}{mid}/download/{version}", headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    with zipfile.ZipFile(path) as z:
        books = [n for n in z.namelist() if n.lower().endswith(".xlsx")]
        assert len(books) == 1, (mid, z.namelist())
        return io.BytesIO(z.read(books[0]))


def repeats(counts: pd.DataFrame) -> list:
    """Index of every record matching an earlier one on SAME or more segments."""
    k = counts.to_numpy()
    agree = {(a, b): int((k[a] == k[b]).sum())
             for a, b in itertools.combinations(range(len(k)), 2)}
    assert not [n for n in agree.values() if 14 < n < SAME]  # a clear gap
    return sorted({counts.index[b] for (a, b), n in agree.items() if n >= SAME})


def build(mid, version, sheet, letters, n_people, n_drop, n_total_off) -> pd.DataFrame:
    d = pd.read_excel(fetch(mid, version), sheet_name=sheet)
    assert len(d) == n_people and d["ID"].is_unique
    # the seconds mark after each range is typed differently across the deposits
    cols = {}
    for task in letters + CATEGORIES:
        fam = f"letter_{task.lower()}" if task in letters else task.lower()
        for rng, seg in SEGMENTS.items():
            hit = [c for c in d.columns if str(c).rstrip("\"”“'’ ") == f"{task}_{rng}"]
            assert len(hit) == 1, (mid, task, rng, hit)
            cols[hit[0]] = (f"{fam}_{seg}", fam)
    assert len(cols) == 24
    counts = d[list(cols)].apply(pd.to_numeric)
    assert counts.notna().all().all() and (counts % 1 == 0).all().all()
    assert (counts >= 0).all().all()
    off = 0
    for task in letters + CATEGORIES:
        mine = [c for c in cols if str(c).startswith(task + "_")]
        off += int((counts[mine].sum(axis=1) != d[f"{task}_TOTAL"]).sum())
    assert off == n_total_off, (mid, off)

    drop = repeats(counts)
    assert len(drop) == n_drop, (mid, drop)
    if drop:
        print(f"    {mid}: dropped repeated records {d.loc[drop, 'ID'].tolist()}")
    d = d.drop(index=drop)
    d[list(cols)] = counts.drop(index=drop).astype(int)

    t = d.melt(id_vars=["ID", *COVS], value_vars=list(cols), var_name="col",
               value_name="resp").rename(columns={"ID": "id", **COVS})
    t["item"] = t["col"].map(lambda c: cols[c][0])
    t["item_family"] = t["col"].map(lambda c: cols[c][1])
    t["exposure_sec"] = SECONDS
    t = t[["id", "item", "resp", "exposure_sec", *COVS.values(), "item_family"]]
    assert len(t) == (n_people - n_drop) * 24
    return t.sort_values(["id", "item"]).reset_index(drop=True)


def emit(name: str, t: pd.DataFrame) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert len(name) <= 40 and not t.duplicated(["id", "item"]).any()
    assert t["id"].nunique() >= 50  # count-table floor, datastandard.md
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
    for source, spec in SOURCES.items():
        emit(f"{source}_fluency_segments", build(*spec))


if __name__ == "__main__":
    main()
