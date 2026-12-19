#!/usr/bin/env python3
# Norway's national tests (nasjonale prøver, Utdanningsdirektoratet / Udir), 2022 to 2026:
# reading (lesing), numeracy (regning) and English (engelsk) in grades 5 and 8, reading and
# numeracy in grade 9. Every pupil in the grade, on computer, in the autumn. Scored items only:
# Udir publishes neither the option chosen nor the key, and codes "wrong or unanswered" as 0.
# Tables (one per grade and subject, wave = year):
#   udir_2022_np_g05_reading, udir_2022_np_g05_numeracy, udir_2022_np_g05_english,
#   udir_2022_np_g08_reading, udir_2022_np_g08_numeracy, udir_2022_np_g08_english,
#   udir_2022_np_g09_reading, udir_2022_np_g09_numeracy
#
# Source data: Udir, "Data fra nasjonale prøver",
#   https://www.udir.no/om-udir/data/data-fra-nasjonale-prover/ (item-level CSV per test).
#   Licence: Norwegian Licence for Open Government Data (NLOD) 2.0, Udir's terms of use
#   (https://www.udir.no/om-udir/data/vilkar-for-bruk/, read 2026-12-18): "Dataene er lagt ut for
#   viderebruk under Norsk lisens for offentlig data (NLOD)" - copying, making available, changing,
#   combining and commercial use allowed; Udir must be credited as "Inneholder data under NLOD,
#   tilgjengeliggjort på data.udir.no" ("Contains data under NLOD, made available on
#   data.udir.no"); Udir's logo may not be used; the data may not be presented misleadingly.
#   Licence text: https://data.norge.no/nlod/en/2.0
# Built from: noruega_20261113.zip, national exams collection v1 by Santiago Rivadeneira Quintero
#   (irw#3498), rebuilt cell by cell from Udir's CSVs.
#
# Design:
#   id         Udir's row within one test, + year x 10^6: a pupil cannot be linked across tests,
#              so ids never repeat across years (and say nothing across tables).
#   wave       1-5 = 2022-2026; cov_year the calendar year.
#   item       Udir's item code for anchor items (marca_ancla = 1: Udir keeps the code from year to
#              year, so they link across waves); y<year>_<code> for every other item, because Udir
#              reuses codes for different items in English (K5_n, K8_n) and the package does not
#              show that other codes are stable.
#   resp       Udir's score: 0/1 in numeracy; 0-2 in reading (0/1 in 2026); 0-3 in English (0-4 in
#              grade 5 of 2025). 0 = wrong or unanswered (not separable).
#   cov_female 1 = female, 0 = male (4 missing in the source).
# Rotated booklets in grades 5 and 8 (only items a pupil saw have rows); grade 9 is a single form.
# Grade 9 items are a subset of the same year's grade 8 bank (the code links them).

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
        if c.status == "warn" and not c.name.startswith("imputed_values"):
            print(f"  [qc warn] {name} {c.name}: {c.detail[:160]}")


PKG = os.environ.get(
    "IRW_NATEXAMS_DIR",
    os.path.expanduser("~/Dropbox/projects/irw/oneoff/national-exams-3498/raw"))
ZIP = os.path.join(PKG, "noruega_20261113.zip")
ZIP_SHA256 = "17ff1babad3ea82b4986e885426551f271c9d0c9dc7b6010867a06151c5c99f7"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "noruega/"
YEARS = [2022, 2023, 2024, 2025, 2026]
SUBJECT = {"lesing": "reading", "regning": "numeracy", "engelsk": "english"}


def read_pkg(z, name, **kw):
    with z.open(ROOT + name) as fh:
        return pd.read_csv(fh, compression="gzip" if name.endswith(".gz") else None, **kw)


def check_sums(z):
    for line in filter(None, z.read(ROOT + "SHA256SUMS").decode().split("\n")):
        h, f = line.split(maxsplit=1)
        f = f.lstrip("*")
        assert hashlib.sha256(z.read(ROOT + f)).hexdigest() == h, f"checksum fails: {f}"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def convert():
    assert sha256(ZIP) == ZIP_SHA256, "not the reviewed package"
    os.makedirs(OUT_DIR, exist_ok=True)
    with zipfile.ZipFile(ZIP) as z:
        check_sums(z)
        man = read_pkg(z, "manifiesto.csv", dtype=str)
        groups = {}
        for test in man.test:
            _, _, year, grade, subj, _ = test.split("_")
            groups.setdefault((grade, subj), []).append((int(year), test))
        assert len(groups) == 8 and all(len(v) == 5 for v in groups.values())
        for (grade, subj), tests in sorted(groups.items()):
            name = f"udir_2022_np_{grade}_{SUBJECT[subj]}"
            parts, anchor_max = [], {}
            for year, test in sorted(tests):
                d = read_pkg(z, f"data/{test}.csv.gz", dtype={"item": str, "opcion": str})
                it = read_pkg(z, f"data/{test}_items.csv", dtype={"item": str})
                p = read_pkg(z, f"data/{test}_personas.csv", dtype={"sexo": str})
                assert d.opcion.isna().all() and not d.duplicated(["id", "item"]).any()
                assert d.id.max() < 10**6
                anchor = set(it.loc[it.marca_ancla == 1, "item"])
                for _, r in it[it.item.isin(anchor)].iterrows():
                    assert anchor_max.setdefault(r["item"], r["max_puntos"]) == r["max_puntos"], r["item"]
                d = d.merge(p[["id", "sexo"]], on="id", how="left", validate="many_to_one")
                d["item"] = d.item.where(d.item.isin(anchor), "y" + str(year) + "_" + d.item)
                d["id"] = d.id + year * 10**6
                d["wave"] = YEARS.index(year) + 1
                d["cov_year"] = year
                parts.append(d)
            d = pd.concat(parts, ignore_index=True)
            assert not d.duplicated(["id", "item"]).any()
            out = pd.DataFrame({
                "id": d.id,
                "item": d.item,
                "resp": d.resp.astype(int),
                "wave": d.wave,
                "cov_year": d.cov_year,
                "cov_female": d.sexo.map({"F": 1, "M": 0}).astype("Int64"),
            }).sort_values(["id", "item"])
            qc(out, name)
            out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
            n_anchor = (~out.item.str.match(r"y20\d\d_")).groupby(out.item).first().sum()
            print(name, len(out), "rows", out.id.nunique(), "pupils", out.item.nunique(), "items,",
                  n_anchor, "anchor codes")


if __name__ == "__main__":
    convert()
