#!/usr/bin/env python3
# Source: https://zenodo.org/records/7153449
# DOI: 10.5281/zenodo.7153449 (data)
#   Bauwens, R. (2022). Three datasets for the validation of a digital leadership inventory [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: three Qualtrics/SPSS files from Prolific samples of employees rating their supervisor, all 1-7 (strongly
#   disagree ... strongly agree): ScaleConstruction_B_Raw.sav (study 1, 482), Study2_DLI_raw.sav (362),
#   Study3_DLI_raw.sav (491). The digital leadership inventory's dimensions, one table each and stacked over the studies
#   with cov_study (same instrument, shortened after study 1): networked (NET), open (OP), participative (PL), adaptive
#   agility (ADA), proactive agility (PRA), leader trust (TR), digital skills (DS); adaptation (ARE) was asked in
#   study 1 only. Item codes are study 1's; study 2 and 3 items are matched to them by their SPSS label text (study 3's
#   PRA7 "implements" = study 1's PRA11 "implement"), asserted. In study 1 TR, DS and ARE are stored reversed
#   (value labels 1 = strongly agree) and the file's TRr / DSr / AREr columns, 8 minus the raw value, are used.
#   Study 3 adds sixteen scales, one table each (study 3 rows only, tables bauwens_2022_s3_*), named from the SPSS
#   labels and score names:
#   e-leadership (ELED), leader effectiveness (LEF), laissez-faire (LAF), work engagement (EN), exhaustion (EX),
#   perceived usefulness (PU) and ease of use (PE) of work technology, technostress creators overload (OL), invasion
#   (IV), complexity (CP), insecurity (IN), uncertainty (UN), technostress inhibitors literacy facilitation (LF),
#   technical support provision (SP), involvement facilitation (IF), and a recycling scale (RECYL).
# Covariates: study, gender, age, education, years of experience (band), extent the job involves digital technology.
# Screens: 2 straightliners; 0 repeated answer rows.
# PII: Prolific IDs (Q29 / ID and PROLIFIC_PID) dropped; id is the row number over the three studies. Free-text
#   comments and "other sector" text dropped.
# Item text: not shipped -- the English stems are the SPSS variable labels; cheap later.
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
BASE = "https://zenodo.org/api/records/7153449/files/"
FILES = {1: "ScaleConstruction_B_Raw.sav", 2: "Study2_DLI_raw.sav", 3: "Study3_DLI_raw.sav"}
N_ROWS = 482 + 362 + 491
EXPECTED_DUP_ROWS = 0
EXPECTED_STRAIGHTLINERS = 2
ID_COL = None
P = "bauwens_2022_"
DLI = [("NET", "dli_networked"), ("OP", "dli_open"), ("PL", "dli_participative"), ("ADA", "dli_adaptive_agility"),
       ("PRA", "dli_proactive_agility"), ("TR", "dli_leader_trust"), ("DS", "dli_digital_skills"),
       ("ARE", "dli_adaptation")]
S3 = [("ELED", "e_leadership"), ("LEF", "leader_effectiveness"), ("LAF", "laissez_faire"), ("EN", "engagement"),
      ("EX", "exhaustion"), ("PU", "tech_usefulness"), ("PE", "tech_ease_of_use"), ("OL", "techno_overload"),
      ("IV", "techno_invasion"), ("CP", "techno_complexity"), ("IN", "techno_insecurity"),
      ("UN", "techno_uncertainty"), ("LF", "inhib_literacy"), ("SP", "inhib_tech_support"),
      ("IF", "inhib_involvement"), ("RECYL", "recycling")]
BLOCKS = {}
PERMITTED = {}
RECODE = {}
EDU = {1: "primary", 2: "secondary", 3: "bachelor", 4: "master", 5: "doctorate"}
EXP = {1: "under_5", 2: "6-10", 3: "11-20", 4: "21-25", 5: "over_25"}
DIG = {1: "very_small", 2: "small", 3: "large", 4: "very_large"}
COVS = {"study": ("cov_study", None), "gender": ("cov_gender", {1: "man", 2: "woman", 3: "none_of_the_above"}),
        "age": ("cov_age", None), "edu": ("cov_education", EDU), "experience": ("cov_experience_years", EXP),
        "digital": ("cov_job_digital_extent", DIG)}
