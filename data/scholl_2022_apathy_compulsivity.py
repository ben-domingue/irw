#!/usr/bin/env python3
# Source: https://plos.figshare.com/articles/dataset/19490879
# DOI: 10.1371/journal.pbio.3001566 (paper; S8 Data)
#   Scholl J, Trier HA, Rushworth MFS, Kolling N (2022). The effect of apathy and compulsivity on planning and stopping
#   in sequential decision-making. PLOS Biology 20(3): e3001566.
# License: CC BY 4.0 (figshare record of the PLOS supplement)
# Data: pbio.3001566.s008.csv ("Raw questionnaire answers for each item of each questionnaire"), 795 Prolific
#   participants who passed the paper's quality checks, ten recruitment batches (dataSetName). Item columns are
#   <questionnaire>.Q<k>; the schizotypy items are numbered Q1-Q12 and Q24-Q33 (22 items) as deposited.
# Tables, item = the deposit's column name, questionnaires as the paper administers them: _apathy_motivation (AMI,
#   18, 0-4), _oci_r (Obsessive-Compulsive Inventory-Revised, 18, 0-4), _schizotypy (22, 0/1), _alexithymia (20,
#   1-5), _depression (BDI, 21, 0-3), _fatigue (10, 1-5), _trait_anxiety (20, 1-4), _social_anxiety (48 = the
#   Liebowitz scale's 24 situations x fear and avoidance, 0-3). Ranges as observed, consistent with the instruments.
#   A handful of skipped items stay missing.
# Covariates: cov_batch (Prolific recruitment batch). Not carried: the post-task Debrief ratings (mixed numeric and
#   verbal anchors), the attention-check items (checkQ.*), the QualityChecks.* flags and counts, and the row index.
# Screens: no timestamp; no whole-row duplicates; participantID unique.
# PII: none (participantID is the lab's sequential number).
# Item text: not shipped -- codes only in the deposit; the instruments are published.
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
URL = 'https://ndownloader.figshare.com/files/34637531'
N_ROWS = 795
EXPECTED_DUP_ROWS = 0
ID_COL = 'participantID'
WAVE_COL = None
COVS = {'dataSetName': 'cov_batch'}
COV_MAPS = {'cov_batch': {'ProlificBatch1': 'batch1',
               'ProlificBatch2': 'batch2',
               'ProlificBatch3': 'batch3',
               'ProlificBatch4': 'batch4',
               'ProlificBatch5': 'batch5',
               'ProlificBatch5B': 'batch5B',
               'ProlificBatch6': 'batch6',
               'ProlificBatch7': 'batch7',
               'ProlificBatch8': 'batch8',
               'ProlificBatch9': 'batch9'}}
