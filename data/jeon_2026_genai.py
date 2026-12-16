#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/_b_Understanding_the_Contingent_Effect_of_b_b_Different_b_b_b_b_Support_b_b_Types_b_b_and_Social_Influences_on_Use_Intention_for_Generative_AI_b_b_A_Dual-Pathway_Model_of_Affective_and_Functional_Aspects_of_GenAI_on_Cognitive_Perceptions_b_/33004250
# DOI: 10.6084/m9.figshare.33004250.v1 (data)
#   Jeon, M. (2026). Understanding the Contingent Effect of Different Support Types and Social Influences on Use
#   Intention for Generative AI [Data set]. figshare.
# License: CC BY 4.0 (DataCite record; the figshare API returns no licence)
# Data: rawData_GenAI.xlsx, 403 Prolific respondents who use generative AI, items on 1-7. Eight blocks, one table
#   each: perceived human-likeness (Human, 4), coolness (Cool, 5), adaptability (Adapt, 4), intelligence (Intelli, 3),
#   output quality (Quality, 5), psychological empowerment (Empower, 4), social influence (Social, 3), use intention
#   (Use, 3).
# Covariates: support type (task / emotion), GenAI use frequency, main task type, sex, age.
# Screens: 5 straightliners; 2 repeated answer rows, both uniform strings.
# PII: PROLIFIC_ID dropped; id is the row number.
# Item text: not shipped -- the deposit holds codes only.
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
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://ndownloader.figshare.com/files/66694229"
N_ROWS = 403
EXPECTED_DUP_ROWS = 2
EXPECTED_STRAIGHTLINERS = 5
ID_COL = None
P = "jeon_2026_genai_"
PARTS = [("Human", "humanlikeness", 4), ("Cool", "coolness", 5), ("Adapt", "adaptability", 4),
         ("Intelli", "intelligence", 3), ("Quality", "quality", 5), ("Empower", "empowerment", 4),
         ("Social", "social_influence", 3), ("Use", "use_intention", 3)]
BLOCKS = {P + name: [f"{p}{i}" for i in range(1, n + 1)] for p, name, n in PARTS}
PERMITTED = {k: [1, 2, 3, 4, 5, 6, 7] for k in BLOCKS}
RECODE = {}
COVS = {"Support type": ("cov_support_type", {"Task": "task", "Emotion": "emotion"}),
        "Howoften": ("cov_use_frequency", {"every day": "every_day", "often": "often", "sometimes": "sometimes",
                                           "occasionally": "occasionally"}),
        "Tasktype": ("cov_task_type", None), "sex": ("cov_sex", {"Male": "male", "Female": "female"}),
        "Age": ("cov_age", None)}
DERIVED = {}
NOT_CARRIED = {"No.": "row number", "PROLIFIC_ID": "platform id (PII), replaced by the row number"}


def load():
    d = pd.read_excel(io.BytesIO(get(URL)))
    d.columns = [c.strip() for c in d.columns]
    d["Tasktype"] = d["Tasktype"].str.strip().str.replace(" ", "_")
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
