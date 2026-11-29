#!/usr/bin/env python3
# Source: https://doi.org/10.7910/DVN/VUFJWS
# DOI: 10.7910/DVN/VUFJWS (data)
#   Demo G, Neiva ER, Coura KV, Gomide Junior S, Costa ACR (2021). Replication Data for "Do Organizational Virtues
#     Enhance Work Well-being? The Mediator Role of HRM Practices" [Data set]. Harvard Dataverse.
#   Article: Demo G, et al. (2021). Revista de Administracao Contemporanea. doi:10.1590/1982-7849rac2022200144.en
# License: CC0 1.0 (Dataverse record)
# Data: Database.tab, 286 Brazilian employees, x1-x95 in the order of the deposit's "Research Instrument - without
#   identification.pdf" (Portuguese): Part I 30 organizational moral virtues statements (x1-x30), Part II 32 HRM
#   policies and practices statements (x31-x62), Part III work well-being: 21 affect adjectives (x63-x83, "in the last
#   six months my work has made me ...", 1 = not at all .. 5 = extremely) and 8 realization statements (x84-x91), then
#   four demographics (x92-x95). All items 1-5. The file also holds the authors' composites (BFO, CO, GO, VMO, RS, EN,
#   TDE, CDT, AVDC, RR, PPGP, AP, AN, REA, BET), which were used to check the blocks below.
# Tables (item = position within its part, e.g. v1, hrm1, a1, r1):
#   _org_virtues (v1-v30). The three virtue factors (BFO, CO, GO) are not contiguous and the instrument does not
#     assign items to them, so the scale ships as one table.
#   HRM practices, each block's mean equals the deposit's composite exactly: _hrm_recruitment (RS, hrm1-6),
#     _hrm_involvement (EN, hrm7-15), _hrm_training (TDE, hrm16-18), _hrm_work_conditions (CDT, hrm19-23),
#     _hrm_performance (AVDC, hrm24-28; the composite uses 24-26 and 28 -- hrm27 is the authors' dropped item, kept
#     here), _hrm_rewards (RR, hrm29-32).
#   _positive_affect (AP: alegre, disposto, contente, animado, entusiasmado, feliz, empolgado, orgulhoso, tranquilo =
#     a1, a3, a4, a8, a11, a13, a17, a19, a21), _negative_affect (AN: the other 12 adjectives), _work_realization (REA,
#     r1-r8). Each mean equals the deposit's composite exactly.
# id: a row index.
# Covariates: cov_age (x92), cov_sex (x93), cov_education (x94), cov_tenure (x95). The file stores codes only; the
#   labels follow the instrument's option order (sex: masculino, feminino; education: ensino fundamental .. doutorado;
#   tenure: < 1 year, 1-5, 5-10, > 10 years).
# Not carried: CONT and MAH_1 (row counter and Mahalanobis distance), filter_$ (1 for every row), the composites.
# Screens: no whole-row duplicates (0, pinned). PII: none.
# Item text: the Portuguese statements are in the instrument PDF; not shipped here.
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
URL = "https://dataverse.harvard.edu/api/access/datafile/5371933"
N_ROWS = 286
EXPECTED_DUP_ROWS = 0


def x(a, b):
    return [f"x{i}" for i in range(a, b + 1)]


POS = [1, 3, 4, 8, 11, 13, 17, 19, 21]
NEG = [i for i in range(1, 22) if i not in POS]
# table -> (source columns, item prefix offset, composite to check or None)
BLOCKS = {
    "demo_2021_org_virtues": (x(1, 30), None),
    "demo_2021_hrm_recruitment": (x(31, 36), "RS"),
    "demo_2021_hrm_involvement": (x(37, 45), "EN"),
    "demo_2021_hrm_training": (x(46, 48), "TDE"),
    "demo_2021_hrm_work_conditions": (x(49, 53), "CDT"),
    "demo_2021_hrm_performance": (x(54, 58), None),
    "demo_2021_hrm_rewards": (x(59, 62), "RR"),
    "demo_2021_positive_affect": ([f"x{62 + i}" for i in POS], "AP"),
    "demo_2021_negative_affect": ([f"x{62 + i}" for i in NEG], "AN"),
    "demo_2021_work_realization": (x(84, 91), "REA"),
}


def code(col):
    i = int(col[1:])
    if i <= 30:
        return f"v{i}"
    if i <= 62:
        return f"hrm{i - 30}"
    if i <= 83:
        return f"a{i - 62}"
    return f"r{i - 83}"


COV_MAPS = {
    "cov_sex": ("x93", {1: "male", 2: "female"}),
    "cov_education": ("x94", {1: "elementary", 2: "secondary", 3: "higher", 4: "masters", 5: "doctorate"}),
    "cov_tenure": ("x95", {1: "lt1_year", 2: "1_5_years", 3: "5_10_years", 4: "gt10_years"}),
}


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_csv(io.BytesIO(r.content), sep="\t")
    assert len(d) == N_ROWS and (d["filter_$"] == 1).all(), len(d)
    assert int(d[x(1, 95)].duplicated().sum()) == EXPECTED_DUP_ROWS
    assert (d[["x54", "x55", "x56", "x58"]].mean(axis=1) - d["AVDC"]).abs().max() < 1e-9
    d["id"] = range(1, len(d) + 1)
    d["cov_age"] = d["x92"]
    covs = ["cov_age"]
    for cov, (src, mp) in COV_MAPS.items():
        d[cov] = d[src].map(mp)
        assert d[cov].notna().sum() == d[src].notna().sum(), cov
        covs.append(cov)
    used = set(x(1, 95)) | {"CONT", "MAH_1", "filter_$", "id"} | set(covs) | \
        {"BFO", "CO", "GO", "VMO", "RS", "EN", "TDE", "CDT", "AVDC", "RR", "PPGP", "AP", "AN", "REA", "BET"}
    assert not [c for c in d.columns if c not in used]
    total = 0
    for name, (cols, comp) in BLOCKS.items():
        if comp:
            assert (d[cols].mean(axis=1) - d[comp]).abs().max() < 1e-9, (name, comp)
        t = d[["id"] + covs + cols].rename(columns={c: code(c) for c in cols})
        t = t.melt(id_vars=["id"] + covs, var_name="item", value_name="resp").dropna(subset=["resp"])
        assert t["resp"].between(1, 5).all() and (t["resp"] % 1 == 0).all(), name
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(1, 6)) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
