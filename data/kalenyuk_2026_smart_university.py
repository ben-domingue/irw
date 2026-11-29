#!/usr/bin/env python3
# Source: https://zenodo.org/records/23395524
# DOI: 10.5281/zenodo.23395524 (data)
#   Kalenyuk I, Tsymbal L (2026). Survey Data on Smart University Development in Ukraine: Digital Transformation
#   [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record metadata)
# Data: the Google Forms export (sheet "Відповіді форми (1)"), 110 Ukrainian higher-education institutions, one
#   respondent each; the focal unit (id) is the institution, a row index. Headers carry the Ukrainian question, its
#   anchors and, for grids, the sub-statement in brackets.
# Tables: item = "Q" + question number + "_" + bracket number, read from the header (Q5_1 = question 5, statement 1).
#   Every rated block is 1-5 with the anchors printed in its header:
#   _infrastructure (Q5_1-4, access to digital infrastructure; 1 = not at all provided, 5 = fully provided),
#   _process_digitisation (Q10_1-3, document flow / registration / communication; 1 = not at all, 5 = fully),
#   _barriers (Q16_1-4, how significant each barrier is; 1 = not at all, 5 = very significant),
#   _business_ties (Q20_1-5), _government_ties (Q21_1-5), _triple_helix (Q22_1-5) -- three agree-disagree blocks
#   (1 = completely disagree, 5 = completely agree) on cooperation with business, government, and both together.
#   Not carried as items: Q6_1-5 rates named LMS platforms (Moodle, Canvas, ...), Q7_1-3 named technologies (AI, big
#   data, VR) -- product checklists rather than a scale; Q8, Q9, Q11, Q12, Q14, Q15 are single rated questions on
#   separate topics, and a table needs more than one item.
# Covariates: cov_ownership (Q2: state / private / communal), cov_enrolment (Q4: under 5,000 / 5,000-10,000 / over
#   10,000). Institution name, macro-region, oblast and city dropped (geographic rule; the name identifies the row).
# Screens: timestamps span 20.6 days, median gap 74 min; no whole-row duplicates; 110 distinct institution names.
# PII: none beyond the dropped institution names; free-text answers (Q11_1, Q13, Q17-19, Q23-25) not carried.
# Item text: available in the column headers (Ukrainian stems and anchors); not shipped this batch.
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
URL = 'https://zenodo.org/api/records/23395524/files/%D0%9E%D1%86%D1%96%D0%BD%D0%BA%D0%B0_%D1%80%D1%96%D0%B2%D0%BD%D1%8F_%D1%86%D0%B8%D1%84%D1%80%D0%BE%D0%B2%D1%96%D0%B7%D0%B0%D1%86%D1%96%D1%97_%D0%B7%D0%B0%D0%BA%D0%BB%D0%B0%D0%B4%D1%96%D0%B2_%D0%B2%D0%B8%D1%89%D0%BE%D1%97_%D0%BE%D1%81%D0%B2%D1%96%D1%82%D0%B8_%D0%9C%D0%B0%D1%81%D0%B8%D0%B2.xlsx/content'
N_ROWS = 110
EXPECTED_DUP_ROWS = 0
ID_COL = None
WAVE_COL = None
COVS = {'Q2': 'cov_ownership', 'Q4': 'cov_enrolment'}
COV_MAPS = {'cov_enrolment': {'1) до 5 000': 'under_5000',
                   '2) 5 000–10 000': '5000_10000',
                   '3) понад 10 000': 'over_10000'},
 'cov_ownership': {'1) державний': 'state', '2) приватний': 'private', '3) комунальний': 'communal'}}
BLOCKS = {'kalenyuk_2026_infrastructure': ['Q5_1', 'Q5_2', 'Q5_3', 'Q5_4'],
 'kalenyuk_2026_process_digitisation': ['Q10_1', 'Q10_2', 'Q10_3'],
 'kalenyuk_2026_barriers': ['Q16_1', 'Q16_2', 'Q16_3', 'Q16_4'],
 'kalenyuk_2026_business_ties': ['Q20_1', 'Q20_2', 'Q20_3', 'Q20_4', 'Q20_5'],
 'kalenyuk_2026_government_ties': ['Q21_1', 'Q21_2', 'Q21_3', 'Q21_4', 'Q21_5'],
 'kalenyuk_2026_triple_helix': ['Q22_1', 'Q22_2', 'Q22_3', 'Q22_4', 'Q22_5']}
# (lo, hi) response range per table
RANGES = {'kalenyuk_2026_infrastructure': (1, 5),
 'kalenyuk_2026_process_digitisation': (1, 5),
 'kalenyuk_2026_barriers': (1, 5),
 'kalenyuk_2026_business_ties': (1, 5),
 'kalenyuk_2026_government_ties': (1, 5),
 'kalenyuk_2026_triple_helix': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {'Q1': 'country (constant, Ukraine)',
 'Q11': 'single rated question on its own topic',
 'Q11_1': 'free text / category list',
 'Q12': 'single rated question on its own topic',
 'Q13': 'free text / category list',
 'Q14': 'single rated question on its own topic',
 'Q15': 'single rated question on its own topic',
 'Q17': 'free text / category list',
 'Q18': 'free text / category list',
 'Q19': 'free text / category list',
 'Q1_2': 'institution name',
 'Q23': 'free text / category list',
 'Q24': 'free text / category list',
 'Q25': 'free text / category list',
 'Q3': 'multi-select list of degree levels',
 'Q6_1': 'named-platform checklist, not a scale',
 'Q6_2': 'named-platform checklist, not a scale',
 'Q6_3': 'named-platform checklist, not a scale',
 'Q6_4': 'named-platform checklist, not a scale',
 'Q6_5': 'named-platform checklist, not a scale',
 'Q7_1': 'named-technology checklist, not a scale',
 'Q7_2': 'named-technology checklist, not a scale',
 'Q7_3': 'named-technology checklist, not a scale',
 'Q8': 'single rated question on its own topic',
 'Q9': 'single rated question on its own topic',
 'Макрорегіони': 'macro-region, geographic',
 'Позначка часу': 'timestamp',
 'місто': 'city, geographic',
 'область': 'oblast, geographic'}

def load(content):
    d = pd.read_excel(io.BytesIO(content))
    ren = {}
    for c in d.columns:
        m = re.match(r"\s*(\d+(?:\.\d+)?)\.", str(c))
        s = re.search(r"\[(\d+)\)", str(c))
        if m:
            ren[c] = "Q" + m.group(1).replace(".", "_") + ("_" + s.group(1) if s else "")
    assert len(set(ren.values())) == len(ren), "header codes collide"
    return d.rename(columns=ren)


def prep(d):
    assert d["Q1_2"].str.strip().str.lower().is_unique, "an institution answered twice"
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
