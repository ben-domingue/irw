#!/usr/bin/env python3
# Italy's national tests by INVALSI (Istituto nazionale per la valutazione del sistema educativo di
# istruzione e di formazione): Italian and mathematics, paper-based, open sample microdata. Grades 2
# and 5, 2013-2026 (no 2020); grades 8 and 10, 2013-2017 (from 2018 those grades are computer-based,
# with no item-level open data).
# Tables: one per grade and subject, wave = year (8 tables):
#   invalsi_2013_g<02|05|08|10>_<italian|math>
#
# Source data: INVALSI Servizio Statistico, open data archive, the "Micro-data Sample Gxx" pages
#   (https://serviziostatistico.invalsi.it/en/archivi-dati/?_invalsi_ss_data_collective=open-data),
#   CSV files only (no registration). Licence, stated by INVALSI on every dataset page (read
#   2026-12-19, e.g. https://serviziostatistico.invalsi.it/en/download/197/microdati-campione-g02-2012-13/):
#   "All data produced by INVALSI and found in this section are released under a Creative Commons
#   (CC BY 4.0 IT)", linking https://creativecommons.org/licenses/by/4.0/deed.it. Attribution:
#   "Fonte: elaborazione su dati INVALSI - Servizio Statistico".
# Built from: italia_20261115.zip, national exams collection v1 by Santiago Rivadeneira Quintero
#   (irw#3498), built from INVALSI's two matrices per test (scored 0/1 and recoded options); the
#   keys match INVALSI's official answer sheets in 1,352 of 1,352 items checked.
#
# Design:
#   id         Santiago's row id within a test + year x 10^6 (students are a fresh sample each
#              year and cannot be linked across tests or years).
#   item       y<year>_<INVALSI code> (e.g. y2013_A1_a). Codes are positions in that year's
#              booklet (INVALSI writes a new test each year; the package marks no anchors), so no
#              item links waves.
#   resp       INVALSI's 0/1 score. Multiple-choice: 1 exactly when the option equals the key.
#              Other items (942 already scored in the source, open or closed not documented; 193
#              aggregates of several parts, whose parts are not separate items) as INVALSI scored.
#   resp_raw   INVALSI's option code on multiple-choice items: 1-4 (= A-D; 5 and 6 on items with
#              more options; named options such as Si/No are coded by position), 9 no answer, 7
#              invalid; 9 and 7 score 0. On the other items, 9 and 7 where the source gives them,
#              else empty. 2,858 multiple-choice cells have no option in the recoded matrix, all
#              in 2014 (grade 5 mathematics and grade 10 Italian): their score is INVALSI's from the
#              0/1 matrix (1,727 of them 1) and resp_raw is empty.
#   cov_year   calendar year the test was sat (school year 2012-13 = 2013); cov_female.
# One form per test (density 1).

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
        if c.status == "warn" and not c.name.startswith(("imputed_values", "multi_scale")):
            print(f"  [qc warn] {name} {c.name}: {c.detail[:160]}")


PKG = os.environ.get(
    "IRW_NATEXAMS_DIR",
    os.path.expanduser("~/Dropbox/projects/irw/oneoff/national-exams-3498/raw"))
ZIP = os.path.join(PKG, "italia_20261115.zip")
ZIP_SHA256 = "1bd7d99d5e6926df1c523b01c1a9b858c7a942587fffddb84213a015a046caa4"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "italia/"
SUBJ = {"ita": "italian", "mat": "math"}
CODES_MC = {"1", "2", "3", "4", "5", "6", "7", "9"}
CODES_OTHER = {"7", "9"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def read_pkg(z, name, **kw):
    with z.open(ROOT + name) as fh:
        return pd.read_csv(fh, compression="gzip" if name.endswith(".gz") else None, **kw)


def check_sums(z):
    for line in filter(None, z.read(ROOT + "SHA256SUMS").decode().split("\n")):
        h, f = line.split(maxsplit=1)
        f = f.lstrip("*")
        assert hashlib.sha256(z.read(ROOT + f)).hexdigest() == h, f"checksum fails: {f}"


def convert():
    assert sha256(ZIP) == ZIP_SHA256, "not the reviewed package"
    os.makedirs(OUT_DIR, exist_ok=True)
    total = 0
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        assert len(man) == 72
        groups = {}
        for test in man.test:
            _, _, year, grade, subj, form = test.split("_")
            assert form == "f1"
            groups.setdefault((grade, subj), []).append((int(year), test))
        assert len(groups) == 8
        for (grade, subj), tests in sorted(groups.items()):
            years = sorted(y for y, _ in tests)
            name = f"invalsi_{years[0]}_{grade}_{SUBJ[subj]}"
            parts = []
            for year, test in sorted(tests):
                d = read_pkg(z, f"data/{test}.csv.gz", dtype={"item": str, "opcion": str})
                it = read_pkg(z, f"data/{test}_items.csv", dtype={"item": str, "clave": str}).set_index("item")
                p = read_pkg(z, f"data/{test}_personas.csv", dtype={"sexo": str})
                assert not d.duplicated(["id", "item"]).any() and d.id.max() < 10**6
                assert d.resp.isin([0, 1]).all() and (it.max_puntos == 1).all()
                mc = d.item.map(it.tipo).eq("opcion_multiple")
                assert set(d.opcion[mc].dropna()) <= CODES_MC, (test, set(d.opcion[mc].dropna()))
                assert set(d.opcion[~mc].dropna()) <= CODES_OTHER, (test, set(d.opcion[~mc].dropna()))
                assert (d.resp[d.opcion.isin(["7", "9"])] == 0).all(), test
                assert set(p.sexo.dropna()) <= {"F", "M"}, test
                has = mc & d.opcion.notna()
                assert ((d.opcion[has] == d.item[has].map(it.clave)).astype(int) == d.resp[has]).all(), test
                if year != 2014:
                    assert d.opcion[mc].notna().all(), test
                d = d.merge(p[["id", "sexo"]], on="id", how="left", validate="many_to_one")
                d["item"] = f"y{year}_" + d.item
                d["id"] = d.id + year * 10**6
                d["wave"] = years.index(year) + 1
                d["year"] = year
                parts.append(d)
            d = pd.concat(parts, ignore_index=True)
            out = pd.DataFrame({
                "id": d.id, "item": d.item, "resp": d.resp.astype(int), "resp_raw": d.opcion,
                "wave": d.wave, "cov_year": d.year,
                "cov_female": d.sexo.map({"F": 1, "M": 0}).astype("Int64"),
            }).sort_values(["id", "item"])
            qc(out, name)
            out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
            total += len(out)
            print(name, len(out), "rows", out.id.nunique(), "students", out.item.nunique(), "items", years)
    assert total == man.celdas.astype(int).sum(), total
    print("total", total)


if __name__ == "__main__":
    convert()
