#!/usr/bin/env python3
# ENCCEJA 2013, 2014 and 2017 (Exame Nacional para Certificação de Competências de Jovens e
# Adultos, INEP, Nacional Regular): the editions before the warehouse's encceja_2018 onward,
# built to the same layout as data/encceja.py so the family pools by year.
# Tables: encceja_<year>_ef_{lp,hg,ma,ci} for 2013, 2014 and 2017 (lower-secondary
#         certification) and encceja_2017_em_{lc,ch,mt,cn} (upper-secondary), 16 tables,
#         each with a nominal companion <table>_nom (resp_raw renamed to text), as encceja.py
#         writes them.
#
# Source data: INEP, Microdados do Encceja 2013 / 2014 / 2017,
#   https://download.inep.gov.br/microdados/microdados_encceja_<year>.zip, linked from
#   https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/encceja (read
#   2026-12-18). Licence: CC BY-ND 3.0, the label of every INEP table (irw#3498, and the
#   published encceja_2018+ tables): gov.br footer "Todo o conteúdo deste site está publicado sob
#   a licença Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada"; long format is not a
#   derivative (2026-11-05 ruling). Cite INEP.
# Built from: brasil_encceja_20261116.zip, national exams collection v1 by Santiago Rivadeneira
#   Quintero (irw#3498), rebuilt cell by cell from INEP's zips; keys equal INEP's official answer
#   key PDFs in 480 of 480 positions.
#
# Design, as data/encceja.py:
#   id         Santiago's integer, assigned in random order, the same person across the areas of
#              one year and level; it cannot be mapped back to INEP's masked NU_INSCRICAO and does
#              not link years (neither does the encceja_2018+ id).
#   item       INEP's CO_ITEM, which recurs across ENCCEJA years.
#   resp       1 if the letter marked equals INEP's key, else 0.
#   resp_raw   A-D, "." blank, "*" invalid (double) mark, the warehouse's coding. In 2013 and 2014
#              INEP writes blank as "*" and an invalid mark as "N"; they are recoded here to "." and
#              "*" so the family reads one way (INEP's 2017+ coding).
#   resp_miss  "omitted" where resp_raw is "." (scored 0), as encceja.py.
#   position   item position in the booklet (INEP's position in TX_RESPOSTAS).
#   booklet    INEP's CO_PROVA (one booklet per year, level and area).
# Differences from encceja.py, both from the package:
#   - Who is in: candidates present in the area with at least one A-D mark. encceja.py keeps every
#     candidate INEP flags present; the 9,271 person-tests left out here (entirely blank, or only
#     invalid marks) would all be resp 0. 2014 has no presence variable; TP_SIT_PROVA 0/1 is used.
#   - Items: five 2013 items INEP annulled (key "X") are out; eight items INEP dropped from its
#     IRT calibration (7 in 2014, 1 in 2017) stay in, as encceja.py keeps 2018's. Two of them
#     (56852 and 57995, 2014) run against ability.
# No covariates, as the rest of the family.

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
        if c.status == "warn" and c.name not in ("imputed_values", "cov_prefix"):
            print(f"  [qc warn] {name} {c.name}: {c.detail[:160]}")


PKG = os.environ.get(
    "IRW_NATEXAMS_DIR",
    os.path.expanduser("~/Dropbox/projects/irw/oneoff/national-exams-3498/raw"))
ZIP = os.path.join(PKG, "brasil_encceja_20261116.zip")
ZIP_SHA256 = "5d4e98b5d91bc157cf02d5938d2d9e8825129962d84ce20a6a6af2d821ef3dee"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "brasil_encceja/"
LEVEL = {"g09": "ef", "g12": "em"}
RECODE_OLD = {"*": ".", "N": "*"}          # 2013, 2014: INEP's blank and invalid codes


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
        h = hashlib.sha256()
        for chunk in iter(lambda: fh.read(1 << 24), b""):
            h.update(chunk)
        assert h.hexdigest() == ZIP_SHA256, "not the reviewed package"
    os.makedirs(OUT_DIR, exist_ok=True)
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        assert len(man) == 16
        for test in man.test:
            _, _, year, grade, area, _ = test.split("_")
            name = f"encceja_{year}_{LEVEL[grade]}_{area}"
            d = read_pkg(z, f"data/{test}.csv.gz", dtype={"opcion": str, "item": str})
            it = read_pkg(z, f"data/{test}_items.csv", dtype=str)
            p = read_pkg(z, f"data/{test}_personas.csv", dtype={"cuadernillo": str})
            assert it.posicion.str.fullmatch(r"\d+").all() and it.item.is_unique
            assert p.cuadernillo.nunique() == 1 and p.cuadernillo.notna().all()
            raw = d.opcion
            if year in ("2013", "2014"):
                assert set(raw) <= {"A", "B", "C", "D", "*", "N"}
                raw = raw.replace(RECODE_OLD)
            assert set(raw) <= {"A", "B", "C", "D", ".", "*"} and not d.duplicated(["id", "item"]).any()
            key = d.item.map(it.set_index("item").clave)
            assert key.isin(list("ABCD")).all()
            assert ((raw == key).astype(int) == d.resp).all(), f"{test}: resp is not option == key"
            out = pd.DataFrame({
                "id": d.id,
                "item": d.item,
                "resp": d.resp.astype(int),
                "resp_raw": raw,
                "resp_miss": raw.eq(".").map({True: "omitted", False: None}),
                "position": d.item.map(it.set_index("item").posicion).astype(int),
                "booklet": p.cuadernillo.iloc[0],
            }).sort_values(["id", "position"], kind="stable")
            qc(out, name)
            out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
            out.drop(columns="resp_miss").rename(columns={"resp_raw": "text"}).to_csv(
                os.path.join(OUT_DIR, name + "_nom.csv"), index=False)
            print(name, len(out), "rows", out.id.nunique(), "candidates", out.item.nunique(), "items")


if __name__ == "__main__":
    convert()