BLOCKS = {'scholl_2022_apathy_motivation': ['AMI.Q1',
                                   'AMI.Q2',
                                   'AMI.Q3',
                                   'AMI.Q4',
                                   'AMI.Q5',
                                   'AMI.Q6',
                                   'AMI.Q7',
                                   'AMI.Q8',
                                   'AMI.Q9',
                                   'AMI.Q10',
                                   'AMI.Q11',
                                   'AMI.Q12',
                                   'AMI.Q13',
                                   'AMI.Q14',
                                   'AMI.Q15',
                                   'AMI.Q16',
                                   'AMI.Q17',
                                   'AMI.Q18'],
 'scholl_2022_oci_r': ['OCI.Q1',
                       'OCI.Q2',
                       'OCI.Q3',
                       'OCI.Q4',
                       'OCI.Q5',
                       'OCI.Q6',
                       'OCI.Q7',
                       'OCI.Q8',
                       'OCI.Q9',
                       'OCI.Q10',
                       'OCI.Q11',
                       'OCI.Q12',
                       'OCI.Q13',
                       'OCI.Q14',
                       'OCI.Q15',
                       'OCI.Q16',
                       'OCI.Q17',
                       'OCI.Q18'],
 'scholl_2022_schizotypy': ['Schizo.Q1',
                            'Schizo.Q2',
                            'Schizo.Q3',
                            'Schizo.Q4',
                            'Schizo.Q5',
                            'Schizo.Q6',
                            'Schizo.Q7',
                            'Schizo.Q8',
                            'Schizo.Q9',
                            'Schizo.Q10',
                            'Schizo.Q11',
                            'Schizo.Q12',
                            'Schizo.Q24',
                            'Schizo.Q25',
                            'Schizo.Q26',
                            'Schizo.Q27',
                            'Schizo.Q28',
                            'Schizo.Q29',
                            'Schizo.Q30',
                            'Schizo.Q31',
                            'Schizo.Q32',
                            'Schizo.Q33'],
 'scholl_2022_alexithymia': ['Alexi.Q1',
                             'Alexi.Q2',
                             'Alexi.Q3',
                             'Alexi.Q4',
                             'Alexi.Q5',
                             'Alexi.Q6',
                             'Alexi.Q7',
                             'Alexi.Q8',
                             'Alexi.Q9',
                             'Alexi.Q10',
                             'Alexi.Q11',
                             'Alexi.Q12',
                             'Alexi.Q13',
                             'Alexi.Q14',
                             'Alexi.Q15',
                             'Alexi.Q16',
                             'Alexi.Q17',
                             'Alexi.Q18',
                             'Alexi.Q19',
                             'Alexi.Q20'],
 'scholl_2022_depression': ['BDI.Q1',
                            'BDI.Q2',
                            'BDI.Q3',
                            'BDI.Q4',
                            'BDI.Q5',
                            'BDI.Q6',
                            'BDI.Q7',
                            'BDI.Q8',
                            'BDI.Q9',
                            'BDI.Q10',
                            'BDI.Q11',
                            'BDI.Q12',
                            'BDI.Q13',
                            'BDI.Q14',
                            'BDI.Q15',
                            'BDI.Q16',
                            'BDI.Q17',
                            'BDI.Q18',
                            'BDI.Q19',
                            'BDI.Q20',
                            'BDI.Q21'],
 'scholl_2022_fatigue': ['Fatigue.Q1',
                         'Fatigue.Q2',
                         'Fatigue.Q3',
                         'Fatigue.Q4',
                         'Fatigue.Q5',
                         'Fatigue.Q6',
                         'Fatigue.Q7',
                         'Fatigue.Q8',
                         'Fatigue.Q9',
                         'Fatigue.Q10'],
 'scholl_2022_trait_anxiety': ['traitAnx.Q1',
                               'traitAnx.Q2',
                               'traitAnx.Q3',
                               'traitAnx.Q4',
                               'traitAnx.Q5',
                               'traitAnx.Q6',
                               'traitAnx.Q7',
                               'traitAnx.Q8',
                               'traitAnx.Q9',
                               'traitAnx.Q10',
                               'traitAnx.Q11',
                               'traitAnx.Q12',
                               'traitAnx.Q13',
                               'traitAnx.Q14',
                               'traitAnx.Q15',
                               'traitAnx.Q16',
                               'traitAnx.Q17',
                               'traitAnx.Q18',
                               'traitAnx.Q19',
                               'traitAnx.Q20'],
 'scholl_2022_social_anxiety': ['SocialAnx.Q1',
                                'SocialAnx.Q2',
                                'SocialAnx.Q3',
                                'SocialAnx.Q4',
                                'SocialAnx.Q5',
                                'SocialAnx.Q6',
                                'SocialAnx.Q7',
                                'SocialAnx.Q8',
                                'SocialAnx.Q9',
                                'SocialAnx.Q10',
                                'SocialAnx.Q11',
                                'SocialAnx.Q12',
                                'SocialAnx.Q13',
                                'SocialAnx.Q14',
                                'SocialAnx.Q15',
                                'SocialAnx.Q16',
                                'SocialAnx.Q17',
                                'SocialAnx.Q18',
                                'SocialAnx.Q19',
                                'SocialAnx.Q20',
                                'SocialAnx.Q21',
                                'SocialAnx.Q22',
                                'SocialAnx.Q23',
                                'SocialAnx.Q24',
                                'SocialAnx.Q25',
                                'SocialAnx.Q26',
                                'SocialAnx.Q27',
                                'SocialAnx.Q28',
                                'SocialAnx.Q29',
                                'SocialAnx.Q30',
                                'SocialAnx.Q31',
                                'SocialAnx.Q32',
                                'SocialAnx.Q33',
                                'SocialAnx.Q34',
                                'SocialAnx.Q35',
                                'SocialAnx.Q36',
                                'SocialAnx.Q37',
                                'SocialAnx.Q38',
                                'SocialAnx.Q39',
                                'SocialAnx.Q40',
                                'SocialAnx.Q41',
                                'SocialAnx.Q42',
                                'SocialAnx.Q43',
                                'SocialAnx.Q44',
                                'SocialAnx.Q45',
                                'SocialAnx.Q46',
                                'SocialAnx.Q47',
                                'SocialAnx.Q48']}
