#!/usr/bin/env python3
# Senegal, Lecture Pour Tous (USAID / Ministry of Education national-language reading program,
# implemented by Chemonics), early grade reading assessment (EGRA) 2018 baseline: grade 1 in
# 216 program schools of Fatick, Kaffrine, Kaolack and Matam, May-June 2018. One to one and
# oral, the assessor scoring each answer right or wrong on a tablet (Tangerine).
# Tables (one per language; items do not link across languages):
#   usaid_2018_lpt_wolof    (957 children)
#   usaid_2018_lpt_pulaar   (656)
#   usaid_2018_lpt_seereer  (553)
# Each holds five subtasks: listening comprehension (5 questions), letter sounds (50, timed),
# familiar words (25, timed), oral reading of a passage (16-20 words, timed) and reading
# comprehension (4 questions on the passage).
#
# Source data: USAID Senegal All Children Reading (Lecture Pour Tous) EGRA 2018 Student
#   Dataset, USAID Development Data Library record igw2-8g2x (licence "Creative Commons
#   Attribution 4.0 International", public; archived page read 2026-12-18:
#   https://web.archive.org/web/20250129175107/https://data.usaid.gov/Basic-Education-/USAID-Senegal-All-Children-Reading-Lecture-Pour-To/igw2-8g2x),
#   file from DataLumos (ICPSR) project 237673 V1, https://doi.org/10.3886/E237673V1, whose
#   download terms (read 2026-12-18) distribute the data "under an Attribution 4.0 Creative
#   Commons License" and ask users not to identify research subjects and to cite the data.
#   Cite: United States Agency for International Development. Senegal USAID Education Data.
#   Ann Arbor, MI: ICPSR [distributor], 2025-09-03. https://doi.org/10.3886/E237673V1
# Built from: senegal_lpt_20261117.zip, national exams collection v1 by Santiago Rivadeneira
#   Quintero (irw#3498), rebuilt cell by cell from the source CSV; per child and subtask the
#   sums equal the source's own subtask scores in 10,829 of 10,830 comparisons.
#
# Design:
#   id         record number in the source CSV (one record per child).
#   item       source column name (oral_read1, ...), unique within a language.
#   resp       1 = right, 0 = wrong, as the assessor scored it. Open oral responses: there is
#              no option and no resp_raw.
#   cov_subtask lc, lsnd, famw, orf, rc.
#   cov_female 1 = female, 0 = male.
# Timed subtasks stop at the time limit or the stop rule: items not reached have no row, so
# missingness depends on speed (long lists have density 0.43-0.70). Reading comprehension is
# given only to children who read part of the passage.

import hashlib
import os
import sys
import zipfile

import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO_ROOT)
from irw_validate._checks import run_qc  # noqa: E402


def qc(df, name):
    """Refuse to write a table that fails any validator check; print the warnings."""
    checks = run_qc(df)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    for c in checks:
        if c.status == "warn":
            print(f"  [qc warn] {name} {c.name}: {c.detail[:160]}")


PKG = os.environ.get(
    "IRW_NATEXAMS_DIR",
    os.path.expanduser("~/Dropbox/projects/irw/oneoff/national-exams-3498/raw"))
ZIP = os.path.join(PKG, "senegal_lpt_20261117.zip")
ZIP_SHA256 = "5569db0d5ade2f35becb562cddfe504131379af17bfafd63b19488e4a8aef65f"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "senegal_lpt/"
LANGS = {"wol": "usaid_2018_lpt_wolof", "fuc": "usaid_2018_lpt_pulaar", "srr": "usaid_2018_lpt_seereer"}
SUBTASKS = ("lc", "lsnd", "famw", "orf", "rc")


def read_pkg(z, name, **kw):
    with z.open(ROOT + name) as fh:
        return pd.read_csv(fh, compression="gzip" if name.endswith(".gz") else None, **kw)


def check_sums(z):
    for line in filter(None, z.read(ROOT + "SHA256SUMS").decode().split("\n")):
        h, f = line.split(maxsplit=1)
        f = f.lstrip("*")
        assert hashlib.sha256(z.read(ROOT + f)).hexdigest() == h, f"checksum fails: {f}"


def convert():
    with open(ZIP, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == ZIP_SHA256, "not the reviewed package"
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        assert set(man.test) == {f"sn_lpt_2018_g01_{l}{s}_f1" for l in LANGS for s in SUBTASKS}
        for lang, name in LANGS.items():
            parts, sex = [], []
            for s in SUBTASKS:
                test = f"sn_lpt_2018_g01_{lang}{s}_f1"
                d = read_pkg(z, f"data/{test}.csv.gz", dtype={"opcion": str, "item": str})
                p = read_pkg(z, f"data/{test}_personas.csv", dtype={"sexo": str})
                assert d.opcion.isna().all() and set(d.resp) <= {0, 1}
                d["subtask"] = s
                parts.append(d)
                sex.append(p[["id", "sexo"]])
            d = pd.concat(parts, ignore_index=True)
            assert not d.duplicated(["id", "item"]).any(), "item names repeat across subtasks"
            sex = pd.concat(sex).drop_duplicates()
            assert sex.id.is_unique
            d = d.merge(sex, on="id", how="left", validate="many_to_one")
            out = pd.DataFrame({
                "id": d.id,
                "item": d.item,
                "resp": d.resp.astype(int),
                "cov_subtask": d.subtask,
                "cov_female": d.sexo.map({"F": 1, "M": 0}).astype("Int64"),
            }).sort_values(["id", "item"])
            os.makedirs(OUT_DIR, exist_ok=True)
            qc(out, name)
            out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
            print(name, len(out), "rows", out.id.nunique(), "children", out.item.nunique(), "items")


if __name__ == "__main__":
    convert()
