#!/usr/bin/env python3
# São Paulo city school network (Secretaria Municipal de Educação, SME-SP): Prova São Paulo, the
# municipal census assessment, 2017-2019, 2021, 2022, 2024 and 2025 (grades 2-9; Portuguese,
# mathematics, and science from grade 3), and Provinha Brasil 2013-2015 (INEP's grade 2 literacy
# and numeracy test, given at the start and at the end of the school year), with the option chosen
# and the key on every item.
# Tables:
#   sme_2017_psp_g<03-09>_{portuguese,math,science} and sme_2018_psp_g02_{portuguese,math} (grade 2
#     starts in 2018) (23 tables; wave = year: 1-7 = 2017, 2018, 2019, 2021, 2022, 2024, 2025)
#   sme_2013_provinha_g02_{portuguese,math} (wave 1-6 = 2013 start, 2013 end, 2014 start, ...)
#
# Source data: Prefeitura de São Paulo open data portal, datasets "microdados-psp"
#   (https://dados.prefeitura.sp.gov.br/dataset/microdados-psp) and "microdados-provinha-brasil"
#   (https://dados.prefeitura.sp.gov.br/dataset/microdados-provinha-brasil). Licence: CC0
#   ("Creative Commons CCZero", license_id cc-zero on both records, CKAN API read 2026-12-18).
# Built from: brasil_sp_20261113.zip (Provinha 2013-2015, Prova São Paulo 2017-2019) and
#   brasil_sp_psp2021_20261113.zip (2021-2025), national exams collection v1 by Santiago
#   Rivadeneira Quintero (irw#3498), rebuilt cell by cell from SME's files. Keys: Provinha, INEP's
#   answer sheets (one INEP erratum fixed, math 2013 start item 15); Prova São Paulo, the key SME
#   scored with, checked student by student against SME's scores.
#
# Design:
#   id         Prova São Paulo: Santiago's per-year record id (the same student across the
#              subjects of one year, not across years) + year x 10^6. Provinha: SME's anonymised
#              student code ("Código EOL anonimizado do estudante", SME's dictionary), the same
#              child at the start and end of a year, + year x 10^10 (not documented as stable
#              across years).
#   item       y<year>_<SME or INEP code> (Provinha: y<year>_<c1|c2>_q<nn>). Codes are not stable
#              across years (in 2017-2018, 186 of 266 recurring codes change key; Provinha numbers
#              q01-q20 by position; SME's 2024 science codes do not identify items), so no item
#              links waves.
#   resp       1 if the option chosen equals the key.
#   resp_raw   A-D; Prova São Paulo "." blank, "*" multiple marks; Provinha "N" no answer, "R"
#              erasure; all scored 0, as the source. Four cells carry undocumented codes, scored 0
#              by SME and kept as published: "-" (three, 2019 grade 6 mathematics) and "b" (one,
#              2022 grade 2 Portuguese).
#   cov_year   calendar year; Provinha cov_sitting = start or end of the school year.
#   cov_booklet booklet (Prova São Paulo: balanced incomplete blocks; Provinha: one booklet).
# Package notes kept: 2023 is not in SME's usable files (no key can be trusted); in 2021 136,088
# cells SME scored against a neighbouring item's key are out (grade 8 maths booklet 6 entirely);
# in 2017 and 2019 SME trimmed blanks at the ends of response strings, so 7,790 ambiguous students
# are out and first-position omission is under-represented. 341 of 5,718 item-tests have another
# option that discriminates better than SME's key; keys are as SME scored. No sex in the source.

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
ZIPS = {"brasil_sp": ("brasil_sp_20261113.zip",
                      "b3b100d186561a0ce490ac9d954f2a53ac376eab3c6d8660a916945511ad404a"),
        "brasil_sp_psp2021": ("brasil_sp_psp2021_20261113.zip",
                              "070091a90a54ccd1375035be98dfa5838b3439b8b05aa0026c2bd06b0fc1e731")}
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
PSP_YEARS = [2017, 2018, 2019, 2021, 2022, 2024, 2025]
PROV_WAVES = [(y, c) for y in (2013, 2014, 2015) for c in ("c1", "c2")]
SUBJ = {"lp": "portuguese", "mat": "math", "mt": "math", "cie": "science"}
CODES = {"provasp": {"A", "B", "C", "D", ".", "*", "-", "b"}, "provinhasp": {"A", "B", "C", "D", "N", "R"}}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def read_pkg(z, root, name, **kw):
    with z.open(root + name) as fh:
        return pd.read_csv(fh, compression="gzip" if name.endswith(".gz") else None, **kw)


