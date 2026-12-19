#!/usr/bin/env python3
# ENADE (Exame Nacional de Desempenho dos Estudantes), INEP: Brazil's national exam of higher-
# education students, every edition from 2004 to 2023 (none in 2020). Each edition tests the fields
# of that year's cycle (each field recurs about every three years): a general-education section
# common to every field (Formação Geral, fg) and a field-specific section for each area (Componente
# Específico), named by INEP's area code CO_GRUPO. Multiple choice (five options; some two-option
# true/false items in 2004 to 2006; a few four-option items), paper. The essay items are not here.
# Tables (138):
#   inep_2004_enade_fg                the general-education items, every edition (wave = edition)
#   inep_<year>_enade_cg<CO_GRUPO>    the field items of one area (137 tables), named by the first
#                                     edition in the table and INEP's area code. Field names (in
#                                     the dictionary descriptions) come from INEP's data dictionary
#                                     of the latest edition with the code, via Santiago's code list
#                                     of 2026-12-19. The engineering groups 57-64 (2005, 2008) are not
#                                     the same areas as the four-digit engineering codes from 2011.
#
# Source data: INEP, Microdados do Enade 2004 to 2023, the LGPD versions of the files, e.g.
#   https://download.inep.gov.br/microdados/microdados_enade_2004_LGPD.zip (one zip per edition;
#   every URL, download time and raw SHA-256 is in the package's manifiesto.csv), linked from
#   https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enade.
#   Licence: CC BY-ND 3.0, the label of every INEP table (irw#3498): the gov.br footer reads "Todo o
#   conteúdo deste site está publicado sob a licença Creative Commons Atribuição-SemDerivações 3.0
#   Não Adaptada" (the dados.gov.br record says CC BY; the more restrictive is carried); long format
#   is not a derivative (2026-11-05 ruling). Cite: Instituto Nacional de Estudos e Pesquisas
#   Educacionais Anísio Teixeira. Microdados do Exame Nacional de Desempenho dos Estudantes (Enade).
#   Brasília: Inep.
# Built from: brasil_enade_20261115.zip, national exams collection v1 by Santiago Rivadeneira
#   Quintero (irw#3498), rebuilt cell by cell from INEP's files with two independent checks; every
#   cell agrees with INEP's own correct/incorrect field, and keys were checked against INEP's
#   published answer sheets. Santiago confirmed the raw files are INEP's current downloads.
#
# Design:
#   id         cov_year x 10^6 + Santiago's id, which is the record number in that edition's INEP
#              file (at most 760,959). In an edition, one INEP row holds a student's fg and field
#              answers, so the same id in the fg table and a field table is the same student (checked
#              2026-12-19: no student is in two field tests of an edition, graduating and first-year
#              ids never collide, and 99.4 to 99.99% of a year's field takers are in its fg rows; the
#              package leaves a student out of a section with no answer vector or no mark in it).
#              ids never link editions.
#   wave       edition, in order, within each table (the fg table: 1 = 2004 ... 19 = 2023).
#   item       y<year>_fgNN, y<year>_ceNN: INEP's position in the section, prefixed by the edition,
#              since the items change every edition (fg items with the same code in 2005 and 2006 have
#              different keys). In a field edition with more than one form (track, a specialisation
#              block; 2004, 2005, 2008, 2009), the form is added, y2008_f2_ce12, because the same
#              position can be a different question in another form; items common to all forms are
#              therefore split by form too. Graduating and first-year students of an edition sat the
#              same items with the same keys (the script asserts it).
#   resp       1 if the option chosen equals INEP's final key (the package's resp; asserted).
#   resp_raw   the option as INEP records it: A-E, V/F (verdadeiro/falso items), "." blank, "*"
#              multiple marks, and "Z", which INEP's 2004 to 2009 files use without documenting it
#              (45,054 cells, mostly a single item of a student; 2006 has no "." at all, so there it
#              most likely stands for a blank). All three are scored 0, as INEP scores them.
#   cov_group  graduating (concluintes), first_year (ingressantes, sat the exam 2004 to 2009), mixed
#              (2010, when INEP's file does not separate the two).
#   cov_year   edition.
#   cov_track  form within the edition (1, 2, ...), only in the tables of fields that had forms.
# Not here: items annulled, excluded by INEP (negative biserial) or not applicable; persons absent or
#   with no answer vector (Santiago's discards are listed in enade_resumen.csv); the 17 fields
#   with fewer than 100 persons in all (all 2011: cg5707-cg5712, cg5903-cg5906, cg6006-cg6011,
#   cg6210-cg6213, cg6309, cg6404; 11,571 cells); their students' fg rows are kept. No sex in
#   INEP's files of any edition; no scores or questionnaire.
# Caveats: omission is not comparable across editions (no blanks in 2006; in 2004 to 2007 students who
#   left blanks are under-represented); in Engenharia II 2008 students chose 4 of 20 questions, so
#   its forms are self-selected groups. Keys of 2004, 2005 and 2008 were deduced from INEP's own
#   scoring where INEP's key string is misaligned (flagged in the package's _items.csv).
#
# Tables are written one edition at a time (the fg table has 53M rows), sorted by wave, id, item.

