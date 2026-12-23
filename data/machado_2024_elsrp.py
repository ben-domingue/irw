#!/usr/bin/env python3
# Source: https://osf.io/rfyqs/
# DOI: 10.1080/01639625.2024.2371584 (paper)
#   Machado GM, Silva GP, Sellbom M, Hauck-Filho N, Carvalho LF (2024). Validity of the Expanded Levenson Self-Report
#   Psychopathy (E-LSRP) in a Brazilian Sample: Factor Structure, Construct Validity, and Associations with the
#   Brazilian Jeitinho. Deviant Behavior. https://doi.org/10.1080/01639625.2024.2371584
# License: none on the OSF project. Permission via email from the depositor and first author (Gisele Magarotto
#   Machado, 2026-12-21, extending her 2024 grant for idas_machado2024): include the dataset in IRW on the same
#   terms, leaving out the clinical history questions.
# Data: bd_ELSRP_newdata.sav, 1,447 Brazilian adults pooled from five samples (source column `banco`), all of whom
#   answered the 36-item Brazilian Portuguese E-LSRP. The deposit's "E-LSRP - Brazilian Portuguese.docx" numbers the
#   items 1-36 and gives the scale: 1 Discordo fortemente, 2 Discordo, 3 Concordo, 4 Concordo fortemente. The file
#   has no variable or value labels at either level.
# resp: ELSRP1..ELSRP36 as deposited, 1-4, not reverse scored (the deposit's analysis script builds its own reversed
#   copies, ELSRP12r etc., as 5 - x; those copies are not used). No missing E-LSRP answers in the file.
# Not carried, with the reason:
#   - clinical history (trat_psiquiatrico, trat_psicologico, diagnostico, medicamento, tentou_suicidio,
#     pensa_suicidio, pensou_suicidio): left out by agreement with the depositor, in no form.
#   - Sexo, Escolaridade, EstadoCivil, Etnia, regiao: numeric codes with no labels anywhere in the deposit; not
#     shipped until a codebook says what the codes mean.
#   - ELSRP10o, 12o, 13o, 19o, 22o, 24o, 25o: seven extra columns the deposit does not explain or use.
#   - the other instruments (Jeitinho1-19, Tripm*/TRIPM*, CAB01-16, ACME01-36, QT01-09): answered by subsets of the
#     samples; the deposit has no wording or response labels for them, and the TRIPM columns are coded 1-4 in one
#     sample and 0-3 in another. Left for a later build once documented.
#   - reversed copies (*r), scale scores and factor scores: derived, not responses.
# id: the deposit's own `id` (unique). Covariates: age in years (Idade), sample (banco, 1-5; the deposit does not
#   describe the five samples).
# PII: none. No names, dates, places or free text; the file has no string columns (0 of 263).
# Item text: not shipped -- the wording is in the deposit ("E-LSRP - Brazilian Portuguese.docx", items 1-36 in
#   order with the four anchors), but the E-LSRP is a named instrument (Christian & Sellbom 2016) and neither it nor
#   this Brazilian version has a located grant for the wording; held (register row ELSRP-BR).
import io
import sys
from pathlib import Path

import pandas as pd
import pyreadstat
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
NAME = "machado_2024_elsrp"
URL = "https://osf.io/download/2pbwy/"
N_ROWS, N_COLS = 1447, 263
ITEMS = [f"ELSRP{i}" for i in range(1, 37)]
COVS = {"Idade": "cov_age", "banco": "cov_sample"}


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    tmp = OUT / "_machado_2024_elsrp.sav"
    tmp.write_bytes(r.content)
    try:
        d, _ = pyreadstat.read_sav(str(tmp))
    finally:
        tmp.unlink()
    assert d.shape == (N_ROWS, N_COLS), d.shape
    assert d["id"].notna().all() and d["id"].is_unique
    assert (d["id"] % 1 == 0).all() and (d["banco"] % 1 == 0).all() and (d["Idade"].dropna() % 1 == 0).all()
    d["id"] = d["id"].astype(int)
    d = d.rename(columns=COVS)
    d["cov_sample"] = d["cov_sample"].astype(int)
    d["cov_age"] = d["cov_age"].astype("Int64")
    covs = list(COVS.values())
    t = d[["id"] + covs + ITEMS].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
    t["resp"] = pd.to_numeric(t["resp"], errors="raise")
    assert t["resp"].notna().all()            # the deposit has no missing E-LSRP answer
    assert t["resp"].isin([1, 2, 3, 4]).all(), sorted(t.resp.unique())
    t["resp"] = t["resp"].astype(int)
    t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    fails = [c for c in run_qc(t, permitted_values=range(1, 5)) if c.status == "fail"]
    assert not fails, fails
    t.to_csv(OUT / f"{NAME}.csv", index=False)
    print(f"{NAME}: rows={len(t)} ids={t.id.nunique()} items={t.item.nunique()} resp={t.resp.min()}-{t.resp.max()}")


if __name__ == "__main__":
    main()
