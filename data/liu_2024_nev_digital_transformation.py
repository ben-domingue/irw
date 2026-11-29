#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/HTPN6Q
# DOI: 10.7910/DVN/HTPN6Q (data); paper 10.1057/s41599-024-03109-y
#   Liu W, Wang Z, Shi Q, Bao S (2024). Impact of the digital transformation of Chinese new energy vehicle
#   enterprises on innovation performance. Humanities and Social Sciences Communications 11.
# License: CC0 1.0 (Dataverse dataset licence)
# Data: Dataset.xlsx (Dataverse format=original), Sheet1: 186 managers at Chinese NEV makers and tier-1 suppliers
#   (the paper's 186 valid questionnaires), English column headers carrying the full item stems, numbered 9-44.
#   The paper says every item is on a five-point Likert scale, higher = more agreement.
# Tables: item = "Q" + the stem's own number (Q9..Q44), derived from the header and reversible. The paper's Table 1
#   names eight dimensions (digital technology, digital products, network embeddedness, knowledge acquisition /
#   digestion / transformation / application, innovation performance) but publishes no item-to-dimension table, so
#   the split here is IRW's reading of the wording: _digital_transformation (Q9-Q19, data, digital technology and
#   products, platforms, leadership), _network_embeddedness (Q20-Q23, outside industries, users, trust and mutual
#   help with other enterprises), _absorptive_capacity (Q24-Q39, the four knowledge dimensions together, since their
#   boundaries are not recoverable), _innovation_performance (Q40-Q44, the comparative innovation items).
# Covariates: cov_completion_time_s ("Time Used", "<n> seconds"). Q1-Q7 (industry, founding year, ownership,
#   size, position, education, department) are stored as unlabelled codes with no codebook: not carried.
#   "8.Your city." is dropped under the geographic-code rule; "Name of your company." (employer names) is dropped.
# Screens: submission timestamps span 2.6 days, median gap 5.7 min; no whole-row duplicates.
# PII: no personal names or emails; company names and city dropped as above.
# Item text: available in the column headers (full English stems); not shipped this batch.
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
URL = 'https://dataverse.harvard.edu/api/access/datafile/10096260?format=original'
N_ROWS = 186
EXPECTED_DUP_ROWS = 0
ID_COL = 'Serial Number'
WAVE_COL = None
COVS = {'Time Used': 'cov_completion_time_s'}
COV_MAPS = {}
BLOCKS = {'liu_2024_nev_digital_transformation': ['Q9',
                                         'Q10',
                                         'Q11',
                                         'Q12',
                                         'Q13',
                                         'Q14',
                                         'Q15',
                                         'Q16',
                                         'Q17',
                                         'Q18',
                                         'Q19'],
 'liu_2024_nev_network_embeddedness': ['Q20', 'Q21', 'Q22', 'Q23'],
 'liu_2024_nev_absorptive_capacity': ['Q24',
                                      'Q25',
                                      'Q26',
                                      'Q27',
                                      'Q28',
                                      'Q29',
                                      'Q30',
                                      'Q31',
                                      'Q32',
                                      'Q33',
                                      'Q34',
                                      'Q35',
                                      'Q36',
                                      'Q37',
                                      'Q38',
                                      'Q39'],
 'liu_2024_nev_innovation_performance': ['Q40', 'Q41', 'Q42', 'Q43', 'Q44']}
# (lo, hi) response range per table
RANGES = {'liu_2024_nev_digital_transformation': (1, 5),
 'liu_2024_nev_network_embeddedness': (1, 5),
 'liu_2024_nev_absorptive_capacity': (1, 5),
 'liu_2024_nev_innovation_performance': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Name of your company.': 'employer name, dropped',
 'Q1': 'unlabelled code (industry)',
 'Q2': 'unlabelled code (founding year band)',
 'Q3': 'unlabelled code (ownership)',
 'Q4': 'unlabelled code (staff size)',
 'Q5': 'unlabelled code (position)',
 'Q6': 'unlabelled code (education)',
 'Q7': 'unlabelled code (department)',
 'Q8': 'city, geographic code dropped by rule',
 'Submission time of the answer sheet': 'timestamp, not a covariate'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [str(c).strip() for c in d.columns]
    ren = {}
    for c in d.columns:
        m = re.match(r"(?:PART II MAIN QUESTIONNAIRE - )?(\d+)\.", c)
        if m:
            ren[c] = f"Q{int(m.group(1))}"
    assert len(set(ren.values())) == len(ren) == 44 - 9 + 1 + 8, sorted(ren.values())
    return d.rename(columns=ren)


def prep(d):
    t = d["Time Used"].astype(str).str.fullmatch(r"(\d+) seconds")
    assert t.all(), d.loc[~t, "Time Used"].tolist()
    d["Time Used"] = d["Time Used"].str.extract(r"(\d+)")[0].astype(int)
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