DERIVED = {}
NOT_CARRIED = {}
COVSRC = {1: {"gender": "gender", "age": "age", "edu": "edu", "experience": "experience", "digital": "digital"},
          2: {"gender": "Q11", "age": "Q18", "edu": "Q12", "experience": "Q13", "digital": "Q31"},
          3: {"gender": "Gender", "age": "Age", "edu": "Education", "experience": "Tenure", "digital": "Techjob"}}


def read_sav(url):
    import tempfile
    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as f:
        f.write(get(url))
        f.flush()
        return pyreadstat.read_sav(f.name)


def norm(label):
    return re.sub(r"[^a-z]", "", label.split("-", 1)[1].lower())


def load():
    dli = "|".join(p for p, _ in DLI)
    parts, key = [], {}
    for s, fn in FILES.items():
        d, m = read_sav(BASE + fn.replace(" ", "%20") + "/content")
        out = {"study": pd.Series(s, index=d.index)}
        for k, c in COVSRC[s].items():
            out[k] = d[c]
        used = set(COVSRC[s].values())
        for c in d.columns:
            if not re.match(rf"^({dli})\d+$", c):
                continue
            src = c + "r" if s == 1 and re.match(r"^(TR|DS|ARE)\d+$", c) else c
            if s == 1:
                assert ((d[src] == 8 - d[c]) | d[c].isna()).mean() > 0.99 or src == c, c
                key[norm(m.column_names_to_labels[c])] = c
                code = c
            elif s == 3 and c == "PRA7":
                code = "PRA11"
            else:
                code = key[norm(m.column_names_to_labels[c])]
            assert re.sub(r"\d+$", "", code) == re.sub(r"\d+$", "", c), (s, c, code)
            out[code] = d[src]
            used |= {c, src}
        if s == 3:
            for p, _ in S3:
                for c in [c for c in d.columns if re.match(rf"^{p}\d+$", c)]:
                    out[c] = d[c]
                    used.add(c)
        dropped = [c for c in d.columns if c not in used]
        for c in dropped:
            assert re.match(r"^(ResponseId|Progress|Duration__in_seconds_|Finished|Q14|Q30|Q32|Q29|ID|PROLIFIC_PID|"
                            r"Q16|sector|sector_txt|Q15|Q15_9_TEXT|Sector|Sector_8_TEXT|Commute|Exercise|s_\w+|d_\w+|"
                            r"digital|(TR|DS|ARE)\d+r)$", c), (s, c)
        parts.append(pd.DataFrame(out))
    d = pd.concat(parts, ignore_index=True)
    for p, name in DLI:
        BLOCKS[P + name] = sorted([c for c in d.columns if re.match(rf"^{p}\d+$", c)], key=lambda c: int(c[len(p):]))
    for p, name in S3:
        BLOCKS[P + "s3_" + name] = sorted([c for c in d.columns if re.match(rf"^{p}\d+$", c)],
                                          key=lambda c: int(c[len(p):]))
    for k in BLOCKS:
        PERMITTED[k] = [1, 2, 3, 4, 5, 6, 7]
    for c in ["edu", "experience", "digital", "gender"]:
        d[c] = d[c].astype("Int64")
    return d


def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    # whole-row duplicates over the item columns; every one was examined (see header)
    dups = int(num.duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("repeated answer rows", dups)
    straight = int((num.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, ("straightliners", straight)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL].astype(int)
    else:
        d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        if mapping is None:
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(mapping)
            assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov,
                                                                   sorted(d.loc[d[cov].isna(), src].dropna().unique()))
        covs.append(cov)
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs) | set(DERIVED)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert len(items) >= 3, (name, "fewer than three items")
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        if name in RECODE:
            t["resp"] = t["resp"].map(RECODE[name])
            assert t["resp"].notna().all(), (name, "unmapped response")
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
