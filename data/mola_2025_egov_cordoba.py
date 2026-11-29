#!/usr/bin/env python3
# Source: https://zenodo.org/records/15843914
# DOI: 10.5281/zenodo.15843914 (data)
#   Mola DJ, Dominguez SY, Ortiz MV, Gonzalez Marchelli A, Reyna C (2025). Base de datos sobre factores relacionados al
#   uso e intencion de continuidad de uso del Gobierno Electronico en Cordoba, Argentina [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: Base_GE_Cordoba.xlsx, Hoja1: 1,042 adults in Cordoba, Argentina. Diccionario_variables_GE_Cordoba.xlsx gives
#   every variable's Spanish wording and coding.
# Tables, item = the deposit's code, constructs and anchors from the Diccionario:
#   _digital_competence (CompetenciaDigital_SQ001-018, 1 = Nunca .. 5 = Siempre), _online_part_social (SSN1-5) and
#   _online_part_political (p1-5) (online participation, 1-5 frequency), _civic_engagement (compromisociv_val*, 1-5
#   agree), _trust_government (national / provincial / municipal, 1-5), _trust_internet (pe8-10, 1-5 agree),
#   _trust_egov (ideol, ideol1, ideol2, 1-5 agree). The same three-construct battery was asked about each of five
#   platforms (Mi Argentina web and app, CiDi web and app, the city portal), so each construct is one table with the
#   platform in the item code: _ease_of_use (PFU*, 15), _usefulness (PU*, 15), _continuance_intention (ICUGE*, 20),
#   _satisfaction (the five platform satisfaction items, 1-5). A respondent answered only for platforms they knew.
# Covariates: cov_age, cov_gender and cov_education (slugged Spanish, as given), cov_ses (nse_sim: bajo .. alto).
#   Not carried: connection-frequency counts, platform-knowledge and version questions, monthly use counts, the
#   recoded SES, and generootro (free-text gender clarification).
# Screens: no timestamp; no whole-row duplicates.
# PII: none (no names or contact data; generootro dropped).
# Item text: Diccionario_variables_GE_Cordoba.xlsx gives every stem and anchor (Spanish); cheap to build later.
import io
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://zenodo.org/api/records/15843914/files/Base_GE_C%C3%B3rdoba.xlsx/content'
N_ROWS = 1042
EXPECTED_DUP_ROWS = 0
ID_COL = 'Caso'
WAVE_COL = None
COVS = {'edad': 'cov_age', 'estudios': 'cov_education', 'genero': 'cov_gender', 'nse_sim': 'cov_ses'}
COV_MAPS = {'cov_ses': {1: 'bajo', 2: 'medio_bajo', 3: 'medio', 4: 'medio_alto', 5: 'alto'}}
BLOCKS = {'mola_2025_digital_competence': ['CompetenciaDigital_SQ001',
                                  'CompetenciaDigital_SQ002',
                                  'CompetenciaDigital_SQ003',
                                  'CompetenciaDigital_SQ004',
                                  'CompetenciaDigital_SQ005',
                                  'CompetenciaDigital_SQ006',
                                  'CompetenciaDigital_SQ007',
                                  'CompetenciaDigital_SQ008',
                                  'CompetenciaDigital_SQ009',
                                  'CompetenciaDigital_SQ010',
                                  'CompetenciaDigital_SQ011',
                                  'CompetenciaDigital_SQ012',
                                  'CompetenciaDigital_SQ013',
                                  'CompetenciaDigital_SQ014',
                                  'CompetenciaDigital_SQ015',
                                  'CompetenciaDigital_SQ016',
                                  'CompetenciaDigital_SQ017',
                                  'CompetenciaDigital_SQ018'],
 'mola_2025_online_part_social': ['ParticipacionOnline_SSN1',
                                  'ParticipacionOnline_SSN2',
                                  'ParticipacionOnline_SSN3',
                                  'ParticipacionOnline_SSN4',
                                  'ParticipacionOnline_SSN5'],
 'mola_2025_online_part_political': ['ParticipacionOnline_p1',
                                     'ParticipacionOnline_p2',
                                     'ParticipacionOnline_p3',
                                     'ParticipacionOnline_p4',
                                     'ParticipacionOnline_p5'],
 'mola_2025_civic_engagement': ['compromisociv_val25',
                                'compromisociv_val26',
                                'compromisociv_val28',
                                'compromisociv_val27',
                                'compromisociv_val30'],
 'mola_2025_trust_government': ['confGobiernoNacional', 'confGobiernoProvincial', 'confGobiernoMunicipal'],
 'mola_2025_trust_internet': ['confianzaInter_pe8', 'confianzaInter_pe9', 'confianzaInter_pe10'],
 'mola_2025_trust_egov': ['confianzaGE_ideol', 'confianzaGE_ideol1', 'confianzaGE_ideol2'],
 'mola_2025_ease_of_use': ['PFUMiArgWeb_SQ001',
                           'PFUMiArgWeb_SQ002',
                           'PFUMiArgWeb_SQ003',
                           'PFUMiArgApp_SQ001',
                           'PFUMiArgApp_SQ002',
                           'PFUMiArgApp_SQ003',
                           'PFUCiDiWeb_SQ001',
                           'PFUCiDiWeb_SQ002',
                           'PFUCiDiWeb_SQ003',
                           'PFUCiDiApp_SQ001',
                           'PFUCiDiApp_SQ002',
                           'PFUCiDiApp_SQ003',
                           'PFUPortal_SQ001',
                           'PFUPortal_SQ002',
                           'PFUPortal_SQ003'],
 'mola_2025_usefulness': ['PUMiArgWeb_SQ001',
                          'PUMiArgWeb_SQ002',
                          'PUMiArgWeb_SQ003',
                          'PUMiArgApp_SQ001',
                          'PUMiArgApp_SQ002',
                          'PUMiArgApp_SQ003',
                          'PUCiDiWeb_SQ001',
                          'PUCiDiWeb_SQ002',
                          'PUCiDiWeb_SQ003',
                          'PUCiDiApp_SQ001',
                          'PUCiDiApp_SQ002',
                          'PUCiDiApp_SQ003',
                          'PUPortal_SQ001',
                          'PUPortal_SQ002',
                          'PUPortal_SQ003'],
 'mola_2025_continuance_intention': ['ICUGEMiArgWeb_SQ001',
                                     'ICUGEMiArgWeb_SQ002',
                                     'ICUGEMiArgWeb_SQ003',
                                     'ICUGEMiArgWeb_SQ004',
                                     'ICUGEMiArgApp_SQ001',
                                     'ICUGEMiArgApp_SQ002',
                                     'ICUGEMiArgApp_SQ003',
                                     'ICUGEMiArgApp_SQ004',
                                     'ICUGECiDiWeb_SQ001',
                                     'ICUGECiDiWeb_SQ002',
                                     'ICUGECiDiWeb_SQ003',
                                     'ICUGECiDiWeb_SQ004',
                                     'ICUGECiDiApp_SQ001',
                                     'ICUGECiDiApp_SQ002',
                                     'ICUGECiDiApp_SQ003',
                                     'ICUGECiDiApp_SQ004',
                                     'ICUGEPortal_SQ001',
                                     'ICUGEPortal_SQ002',
                                     'ICUGEPortal_SQ003',
                                     'ICUGEPortal_SQ004'],
 'mola_2025_satisfaction': ['PSMiArgWeb', 'PsMArgApp', 'PSCidiWeb', 'PSCiDiApp', 'PSPortal']}
