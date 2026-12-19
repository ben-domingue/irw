#!/usr/bin/env python3
# Prova Nacional Docente (PND) 2025, INEP: the national exam INEP and the Ministry of Education
# created in 2025 for states and municipalities to hire public school teachers; in 2025 the same
# instrument as the Enade for teacher-education graduates (Enade das Licenciaturas). 30 common items
# (Formação Geral Docente, general teaching knowledge) plus 50 field items for each of 17 teacher-
# education fields, 4 options, paper. Main sitting 26 October 2025 (four booklets, same items) and a
# re-sitting 30 November 2025 (booklet 5, different items).
# Tables (one per subject, linked by id; wave = sitting):
#   inep_2025_pnd_fg           the common general-teaching items, everyone who sat them
#   inep_2025_pnd_cg<CO_GRUPO> the field items of one field (17 tables), named by INEP's area code
#                              CO_GRUPO (e.g. cg2001). Field names (in the dictionary descriptions)
#                              come from Santiago's code list of 2026-12-19 (INEP's data dictionary).
#
# Source data: INEP, Microdados da Prova Nacional Docente 2025,
#   https://download.inep.gov.br/microdados/microdados_pnd_2025.rar, linked from
#   https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/pnd (read 2026-12-18).
#   Licence: CC BY-ND 3.0, the label of every INEP table (irw#3498): the footer of that page reads
#   "Todo o conteúdo deste site está publicado sob a licença Creative Commons Atribuição-SemDerivações
#   3.0 Não Adaptada"; long format is not a derivative (2026-11-05 ruling). Cite: Instituto Nacional de
#   Estudos e Pesquisas Educacionais Anísio Teixeira. Microdados da Prova Nacional Docente, PND 2025.
#   Brasília: Inep, 2025.
# Built from: brasil_pnd_20261115.zip, national exams collection v1 by Santiago Rivadeneira Quintero
#   (irw#3498), rebuilt cell by cell from INEP's file; every cell agrees with INEP's own scored
#   response, and keys match 10 official final answer keys (800 of 800 positions).
#
# Design:
#   id         Santiago's id, unique across the three populations and both sittings; the same id in
#              the fg table and a field table is the same person (the full 80-item exam).
#   wave       1 = main sitting, 2 = re-sitting. Re-sitting items are different items, so they are
#              prefixed c2_ (c2_fg01 is not fg01).
#   item       fg01-fg30 (the same item in every field and population, main sitting); ceNN (the same
#              item across the populations of one field).
#   resp       1 if the option chosen equals INEP's final key; resp_raw A-D, "." blank, "*" multiple
#              marks (scored 0).
#   cov_group  student (final-year students, pndconc), graduate (pndgeral), other_field (final-year
#              students who sat another field's exam, pndoutra).
#   cov_booklet INEP's booklet (1-4 main sitting, 5 re-sitting).
# Items voided or dropped by INEP are not in the package; three common items (fg02, fg03, fg15) were
# removed from the main sitting because they do not work as items (most choose a non-key option).
# Re-sitting field tests with fewer than 20 persons (23 tests, 133 persons) are not in the package;
# those persons are still in the fg table. Three constant items remain in two small re-sitting
# tests. No essay, scores, sex or questionnaire (INEP's files cannot be linked by person).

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
ZIP = os.path.join(PKG, "brasil_pnd_20261115.zip")
ZIP_SHA256 = "ed9c373171c1123ebb1cc0976a1a21b7d72dbec2bd2b9390b8aa64de97431ca3"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "brasil_pnd/"
GROUP = {"pndconc": "student", "pndgeral": "graduate", "pndoutra": "other_field"}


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


def load_test(z, test):
    _, pop, _, _, subj, sitting = test.split("_")
    d = read_pkg(z, f"data/{test}.csv.gz", dtype={"item": str, "opcion": str})
    it = read_pkg(z, f"data/{test}_items.csv", dtype=str).set_index("item")
    p = read_pkg(z, f"data/{test}_personas.csv", dtype={"cuadernillo": str})
    assert not d.duplicated(["id", "item"]).any() and d.opcion.notna().all()
    assert set(d.opcion) <= {"A", "B", "C", "D", ".", "*"}, (test, set(d.opcion))
    assert ((d.opcion == d.item.map(it.clave)).astype(int) == d.resp).all(), test
    d = d.merge(p[["id", "cuadernillo"]], on="id", how="left", validate="many_to_one")
    if sitting == "c2":
        d["item"] = "c2_" + d.item
    d["wave"] = {"c1": 1, "c2": 2}[sitting]
    d["group"] = GROUP[pop]
    return d


def convert():
    assert sha256(ZIP) == ZIP_SHA256, "not the reviewed package"
    os.makedirs(OUT_DIR, exist_ok=True)
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        assert len(man) == 78
        groups = {}
        for test in man.test:
            groups.setdefault(test.split("_")[4], []).append(test)
        assert len(groups) == 18
        for subj, group_tests in sorted(groups.items()):
            name = f"inep_2025_pnd_{subj}"
            d = pd.concat([load_test(z, t) for t in group_tests], ignore_index=True)
            assert not d.duplicated(["id", "item"]).any()
            out = pd.DataFrame({
                "id": d.id, "item": d.item, "resp": d.resp.astype(int), "resp_raw": d.opcion,
                "wave": d.wave, "cov_group": d.group, "cov_booklet": d.cuadernillo,
            }).sort_values(["id", "item"])
            qc(out, name)
            out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
            print(name, len(out), "rows", out.id.nunique(), "persons", out.item.nunique(), "items")


if __name__ == "__main__":
    convert()