# (lo, hi) response range per table
RANGES = {'scholl_2022_apathy_motivation': (0, 4),
 'scholl_2022_oci_r': (0, 4),
 'scholl_2022_schizotypy': (0, 1),
 'scholl_2022_alexithymia': (1, 5),
 'scholl_2022_depression': (0, 3),
 'scholl_2022_fatigue': (1, 5),
 'scholl_2022_trait_anxiety': (1, 4),
 'scholl_2022_social_anxiety': (0, 3)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'': 'debrief / attention check / quality flag / row index',
 'Debrief.AwareOverPersevere': 'debrief / attention check / quality flag / row index',
 'Debrief.Chasing': 'debrief / attention check / quality flag / row index',
 'Debrief.CostInsensitivity': 'debrief / attention check / quality flag / row index',
 'Debrief.PreemptiveAvoid': 'debrief / attention check / quality flag / row index',
 'QualityChecks.InitialEnoughResponses': 'debrief / attention check / quality flag / row index',
 'QualityChecks.InitialEnoughResponses.Reason': 'debrief / attention check / quality flag / row index',
 'QualityChecks.InitialMinCount': 'debrief / attention check / quality flag / row index',
 'QualityChecks.LaterEnoughResponses': 'debrief / attention check / quality flag / row index',
 'QualityChecks.LaterEnoughResponses.Reason': 'debrief / attention check / quality flag / row index',
 'QualityChecks.LaterMinCount': 'debrief / attention check / quality flag / row index',
 'QualityChecks.TaskUnderstanding': 'debrief / attention check / quality flag / row index',
 'QualityChecks.max.perc.missing.answersQuestionnaire': 'debrief / attention check / quality flag / row '
                                                        'index',
 'QualityChecks.questionnaire.checks.avg.error': 'debrief / attention check / quality flag / row index',
 'QualityChecks.questionnaire.checks.max.error': 'debrief / attention check / quality flag / row index',
 'QualityChecks.questionnaire.checks.percentAtorAboveCutoff': 'debrief / attention check / quality flag / '
                                                              'row index',
 'QualityChecks.questionnaire.summary': 'debrief / attention check / quality flag / row index',
 'Unnamed: 0': 'row index',
 'checkQ.OCI_Q13': 'debrief / attention check / quality flag / row index',
 'checkQ.OCI_Q17': 'debrief / attention check / quality flag / row index',
 'checkQ.alexithymia_Q1': 'debrief / attention check / quality flag / row index',
 'checkQ.apathyMotivationIndex_Q13': 'debrief / attention check / quality flag / row index',
 'checkQ.apathyMotivationIndex_Q7': 'debrief / attention check / quality flag / row index'}

def load(content):
    d = pd.read_csv(io.BytesIO(content))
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