# (lo, hi) response range per table
RANGES = {'mola_2025_digital_competence': (1, 5),
 'mola_2025_online_part_social': (1, 5),
 'mola_2025_online_part_political': (1, 5),
 'mola_2025_civic_engagement': (1, 5),
 'mola_2025_trust_government': (1, 5),
 'mola_2025_trust_internet': (1, 5),
 'mola_2025_trust_egov': (1, 5),
 'mola_2025_ease_of_use': (1, 5),
 'mola_2025_usefulness': (1, 5),
 'mola_2025_continuance_intention': (1, 5),
 'mola_2025_satisfaction': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'ConocimientoCiDIWoA': 'connection / platform-knowledge / use-count / recoded variable',
 'ConocimientoCiDi': 'connection / platform-knowledge / use-count / recoded variable',
 'ConocimientoMiArg': 'connection / platform-knowledge / use-count / recoded variable',
 'ConocimientoMiArgWoA': 'connection / platform-knowledge / use-count / recoded variable',
 'ConocimientoPortal': 'connection / platform-knowledge / use-count / recoded variable',
 'FrecConex_1': 'connection / platform-knowledge / use-count / recoded variable',
 'FrecConex_2': 'connection / platform-knowledge / use-count / recoded variable',
 'FrecConex_3': 'connection / platform-knowledge / use-count / recoded variable',
 'UGECiDiNApp': 'connection / platform-knowledge / use-count / recoded variable',
 'UGECiDiNWeb': 'connection / platform-knowledge / use-count / recoded variable',
 'UGEMiArgNApp': 'connection / platform-knowledge / use-count / recoded variable',
 'UGEMiArgNWeb': 'connection / platform-knowledge / use-count / recoded variable',
 'UGEPortalN': 'connection / platform-knowledge / use-count / recoded variable',
 'generootro': 'free-text gender clarification, dropped',
 'nse_simrecod': 'connection / platform-knowledge / use-count / recoded variable'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


def prep(d):
    return d


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = load(r.content)
    assert len(d) == N_ROWS, len(d)
    d = prep(d)
    dups = int(d.drop(columns=[c for c in (ID_COL,) if c], errors="ignore").duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d.duplicated([ID_COL] + ([WAVE_COL] if WAVE_COL else [])).any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        assert not WAVE_COL
        d["id"] = range(1, len(d) + 1)
    if WAVE_COL:
        d["wave"] = d[WAVE_COL]
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = (["wave"] if WAVE_COL else []) + list(COVS.values())
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", WAVE_COL} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
