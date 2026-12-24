#!/usr/bin/env python3
# Source: https://zenodo.org/records/20768600
# DOI: 10.5281/zenodo.20768600 (data)
#   Arango-Botero D, Zuleta J, Valencia-Arias A, Gallegos A, et al. (2026). Behavioral intention to use mobile learning apps
#   among university students [Data set]. Zenodo.
# License: CC BY 4.0
# Data: Encuesta M-Learning (respuestas).xlsx, 445 university students, March-May 2023, Spanish, 1-5. The questionnaire file
#   gives each statement its scale code; each response column was matched to its code on the full wording, not on order.
#   Six scales: FUP ease of use (4), UTP usefulness (3), SAT satisfaction (4), INC intention (3), IPT personal
#   innovativeness (3), PDD privacy concern (4).
#   PDD3 ("I will register in the apps with detailed information") runs opposite to the rest of its scale; not reversed.
# Covariates: age band and gender, translated.
# PII: none.
# Item text: not shipped -- cuestionario.xlsx has the Spanish wording; adapted from published acceptance scales.
# Screens: 31 repeated answer rows and 33 straight-lined rows over all item columns; pinned below.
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
URL = "https://zenodo.org/api/records/20768600/files/Encuesta%20M-Learning%20(respuestas).xlsx/content"
N_ROWS = 445
EXPECTED_DUP_ROWS = 31
EXPECTED_STRAIGHTLINERS = 33
BLOCKS = {
    "arangobotero_2026_ease_of_use": [
        "FUP1", "FUP2", "FUP3", "FUP4"],
    "arangobotero_2026_usefulness": [
        "UTP1", "UTP2", "UTP3"],
    "arangobotero_2026_satisfaction": [
        "SAT1", "SAT2", "SAT3", "SAT4"],
    "arangobotero_2026_intention": [
        "INC1", "INC2", "INC3"],
    "arangobotero_2026_innovativeness": [
        "IPT1", "IPT2", "IPT3"],
    "arangobotero_2026_privacy_concern": [
        "PDD1", "PDD2", "PDD3", "PDD4"],
}
PERMITTED = {
    "arangobotero_2026_ease_of_use": list(range(1, 6)),
    "arangobotero_2026_usefulness": list(range(1, 6)),
    "arangobotero_2026_satisfaction": list(range(1, 6)),
    "arangobotero_2026_intention": list(range(1, 6)),
    "arangobotero_2026_innovativeness": list(range(1, 6)),
    "arangobotero_2026_privacy_concern": list(range(1, 6)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    '3. Género': ('cov_gender', {'Mujer': 'female', 'Hombre': 'male'}),
    '2. Edad': ('cov_age_band', {'Más de 25 años': 'over 25', 'Entre 22 y 24 años': '22-24', 'Entre 18 y 21 años': '18-21',
                                 'Menos de 17 años': 'under 17'}),
}
NOT_CARRIED = {
    'Marca temporal': 'timestamp',
    '1. Carrera': 'free-form programme',
    '4. ¿Cuántas veces hace uso de aplicaciones de mobile learning a la semana?': 'usage question',
    '5. ¿Aproximadamente cuánto tiempo dura cada uso?': 'usage question',
}


def load():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_excel(io.BytesIO(r.content))
    d.columns = [str(c).strip() for c in d.columns]
    # question number in the response file -> code in cuestionario.xlsx, matched on wording
    codes = {1: 'FUP1', 2: 'UTP1', 3: 'SAT1', 4: 'INC1', 5: 'IPT1', 6: 'PDD1', 7: 'FUP2', 8: 'UTP2', 9: 'SAT2', 10: 'INC2', 11: 'IPT2', 12: 'PDD2', 13: 'FUP3', 14: 'UTP3', 15: 'SAT3', 16: 'INC3', 17: 'IPT3', 18: 'PDD3', 19: 'FUP4', 20: 'SAT4', 21: 'PDD4'}
    d = d.rename(columns={c: codes[int(c.split(".")[0])] for c in d.columns[6:]})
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
