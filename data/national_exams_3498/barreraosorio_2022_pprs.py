#!/usr/bin/env python3
# Promoting Private Schools in Rural Sindh (PPRS), Pakistan: village-level randomized trial
# of the Sindh Education Foundation's subsidized low-cost private schools. Language and
# mathematics tests given at home to children aged 5-9 in the April-May 2011 follow-up.
# Tables: barreraosorio_2022_pprs_language, barreraosorio_2022_pprs_math
#
# Source data: Barrera-Osorio, Blakeslee, Hoover, Linden, Raju & Ryan, replication data,
#   Review of Economics and Statistics Dataverse, https://doi.org/10.7910/DVN/UWXULC, file
#   ReStat_children.tab. Licence: CC0 1.0 (checked on the Dataverse API 2026-12-18: no
#   terms of use or access, no restricted file).
# Paper: Barrera-Osorio et al. (2022), "Delivering Education to the Underserved through a
#   Public-Private Partnership Program in Pakistan", Review of Economics and Statistics
#   104(3), 399-416, https://doi.org/10.1162/rest_a_01002
# Built from: pakistan_ppp_20261113.zip, national exams collection v1 by Santiago
#   Rivadeneira Quintero (irw#3498), rebuilt cell by cell from the source file.
#
# Design:
#   id         village x 10^7 + household x 10^3 + child (exceeds 2^31; read as 64-bit).
#              The same id is the same child in both tables.
#   item       source column (qu1-qu15 language, qm1-qm24 mathematics). Right/wrong only:
#              the deposit has no chosen option and no instrument.
#   resp       1 = right, 0 = wrong, as the source scores it.
#   treat      1 = either subsidy arm, 0 = control village. Villages were randomized.
#   cov_arm    uniform (gender-uniform subsidy, source treatment_1), differentiated
#              (gender-differentiated subsidy, treatment_2) or control. Labels from the
#              deposit's variable labels.
#   cluster_id village (199), the unit of randomization; treat is constant within it.
#   cov_age    child's age at follow-up (5-9 in the design; 11-17 or missing for a few).
#   cov_female 1 = girl, 0 = boy.
#   cov_home_language  sindhi or urdu, from the household's language at follow-up. The
#              language test was taken in Urdu or Sindhi and the deposit does not record
#              which, child by child; this is only a proxy.
#   cov_author_sample  1 = in the authors' analysis sample.
# Caveats (see PACKAGE.md): the source stacks each child up to 9 times; the package keeps
#   one vector per child (10 conflicting vectors of 6 children set aside). 211 sibling
#   pairs share a full response vector; all kept. 178 rows without a household code left
#   out by the package.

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
ZIP = os.path.join(PKG, "pakistan_ppp_20261113.zip")
ZIP_SHA256 = "ac7aafd1fa88e06ddc5e451655d19d001926263a71f247a34741a554755b6dd0"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "automated_finding", "irw_output")
ROOT = "pakistan_ppp/"
NAMES = {"pk_pprs_2011_g00_urdsnd_f1": "barreraosorio_2022_pprs_language",
         "pk_pprs_2011_g00_mat_f1": "barreraosorio_2022_pprs_math"}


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
        assert set(man.test) == set(NAMES)
        g = read_pkg(z, "extra/pk_pprs_grupo.csv", dtype={"id": "int64"})
        assert g.id.is_unique
        assert not ((g.treatment_1 == 1) & (g.treatment_2 == 1)).any()
        assert (g.pooled_treatment == g.treatment_1 + g.treatment_2).all()
        assert (g.groupby("villcode").pooled_treatment.nunique() == 1).all()
        assert not ((g.fu_lang_sindhi == 1) & (g.fu_lang_urdu == 1)).any()
        g["arm"] = "control"
        g.loc[g.treatment_1 == 1, "arm"] = "uniform"
        g.loc[g.treatment_2 == 1, "arm"] = "differentiated"
        g["home_language"] = pd.Series(pd.NA, index=g.index, dtype="string")
        g.loc[g.fu_lang_sindhi == 1, "home_language"] = "sindhi"
        g.loc[g.fu_lang_urdu == 1, "home_language"] = "urdu"
        for test, name in NAMES.items():
            d = read_pkg(z, f"data/{test}.csv.gz", dtype={"id": "int64", "item": str})
            p = read_pkg(z, f"data/{test}_personas.csv", dtype={"id": "int64", "sexo": str})
            assert not d.duplicated(["id", "item"]).any() and d.resp.notna().all()
            assert d.opcion.isna().all()
            d = d.merge(p[["id", "sexo"]], on="id", how="left", validate="many_to_one")
            d = d.merge(g, on="id", how="left", validate="many_to_one")
            assert d.pooled_treatment.notna().all()
            out = pd.DataFrame({
                "id": d.id,
                "item": d.item,
                "resp": d.resp.astype(int),
                "treat": d.pooled_treatment.astype(int),
                "cluster_id": d.villcode.astype(int),
                "cov_arm": d.arm,
                "cov_age": d.fu_child_age.astype("Int64"),
                "cov_female": d.sexo.map({"F": 1, "M": 0}).astype("Int64"),
                "cov_home_language": d.home_language,
                "cov_author_sample": d.muestra_autores.astype(int),
            }).sort_values(["id", "item"])
            os.makedirs(OUT_DIR, exist_ok=True)
            qc(out, name)
            out.to_csv(os.path.join(OUT_DIR, name + ".csv"), index=False)
            print(name, len(out), "rows", out.id.nunique(), "children", out.item.nunique(), "items")


if __name__ == "__main__":
    convert()
