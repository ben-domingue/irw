#!/usr/bin/env python3
# Source: https://zenodo.org/records/20564334
# DOI: 10.5281/zenodo.20564334 (data)
#   Barrios I, Ayala Mendoza C, Bogado Arce FJ, Gimenez F, et al. (2026). Traduccion, adaptacion cultural y validacion
#   psicometrica preliminar de la version en espanol del Menstrual Distress Questionnaire (MEDI-Q) [Data set]. Zenodo.
# License: CC BY 4.0
# Data: Dataset MEDI-Q.xlsx, 216 university students in Paraguay.
#     barrios_2026_mediq -- MEDI-Q-1 to 15, 0-3.
#     barrios_2026_gad7 -- GAD-1 to 7, 0-3.
#   PHQ-1 and PHQ-2 are a two-item scale, under the three-item floor.
# Covariates: age, field of study (as labelled in the file), missed classes for menstrual symptoms (0/1).
# PII: none; the two diagnosis and treatment questions are yes/no flags with no free text.
# Item text: not shipped -- the file carries codes only and the deposit's PDF is the ethics approval. The MEDI-Q wording is
#   in the validation article; the Spanish GAD-7 is on the PHQ screeners site.
# Screens: 0 repeated answer rows and 2 straight-lined rows over all item columns; pinned below.
import io
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://zenodo.org/api/records/20564334/files/Dataset%20MEDI-Q.xlsx/content"
N_ROWS = 216
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 2
BLOCKS = {
    "barrios_2026_mediq": [
        "MEDI-Q-1", "MEDI-Q-2", "MEDI-Q-3", "MEDI-Q-4", "MEDI-Q-5", "MEDI-Q-6", "MEDI-Q-7", "MEDI-Q-8",
        "MEDI-Q-9", "MEDI-Q-10", "MEDI-Q-11", "MEDI-Q-12", "MEDI-Q-13", "MEDI-Q-14", "MEDI-Q-15"],
    "barrios_2026_gad7": [
        "GAD-1", "GAD-2", "GAD-3", "GAD-4", "GAD-5", "GAD-6", "GAD-7"],
}
PERMITTED = {
    "barrios_2026_mediq": list(range(0, 4)),
    "barrios_2026_gad7": list(range(0, 4)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'Edad': ('cov_age', None),
    '¿Alguna vez ha faltado a clases debido a molestias menstruales?': ('cov_missed_classes', {1: 'yes', 0: 'no'}),
    'Área de la ciencia de su carrera': ('cov_field_of_study', None),
}
NOT_CARRIED = {
    'ID': 'row number',
    'Procedencia': 'code not defined in the deposit',
    '¿Presenta algún diagnóstico clínico relacionado con el ciclo menstrual (ej. SOP, endometriosis)?': 'health flag, not carried',
    '¿Recibe algún tratamiento médico relacionado con su ciclo menstrual?': 'health flag, not carried',
    'PHQ-1': 'two-item scale',
    'PHQ-2': 'two-item scale',
    'Sum MEDIQ': 'sum score or cut-off computed from the items',
    'SUM GAD-7': 'sum score or cut-off computed from the items',
    'SUM PHQ-2': 'sum score or cut-off computed from the items',
    'Menstrual': 'sum score or cut-off computed from the items',
    'Ansiedad': 'sum score or cut-off computed from the items',
    'Depresión': 'sum score or cut-off computed from the items',
}


def load():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_excel(io.BytesIO(r.content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    unbalanced = set(d.columns) - set(items_all) - set(COVS) - set(NOT_CARRIED)
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    d[items_all] = num
    full = num.dropna(how="all")
    assert int(full.duplicated().sum()) == EXPECTED_DUP_ROWS, int(full.duplicated().sum())
    straight = int((full.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, straight
    d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        d[cov] = d[src] if mapping is None else d[src].map(mapping)
        assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov)
        covs.append(cov)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and len(items) >= 3, name
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
