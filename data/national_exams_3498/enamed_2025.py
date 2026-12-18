#!/usr/bin/env python3
# Enamed 2025, Brazil's national exam of medical training (INEP), first edition, 19 October
# 2025: 100 four-option multiple-choice items, two booklets with the same items in a different
# order, paper-based.
# Table: enamed_2025
#
# Source data: INEP, Microdados do Enamed 2025,
#   https://download.inep.gov.br/microdados/microdados_enamed_2025.zip (the live file,
#   Last-Modified 14 May 2026; INEP updated it in April 2026). Licence: CC BY-ND 3.0, the
#   label agreed for every INEP table in the collection (irw#3498; the gov.br footer says CC
#   BY-ND 3.0, the dados.gov.br record says CC0; the more restrictive is carried). Long
#   format is not a derivative under the 2026-11-05 ruling. Cite INEP as the source.
# Built from: brasil_enamed_20261115.zip, national exams collection v1 by Santiago
#   Rivadeneira Quintero (irw#3498), rebuilt cell by cell from INEP's file; key equal to
#   INEP's final official answer sheet.
#
# Design (one table, two populations taking the same 90 scored items):
#   id         record number in INEP's file, + 100,000 for cov_group "graduate" (the two
#              populations come from separate INEP rows and their numbers overlap). INEP
#              splits its files so that persons cannot be joined to other files.
#   item       q001-q100 as numbered in booklet 1; the 90 items INEP scored (7 annulled and 3
#              dropped in INEP's IRT step are left out).
#   resp       1 if the chosen option equals INEP's final official key.
#   resp_raw   option chosen, A-D; "." = blank, "*" = multiple marks, both scored 0.
#   cov_group  student (medical students finishing their degree, 39,254) or graduate (INEP's
#              "demais participantes": graduated physicians taking it for residency, 49,768).
#   cov_booklet cad1 or cad2 (same items, different order).
# No person covariates in INEP's file.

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
ZIP = os.path.join(PKG, "brasil_enamed_20261115.zip")
ZIP_SHA256 = "6a8819ff4bf7262875e45c603d9f4c48325a11c3f4dcbc683d77d4e7a1171ef7"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "brasil/"
NAME = "enamed_2025"
GROUPS = {"br_enamed_2025_g00_med_f1": ("student", 0),
          "br_enameddemais_2025_g00_med_f1": ("graduate", 100_000)}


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
    parts, keys = [], []
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        assert set(man.test) == set(GROUPS)
        for test, (group, offset) in GROUPS.items():
            d = read_pkg(z, f"data/{test}.csv.gz", dtype={"opcion": str, "item": str})
            p = read_pkg(z, f"data/{test}_personas.csv", dtype={"forma": str})
            keys.append(read_pkg(z, f"data/{test}_items.csv", dtype=str).set_index("item").clave)
            assert not d.duplicated(["id", "item"]).any() and d.opcion.notna().all()
            assert set(d.opcion) <= {"A", "B", "C", "D", ".", "*"}
            assert (d.loc[d.opcion.isin([".", "*"]), "resp"] == 0).all()
            assert d.id.max() < 100_000 and set(p.forma) == {"cad1", "cad2"}
            d = d.merge(p[["id", "forma"]], on="id", how="left", validate="many_to_one")
            d["id"] = d["id"] + offset
            d["group"] = group
            parts.append(d)
    assert keys[0].equals(keys[1]), "the two populations must share items and keys"
    d = pd.concat(parts, ignore_index=True)
    assert not d.duplicated(["id", "item"]).any()
    out = pd.DataFrame({
        "id": d.id,
        "item": d.item,
        "resp": d.resp.astype(int),
        "resp_raw": d.opcion,
        "cov_group": d.group,
        "cov_booklet": d.forma,
    }).sort_values(["id", "item"])
    os.makedirs(OUT_DIR, exist_ok=True)
    qc(out, NAME)
    out.to_csv(os.path.join(OUT_DIR, NAME + ".csv"), index=False)
    print(NAME, len(out), "rows", out.id.nunique(), "examinees", out.item.nunique(), "items")


if __name__ == "__main__":
    convert()
