#!/usr/bin/env python3
# Espírito Santo (Brazil) state assessments, Secretaria de Estado da Educação (SEDU-ES), with the
# option chosen and the key on every item: Paebes 2025 (grades 5 and 9 and the last year of high
# school, state and municipal schools), Paebes Alfa 2025 (grade 2), and the state network's
# diagnostic assessments ("avaliação diagnóstica") of 2023 (two rounds), 2025 and 2026, grades 3
# to 12. Paper and digital.
# Tables: one per assessment, grade and subject, wave = round:
#   sedu_2023_esdiag_g<03-12>_<subject>  (wave 1 = 2023 first round, 2 = 2023 second round,
#                                         3 = 2025, 4 = 2026; 2025-2026 only for g10 bio)
#   sedu_2025_paebes_g<05|09|12>_<subject>, sedu_2025_paebesalfa_g02_<subject> (one wave)
#   Subject codes as SEDU's: lp Portuguese, mt mathematics, cn natural sciences, geo geography,
#   his history, bio biology, fis physics, qui chemistry. 59 tables.
#
# Source data: SEDU-ES microdata on the state's open data portal, dados.es.gov.br (datasets
#   avaliacao-paebes-20252, avaliacao-paebes-alfa-2025, 1a-e-2a-edicao-da-avaliacao-diagnostica-2023,
#   avaliacao-diagnostica2025, avaliacao-diagnostica-2026), "disponibilizados até o nível de
#   estudantes anonimizados". Licence: CC BY ("Creative Commons Attribution", license_id cc-by on all
#   five records, CKAN API read 2026-12-18). Cite SEDU-ES.
# Built from: brasil_es_20261113.zip, national exams collection v1 by Santiago Rivadeneira Quintero
#   (irw#3498), rebuilt cell by cell from SEDU's files; key = SEDU's RP_GABARITO.
#
# Design:
#   id         a new integer per (round, SEDU student id): the same student across the subjects of
#              one round, never across rounds (2023 has no student id, so its ids are row numbers).
#   item       SEDU's item bank code (e.g. M00108017). Codes are stable (146 recur across grades or
#              assessments, always with the same key); none recurs across rounds within a table.
#   resp       1 if the option chosen equals the key.
#   resp_raw   A-E, "." blank, "*" multiple marks (scored 0).
#   cov_year, cov_round (2023: first or second; else single); cov_booklet = SEDU's booklet;
#   cov_mode = paper or digital; cov_female.
# Left out: the two grade 13 (4th year of technical high school) tests of 2023, under 100 students.
# Caveats from the package: in grade 11 geography and history of 2023 the two rounds' booklet
# groups share no items; two keys look wrong in the source (G001099, P016797) and are kept.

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
ZIP = os.path.join(PKG, "brasil_es_20261113.zip")
ZIP_SHA256 = "7f1acfc6c12c8f18eaa985b5ed52e46ccd406ef12915ea52a69999b0af1768dd"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "brasil_es/"
ROUNDS = ["2023_c1", "2023_c2", "2025_f1", "2026_f1"]
ROUND_NAME = {"c1": "first", "c2": "second", "f1": "single"}
FIRST = {"esdiag": 2023, "paebes": 2025, "paebesalfa": 2025}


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


def load_test(z, t, codes):
    _, prueba, year, grade, subj, form = t.split("_")
    d = read_pkg(z, f"data/{t}.csv.gz", dtype={"id": str, "item": str, "opcion": str})
    it = read_pkg(z, f"data/{t}_items.csv", dtype=str).set_index("item")
    p = read_pkg(z, f"data/{t}_personas.csv", dtype={"id": str, "sexo": str, "forma": str})
    assert not d.duplicated(["id", "item"]).any() and d.opcion.notna().all()
    assert set(d.opcion) <= {"A", "B", "C", "D", "E", ".", "*"}, (t, set(d.opcion))
    assert ((d.opcion == d.item.map(it.clave)).astype(int) == d.resp).all(), t
    d = d.merge(p[["id", "sexo", "forma"]], on="id", how="left", validate="many_to_one")
    d["id"] = codes.get_indexer(prueba + "|" + year + "_" + form + "|" + d.id) + 1
    assert (d.id > 0).all()
    d["wave"] = ROUNDS.index(f"{year}_{form}") + 1 if prueba == "esdiag" else 1
    d["year"], d["round"] = int(year), ROUND_NAME[form]
    return d


def convert():
    assert sha256(ZIP) == ZIP_SHA256, "not the reviewed package"
    os.makedirs(OUT_DIR, exist_ok=True)
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        assert len(man) == 200
        tests = [t for t in man.test if "_g13_" not in t]
        assert len(tests) == 198
        # one id per (assessment, round, SEDU id), shared across subjects
        keys = []
        for t in tests:
            _, prueba, year, _, _, form = t.split("_")
            p = read_pkg(z, f"data/{t}_personas.csv", dtype={"id": str}, usecols=["id"])
            keys.append(prueba + "|" + year + "_" + form + "|" + p.id)
        codes = pd.Index(pd.concat(keys).drop_duplicates().sort_values().to_numpy())
        groups = {}
        for t in tests:
            _, prueba, _, grade, subj, _ = t.split("_")
            groups.setdefault((prueba, grade, subj), []).append(t)
        assert len(groups) == 59
        for (prueba, grade, subj), group_tests in sorted(groups.items()):
            name = f"sedu_{FIRST[prueba]}_{prueba}_{grade}_{subj}"
            d = pd.concat([load_test(z, t, codes) for t in group_tests], ignore_index=True)
            assert not d.duplicated(["id", "item"]).any()
            mode = d.forma.str.rsplit("_", n=1).str[-1]
            assert set(mode) <= {"impressa", "digital"}
            out = pd.DataFrame({
                "id": d.id, "item": d.item, "resp": d.resp.astype(int), "resp_raw": d.opcion,
                "wave": d.wave, "cov_year": d.year, "cov_round": d["round"],
                "cov_booklet": d.forma.where(d.forma.str.contains("_")).str.rsplit("_", n=1).str[0],
                "cov_mode": mode.map({"impressa": "paper", "digital": "digital"}),
                "cov_female": d.sexo.map({"F": 1, "M": 0}).astype("Int64"),
            }).sort_values(["id", "item"])
            qc(out, name)
            out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
            print(name, len(out), "rows", out.id.nunique(), "ids", out.item.nunique(), "items")


if __name__ == "__main__":
    convert()