def check_sums(z, root):
    for line in filter(None, z.read(root + "SHA256SUMS").decode().split("\n")):
        h, f = line.split(maxsplit=1)
        f = f.lstrip("*")
        assert hashlib.sha256(z.read(root + f)).hexdigest() == h, f"checksum fails: {f}"


def load():
    """Every test of both packages: (prueba, grade, subject) -> list of (wave key, frame)."""
    groups = {}
    for root, (zname, digest) in ZIPS.items():
        path = os.path.join(PKG, zname)
        assert sha256(path) == digest, f"not the reviewed package: {zname}"
        with zipfile.ZipFile(path) as z:
            check_sums(z, root + "/")
            man = read_pkg(z, root + "/", "manifiesto.csv", dtype=str)
            for test in man.test:
                _, prueba, year, grade, subj, form = test.split("_")
                year = int(year)
                d = read_pkg(z, root + "/", f"data/{test}.csv.gz", dtype={"item": str, "opcion": str})
                it = read_pkg(z, root + "/", f"data/{test}_items.csv", dtype=str).set_index("item")
                p = read_pkg(z, root + "/", f"data/{test}_personas.csv", dtype={"forma": str})
                assert not d.duplicated(["id", "item"]).any() and d.opcion.notna().all()
                assert set(d.opcion) <= CODES[prueba], (test, set(d.opcion))
                assert ((d.opcion == d.item.map(it.clave)).astype(int) == d.resp).all(), test
                d = d.merge(p[["id", "forma"]], on="id", how="left", validate="many_to_one")
                if prueba == "provasp":
                    assert d.id.max() < 10**6
                    d["item"] = f"y{year}_" + d.item
                    d["id"] = d.id + year * 10**6
                    d["wave"] = PSP_YEARS.index(year) + 1
                else:
                    assert d.id.max() < 10**10
                    d["item"] = f"y{year}_{form}_" + d.item
                    d["id"] = d.id + year * 10**10
                    d["wave"] = PROV_WAVES.index((year, form)) + 1
                    d["sitting"] = {"c1": "start", "c2": "end"}[form]
                d["year"] = year
                groups.setdefault((prueba, grade, SUBJ[subj]), []).append(d)
    return groups


def convert():
    os.makedirs(OUT_DIR, exist_ok=True)
    groups = load()
    assert len(groups) == 25
    for (prueba, grade, subj), parts in sorted(groups.items()):
        d = pd.concat(parts, ignore_index=True)
        assert not d.duplicated(["id", "item"]).any()
        first = int(d.year.min())               # tables are named by their first year
        if prueba == "provasp":
            name = f"sme_{first}_psp_{grade}_{subj}"
        else:
            name = f"sme_{first}_provinha_{grade}_{subj}"
        out = pd.DataFrame({"id": d.id, "item": d.item, "resp": d.resp.astype(int),
                            "resp_raw": d.opcion, "wave": d.wave, "cov_year": d.year})
        if prueba == "provinhasp":
            out["cov_sitting"] = d.sitting
        out["cov_booklet"] = d.forma
        out = out.sort_values(["id", "item"])
        qc(out, name)
        out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
        print(name, len(out), "rows", out.id.nunique(), "ids", out.item.nunique(), "items",
              sorted(out.cov_year.unique()))


if __name__ == "__main__":
    convert()
