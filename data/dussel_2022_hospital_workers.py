#!/usr/bin/env python3
# Source: https://doi.org/10.3389/fpubh.2022.913126.s002
# DOI: 10.3389/fpubh.2022.913126.s002 (data); paper 10.3389/fpubh.2022.913126
#   d'Ussel M, Adam F, Fels A, Chatellier G, Philippart F (2022). Table_2_Characteristics of Hospital Workers Using a Wellbeing Center Implemented During the COVID-19 Pandemic to Prevent the Emotional Impacts of the Crisis.XLSX [Data set]. figshare. https://doi.org/10.3389/fpubh.2022.913126.s002
# License: CC BY 4.0 (figshare record)
# Data: the Frontiers supplementary Table 2 workbook (EMOCOV_BDD sheet), 780 hospital workers, the file's ID.
#   PCL items 1-5; HADS items 0-3 as scored.
# Covariates: gender, age band, profession, years in service, years since diploma, history of depression, hospital site (French labels mapped to English).
# Screens: 2 whole-row duplicates over items + covariates (28 over the items alone), all floor patterns (PCL all 1,
#   HADS sum 0-8); expected; pinned.
# PII: none (site is one of two hospitals; no names, dates or locations).
# Item text: not shipped -- French short names only; PCL and HADS wording is the published instruments.
import io
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://ndownloader.figshare.com/files/36142158'
# member of the deposit zip read (None: URL is the file itself)
ZIP_MEMBER = None
N_ROWS = 780
# whole-row duplicates over items + covariate sources, each examined (see header)
EXPECTED_DUP_ROWS = 2
ID_COL = 'ID'
COVS = {'sexe': 'cov_gender',
 'age': 'cov_age_band',
 'profession': 'cov_profession',
 'tps_service': 'cov_years_in_service',
 'tps_diplome': 'cov_years_since_diploma',
 'depression_atcd': 'cov_depression_history',
 'lieu_travail': 'cov_hospital_site'}
COV_MAPS = {'cov_gender': {'Femme': 'female', 'Homme': 'male'},
 'cov_age_band': {'18-25 ans': '18-25',
                  '26-33 ans': '26-33',
                  '34-41 ans': '34-41',
                  '42-50 ans': '42-50',
                  '50-60 ans': '50-60',
                  '+ de 60 ans': '60+'},
 'cov_profession': {'Infirmier(e)': 'nurse',
                    'Médecin, pharmacien, biologiste': 'physician_pharmacist_biologist',
                    'Aide-soignant(e), auxiliaire de puériculture': 'nursing_assistant',
                    'Assistant (e) médicale ou secrétaire': 'medical_assistant_secretary',
                    'Autre': 'other',
                    'cadre de santé, cadre médico-technique, cadre formateur': 'health_manager',
                    'cadre administratif, de gestion, de direction, informatique': 'administrative_manager',
                    "Agent, employé administratif ou d'accueil": 'administrative_employee',
                    'Sage-femme, cadre sage-femme': 'midwife',
                    'Attaché de recherche clinique': 'clinical_research_associate',
                    'cadre des services techniques, logistiques, hôteliers': 'technical_logistics_manager',
                    'Technicien des services techniques, logistiques et hôteliers': 'technical_logistics_technician',
                    'Agent(e) des services hospitaliers (ASH)': 'hospital_services_agent',
                    'Manipulateur en électroradiologie médicale': 'radiographer',
                    'Technicien de laboratoire': 'lab_technician',
                    'Masseur-Kinésithérapeute, ergothérapeute': 'physiotherapist_occupational_therapist',
                    'Agent petite enfance, aide-laborentin': 'childcare_or_lab_aide',
                    'Préparateur(ice) en pharmacie': 'pharmacy_technician',
                    'Psychologue': 'psychologist',
                    'Brancardier(e), agent technique, agent de restauration, carriste, coursier, magasinier': 'porter_technical_catering_logistics_agent',
                    'assistant, technicien administratif, assistant(e) social (e)': 'administrative_technician_social_worker'},
 'cov_years_in_service': {'<5ans': '<5', '>5ans': '>5'},
 'cov_years_since_diploma': {'<5ans': '<5', '>5ans': '>5'},
 'cov_depression_history': {'Non': 'no',
                            'Oui, il y a plus de 3 ans': 'yes_over_3_years_ago',
                            'Oui, il y a moins de 3 ans': 'yes_within_3_years'},
 'cov_hospital_site': {'St-Jo': 'st_jo', 'HML': 'hml', 'Les 2': 'both'}}
