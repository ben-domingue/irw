#!/usr/bin/env python3
# Mexico's national learning assessments by the INEE (Instituto Nacional para la Evaluación de la
# Educación): EXCALE (Exámenes de la Calidad y el Logro Educativos, 2005-2014; preschool, grades 3,
# 6 and 9, and the last grade of upper secondary) and Planea (Plan Nacional para la Evaluación de
# los Aprendizajes, 2015-2018). National samples, paper, rotated booklets. The INEE released the
# items already scored: no option chosen and no key.
# Tables: one per assessment, grade and subject code, wave = year:
#   inee_<first year>_excale_g<grade>_<subject> and inee_<first year>_planea_g<grade>_<subject>
#   (34 tables). Subject codes as the INEE's: esp Spanish, mat mathematics, ee written expression,
#   cn natural sciences, civ civic education, fce civic and ethical education, fc citizenship
#   education (upper secondary), bio biology, geog geography, hist history, lc language and
#   communication, pm mathematical thinking (preschool).
#
# Source data: INEE, "Bases de datos INEE" (https://www.inee.edu.mx/bases-de-datos-inee-2019; the
#   INEE was dissolved in 2019 and the site is gone). Archived page read 2026-12-18:
#   https://web.archive.org/web/20190821163354id_/https://www.inee.edu.mx/bases-de-datos-inee-2019
#   Licence: no named licence. The page says of these databases (EXCALE and Planea included):
#   "Estas bases de datos se encuentran en formatos digitales en línea, y pueden ser usados,
#   reutilizados y redistribuidos por cualquier interesado" ("may be used, reused and redistributed
#   by anyone"). Cite the INEE as the source and say the data were transformed.
# Built from: mexico_20261115.zip, national exams collection v1 by Santiago Rivadeneira Quintero
#   (irw#3498), rebuilt cell by cell from the INEE's files (archived copies).
#
# Design:
#   id         Santiago's row id within a test + year x 10^7 (students cannot be linked across
#              tests or years).
#   item       y<year>_<INEE code>. Codes recur across years within an assessment and subject
#              (e.g. EXCALE grade 9 fce SCA_02: p = .28 in 2008, .68 in 2012), but they are block
#              positions, not item identities, so no item links waves.
#   resp       the INEE's score: 0/1, or partial credit in preschool, written expression (ee) and
#              some Planea items.
#   cov_year   calendar year; cov_form = the pattern of items a student saw (the source booklet,
#              ID_INSTR, is not in the package); cov_female (7,747 missing).
# "Not reached": where the INEE coded it (code 5, or 95 in two Planea editions) it has no row; in
# other editions it is inside the 0 (the package's Spanish documentation lists which). Preschool 2011
# item EMC_03 (0 correct of 3,645) looks like a source error and is kept as published.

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
ZIP = os.path.join(PKG, "mexico_20261115.zip")
ZIP_SHA256 = "4006b2516ba3399870b0038f04a4af665ad81c8078b8b6ee5d69165dbcb069b4"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "mexico/"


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
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        assert len(man) == 60
        groups = {}
        for test in man.test:
            _, prueba, year, grade, subj, _ = test.split("_")
            groups.setdefault((prueba, grade, subj), []).append((int(year), test))
        assert len(groups) == 34
        for (prueba, grade, subj), tests in sorted(groups.items()):
            years = sorted(y for y, _ in tests)
            name = f"inee_{years[0]}_{prueba}_{grade}_{subj}"
            parts = []
            for year, test in sorted(tests):
                d = read_pkg(z, f"data/{test}.csv.gz", dtype={"item": str, "opcion": str})
                p = read_pkg(z, f"data/{test}_personas.csv", dtype={"sexo": str, "forma": str})
                assert d.opcion.isna().all() and not d.duplicated(["id", "item"]).any()
                assert d.id.max() < 10**7
                d = d.merge(p[["id", "sexo", "forma"]], on="id", how="left", validate="many_to_one")
                d["item"] = f"y{year}_" + d.item
                d["id"] = d.id + year * 10**7
                d["wave"] = years.index(year) + 1
                d["year"] = year
                parts.append(d)
            d = pd.concat(parts, ignore_index=True)
            out = pd.DataFrame({
                "id": d.id, "item": d.item, "resp": d.resp.astype(int), "wave": d.wave,
                "cov_year": d.year, "cov_form": d.forma,
                "cov_female": d.sexo.map({"F": 1, "M": 0}).astype("Int64"),
            }).sort_values(["id", "item"])
            qc(out, name)
            out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
            print(name, len(out), "rows", out.id.nunique(), "students", out.item.nunique(), "items", years)


if __name__ == "__main__":
    convert()