import hashlib
import os
import sys
import zipfile

import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO_ROOT)
from irw_validate._checks import run_qc  # noqa: E402


def qc(df, name):
    """Refuse to write a table (here one wave of it) that fails any validator check."""
    checks = run_qc(df)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    for c in checks:
        if c.status == "warn" and not c.name.startswith(("imputed_values", "multi_scale")):
            print(f"  [qc warn] {name} {c.name}: {c.detail[:160]}")


PKG = os.environ.get(
    "IRW_NATEXAMS_DIR",
    os.path.expanduser("~/Dropbox/projects/irw/oneoff/national-exams-3498/raw"))
ZIP = os.path.join(PKG, "brasil_enade_20261115.zip")
ZIP_SHA256 = "1444b496fee8e3fd1dbc2b8ca969314d58f138a4fd7fce4f5d8d35eb6425b163"
OUT_DIR = os.environ.get("IRW_OUT_DIR", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "automated_finding", "irw_output"))
ROOT = "brasil/"
GROUP = {"enade": "graduating", "enadeing": "first_year", "enadeic": "mixed"}
CODES = set("ABCDEVF") | {".", "*", "Z"}
MIN_PERSONS = 100
N_TESTS, N_CELLS, N_DROPPED_CELLS = 730, 199_889_022, 11_571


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
        dig = hashlib.sha256()
        with z.open(ROOT + f) as fh:
            for chunk in iter(lambda: fh.read(1 << 24), b""):
                dig.update(chunk)
        assert dig.hexdigest() == h, f"checksum fails: {f}"


def load_test(z, test, multi_form):
    _, pop, year, _, subj, form = test.split("_")
    d = read_pkg(z, f"data/{test}.csv.gz", dtype={"item": str, "opcion": str},
                 keep_default_na=False)
    it = read_pkg(z, f"data/{test}_items.csv", dtype=str, keep_default_na=False).set_index("item")
    assert (it.tipo == "opcion_multiple").all() and (it.max_puntos == "1").all(), test
    assert not d.duplicated(["id", "item"]).any(), test
    assert set(d.opcion) <= CODES, (test, set(d.opcion) - CODES)
    assert ((d.opcion == d.item.map(it.clave)).astype(int) == d.resp).all(), test
    assert d.id.max() < 10 ** 6, test
    prefix = f"y{year}_" + (f"{form}_" if multi_form else "")
    return pd.DataFrame({
        "id": int(year) * 10 ** 6 + d.id, "item": prefix + d.item, "resp": d.resp.astype(int),
        "resp_raw": d.opcion, "cov_group": GROUP[pop], "cov_year": int(year),
        "cov_track": int(form[1:])}), it.clave.rename(lambda i: prefix + i)


def convert():
    assert sha256(ZIP) == ZIP_SHA256, "not the reviewed package"
    os.makedirs(OUT_DIR, exist_ok=True)
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        assert len(man) == N_TESTS and man.celdas.astype(int).sum() == N_CELLS
        man["year"] = man.anno.astype(int)
        persons = man.groupby("materia").personas.apply(lambda s: s.astype(int).sum())
        keep = persons[persons >= MIN_PERSONS].index
        dropped = man[~man.materia.isin(keep)]
        assert len(keep) == 138 and dropped.celdas.astype(int).sum() == N_DROPPED_CELLS
        assert set(dropped.anno) == {"2011"}
        print("dropped (under", MIN_PERSONS, "persons):", " ".join(sorted(set(dropped.materia))))
        nforms = man.groupby(["materia", "anno"]).forma.nunique()
        written = 0
        for subj in sorted(keep, key=lambda s: (s != "fg", s)):
            m = man[man.materia == subj]
            years = sorted(m.year.unique())
            name = f"inep_{years[0]}_enade_{subj}"
            assert len(name) + len("_nom") <= 40, name
            has_track = (nforms.loc[subj] > 1).any()
            path = os.path.join(OUT_DIR, name + ".csv")
            n = 0
            for wave, year in enumerate(years, start=1):
                multi = nforms.loc[(subj, str(year))] > 1
                parts, keys = [], {}
                for test in m[m.year == year].test:
                    d, k = load_test(z, test, multi)
                    for i, v in k.items():  # same items and keys for every group of an edition
                        assert keys.setdefault(i, v) == v, (test, i)
                    parts.append(d)
                d = pd.concat(parts, ignore_index=True)
                assert not d.duplicated(["id", "item"]).any(), (name, year)
                d.insert(4, "wave", wave)
                if not has_track:
                    d = d.drop(columns="cov_track")
                d = d.sort_values(["id", "item"])
                qc(d, f"{name} wave {wave}")
                d.to_csv(path, index=False, mode="w" if wave == 1 else "a", header=wave == 1)
                n += len(d)
                del d, parts
            written += n
            print(name, n, "rows", len(years), "editions", "(tracks)" if has_track else "")
        assert written == N_CELLS - N_DROPPED_CELLS, written
        print("total", written, "cells")


if __name__ == "__main__":
    convert()