RENAME = {}
BLOCKS = {'dussel_2022_pcl': ['PCL_souvenirs',
                     'PCL_reves',
                     'PCL_reproduction',
                     'PCL_bouleverse',
                     'PCL_react_physique',
                     'PCL_eviter_parler',
                     'PCL_eviter_situation',
                     'PCL_difficulte_souvenir',
                     'PCL_perte_interet',
                     'PCL_distant',
                     'PCL_anesthesie_emotionnelle',
                     'PCL_avenir_raccourci',
                     'PCL_difficulte_sommeil',
                     'PCL_irritable',
                     'PCL_concentration',
                     'PCL_defensive',
                     'PCL_enerve_sursaut'],
 'dussel_2022_hads': ['HAD_tendu',
                      'HAD_peur',
                      'HAD_souci',
                      'HAD_decontracte',
                      'HAD_angoisse',
                      'HAD_bougeotte',
                      'HAD_panique',
                      'HAD_plaisir_comme_avt',
                      'HAD_rire',
                      'HAD_bonne_humeur',
                      'HAD_fonctionner_ralenti',
                      'HAD_apparence_desinteret',
                      'HAD_rejouissance',
                      'HAD_plaisir_livre']}
# (lo, hi) response range per table
RANGES = {'dussel_2022_pcl': (1, 5), 'dussel_2022_hads': (0, 3)}
# values set to missing per table (documented sentinel / out-of-range codes)
DROP_VALUES = {}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'result_pcl': 'single question, derived score/flag, or recode of another column',
 'stress': 'single question, derived score/flag, or recode of another column',
 'result_anxiete': 'single question, derived score/flag, or recode of another column',
 'anxiete': 'single question, derived score/flag, or recode of another column',
 'result_depression': 'single question, derived score/flag, or recode of another column',
 'depression': 'single question, derived score/flag, or recode of another column',
 'affectation': 'single question, derived score/flag, or recode of another column',
 'patient_covid': 'single question, derived score/flag, or recode of another column',
 'anxieux': 'single question, derived score/flag, or recode of another column',
 'anxieux_pour_qui': 'single question, derived score/flag, or recode of another column',
 'contamination_proche': 'single question, derived score/flag, or recode of another column',
 'covid': 'single question, derived score/flag, or recode of another column',
 'peur_contamination': 'single question, derived score/flag, or recode of another column',
 'cellule_psycho': 'single question, derived score/flag, or recode of another column',
 'cellule_psycho_benefice': 'single question, derived score/flag, or recode of another column',
 'bulle': 'single question, derived score/flag, or recode of another column',
 'bulle_pratique': 'single question, derived score/flag, or recode of another column',
 'bulle_benefice': 'single question, derived score/flag, or recode of another column',
 'bien_au_travail': 'single question, derived score/flag, or recode of another column',
 'situation_familiale': 'single question, derived score/flag, or recode of another column',
 'bien_travail_avt': 'single question, derived score/flag, or recode of another column',
 'affectation_covid': 'single question, derived score/flag, or recode of another column',
 'affectation_non_covid': 'single question, derived score/flag, or recode of another column',
 'affectation_distance': 'single question, derived score/flag, or recode of another column',
 'affectation_autre': 'single question, derived score/flag, or recode of another column',
 'anxieux_moi': 'single question, derived score/flag, or recode of another column',
 'anxieux_fam': 'single question, derived score/flag, or recode of another column',
 'anxieux_autre': 'single question, derived score/flag, or recode of another column',
 'anxieux_travail': 'single question, derived score/flag, or recode of another column',
 'celib': 'single question, derived score/flag, or recode of another column',
 'marie': 'single question, derived score/flag, or recode of another column',
 'fam': 'single question, derived score/flag, or recode of another column',
 'pas_enfant': 'single question, derived score/flag, or recode of another column',
 'enfant': 'single question, derived score/flag, or recode of another column',
 'atcd_dep': 'single question, derived score/flag, or recode of another column',
 'tps_dep': 'single question, derived score/flag, or recode of another column'}
# long panels: prep() returns one row per person x wave in column "wave"; tables listed here keep the wave column,
# the rest use wave == WAVE_BASE rows only
WAVE_TABLES = set()
WAVE_BASE = 1


def load(content):
    return pd.read_excel(io.BytesIO(content), sheet_name=0, header=0)


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def prep(d):
    return d


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    content = zipfile.ZipFile(io.BytesIO(r.content)).read(ZIP_MEMBER) if ZIP_MEMBER else r.content
    d = load(content)
    d.columns = [str(c).strip() for c in d.columns]
    d = d.rename(columns=RENAME)
    d = prep(d)
    assert len(d) == N_ROWS, len(d)
    if ID_COL:
        assert (d[[ID_COL, "wave"]] if "wave" in d else d[ID_COL]).duplicated().sum() == 0, "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[src] = d[src].map(lambda v: v.strip() if isinstance(v, str) else v)
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        else:
            d[cov] = d[src]
    covs = list(dict.fromkeys(COVS.values()))
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    dup_cols = items_all + [c for c in COVS if c not in items_all] + (["wave"] if "wave" in d else [])
    dups = int(d[dup_cols].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicates", dups)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", "wave"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        wv = ["wave"] if name in WAVE_TABLES else []
        src = d if (wv or "wave" not in d) else d[d["wave"] == WAVE_BASE]
        t = src[["id"] + wv + covs + items].melt(id_vars=["id"] + wv + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        if name in DROP_VALUES:
            t.loc[t["resp"].isin(DROP_VALUES[name]), "resp"] = np.nan
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + wv + covs].sort_values(["id"] + wv + ["item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
