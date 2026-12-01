#!/usr/bin/env python3
# Source: https://data.mendeley.com/datasets/rx2jyc7ytr
# DOI: 10.17632/rx2jyc7ytr (data); article 10.1007/s43621-025-01182-0
#   Alkandi I (2024). Nexus Between Environmental Practices and Business Performance: The Mediating Role of
#   Corporate Social Responsibility in Emerging Economy [Data set]. Mendeley Data.
# License: CC BY 4.0 (Mendeley record)
# Data: one workbook, 266 managers (one per firm), the statements as column headers, 1-5. Blocks from the article's
#   supplementary questionnaire (ESM 1): Section Two green practices (5), Section Three CSR (4), Section Four green
#   marketing (4), Section Five business performance as environmental (4), operational (3) and marketing (6)
#   performance, one table. The file orders the columns GP, EP, OP, MP, CSR, GM; the first item of each block is
#   asserted against the questionnaire wording. Codes GP1.., EP1.., OP1.., MP1.., CSR1.., GM1.. are IRW's, by the
#   questionnaire's numbering.
# Covariates: firm age band, employee-count band, industry sector, respondent experience band, job level.
#   Dropped: Timestamp; consent (constant).
# Screens: 3 whole-row duplicates, all straightliners; kept, pinned. One timestamp per row.
# PII: none.
# Item text: not shipped this batch -- English stems are the column headers and the ESM 1 questionnaire.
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
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://data.mendeley.com/public-files/datasets/rx2jyc7ytr/files/f1856472-4216-428b-a62d-4f45ceff82be/file_downloaded"
N_ROWS = 266
EXPECTED_DUP_ROWS = 3
ID_COL = None
FILE_ORDER = ([f"GP{i}" for i in range(1, 6)] + [f"EP{i}" for i in range(1, 5)] + [f"OP{i}" for i in range(1, 4)]
              + [f"MP{i}" for i in range(1, 7)] + [f"CSR{i}" for i in range(1, 5)] + [f"GM{i}" for i in range(1, 5)])
FIRST = {"GP1": "Our Company avoids the discharge", "EP1": "There has been an improvement in the company",
         "OP1": "There has been reduction on costs", "MP1": "Relative to our competitors, we have stronger growth",
         "CSR1": "Our company contributes to campaigns", "GM1": "Our company increasing turnover"}
BLOCKS = {
    "alkandi_2024_green_practices": [c for c in FILE_ORDER if c.startswith("GP")],
    "alkandi_2024_csr": [c for c in FILE_ORDER if c.startswith("CSR")],
    "alkandi_2024_green_marketing": [c for c in FILE_ORDER if c.startswith("GM")],
    "alkandi_2024_business_performance": [c for c in FILE_ORDER if c[:2] in ("EP", "OP", "MP")],
}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {"Firm Age (years)": "cov_firm_age", "Number of Employees": "cov_firm_employees",
        "Industry Sector": "cov_industry_sector", "Experience": "cov_experience", "Job position": "cov_job_position"}
COV_FUNCS = {}
NOT_CARRIED = {"Timestamp": "submission timestamp", "consent": "consent, constant Agree"}


def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in d.columns]
    consent = [c for c in d.columns if c.startswith("I consent")]
    assert len(consent) == 1 and d[consent[0]].nunique() == 1
    stems = list(d.columns[7:33])
    assert len(stems) == 26
    for code, start in FIRST.items():
        assert stems[FILE_ORDER.index(code)].startswith(start), (code, stems[FILE_ORDER.index(code)])
    return d.rename(columns={**dict(zip(stems, FILE_ORDER)), consent[0]: "consent"})



def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load(get(URL))
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicate submissions, over the substantive columns (items + covariate sources)
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = list(COVS.values())
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs)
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
