#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pgph.0002772.s005 (S5 file of the paper)
# DOI: 10.1371/journal.pgph.0002772 (paper)
#   Nzaji MK, Kamenga JD, Lungayo CL, Bene ACM, Meyou SF, Kapit AM, Fogarty AS, Sessoms D, MacDonald PDM, Standley CJ,
#   Stolka KB (2024). Factors associated with COVID-19 vaccine uptake and hesitancy among healthcare workers in the
#   Democratic Republic of the Congo. PLOS Global Public Health.
# License: CC BY 4.0
# Data: healthcare workers in seven provinces of the DRC, interviewed by trained data collectors. All 1-5: strongly disagree,
#   disagree, partially agree, agree, strongly agree.
#   nzaji_2024_covid_response -- 11 statements on trust in and effectiveness of the COVID-19 response.
#   nzaji_2024_vaccine_motivators -- 11 statements on what would lead the respondent to be vaccinated.
# Repeated records: none. 39 rows repeat another person's 22 answers, but they differ in province, age, sex, education or
#   job, so they are kept.
# Left out: single questions, multiple-response questions and free text.
# Covariates: age, sex, education, job, urban or rural. Religion, marriage, health and province are not carried.
# PII: none; free-text columns are not carried. Item text: the file has short column names only.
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
URL = "https://ndownloader.figshare.com/files/44361403"
N_ROWS = 5102
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = None
MIN_DISTINCT = 4


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


ANSWER = {"Strongly Disagre": 1, "Disagree": 2, "Partially Agree": 3, "Agree": 4, "Strongly Agree": 5}
RESPONSE = ["social", "media", "healthsystem", "govern", "implement", "econ", "success", "sun", "traditional", "loseeffect", "power"]
MOTIVE = ["incentive", "food", "job", "healthy", "protect", "sick", "family", "leaders", "effective", "spouse", "treat"]
BLOCKS = {
    "nzaji_2024_covid_response": ["kap_" + c for c in RESPONSE],
    "nzaji_2024_vaccine_motivators": ["kap_" + c for c in MOTIVE],
}
PERMITTED = {
    "nzaji_2024_covid_response": range(1, 6),
    "nzaji_2024_vaccine_motivators": range(1, 6),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'kap_age': 'cov_age',
 'kap_sex': 'cov_sex',
 'kap_educ': 'cov_education',
 'kap_typeHW': 'cov_job',
 'kap_reside': 'cov_residence'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {'*': 'single question, free text or recoded dummy'}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    d = pd.read_csv(fetch(URL), sep=None, engine="python", encoding="cp1252")
    assert len(d) == 5102
    for c in [c for v in BLOCKS.values() for c in v]:
        code = d[c].map(ANSWER)
        assert code.notna().all(), c
        d[c] = code
    d = d.copy()
    return d


def explained(col):
    return any(col == k or (k.endswith("*") and col.startswith(k[:-1])) for k in NOT_CARRIED)


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    left = [c for c in d.columns if c not in items_all and c not in COVS and c != "id" and not explained(c)]
    assert not left, ("source columns neither shipped nor explained", left)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    d[items_all] = d[items_all].apply(pd.to_numeric, errors="raise")
    if "id" not in d.columns:
        d["id"] = range(1, len(d) + 1)
    rep = d.duplicated(items_all) & (d[items_all].nunique(axis=1) >= MIN_DISTINCT)
    if REPEATS_DROPPED is not None:
        assert int(rep.sum()) == REPEATS_DROPPED, int(rep.sum())
        d = d[~rep].copy()
    d = d.rename(columns=COVS)
    covs = list(COVS.values())
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and len(items) >= 3, name
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        bad = ~t["resp"].isin(perm)
        assert int(bad.sum()) == CELLS_DROPPED.get(name, 0), (name, int(bad.sum()), sorted(t.resp[bad].unique())[:9])
        t = t[~bad].copy()
        t["resp"] = t["resp"].astype(int)
        kept = [c for c in covs if t[c].notna().any()]  # a covariate may be empty in one sample of several
        t = t[["id", "item", "resp"] + kept + ITEMCOVS].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
