#!/usr/bin/env python3
# Source: https://zenodo.org/records/23269868
# DOI: 10.5281/zenodo.23269868 (data)
#   Flogie A (2026). Teachers' Perceptions of Institutional Conditions, Responsibility, and Influence in Generative AI Use:
#   Survey Data from Slovenian Primary and Secondary Schools (2026) [Data set]. Zenodo.
# License: CC BY 4.0
# Data: GAIRT-SI-2026_data_anonymised.csv, 436 Slovenian teachers, January-February 2026. The six item blocks whose construct
#   the codebook names: leadership encouragement (Q10, 1-7), responsibility (Q11, 1-5), influence (Q24_2, 1-5), governance
#   (Q12, Q13a-b, 1-5), capability to teach about generative AI (Q20, 1-7), discomfort with its ethics (Q24, 1-7).
#   The codebook marks the scale anchors "[VERIFY anchors]", so only the numeric range is certain.
#   Q13c is a different construct (rule avoidance) on its own. Q19, Q21-Q23 have neither construct nor wording.
# Covariates: gender, years of service (band), school level, labelled from the codebook.
# PII: none; the author banded service and withheld open text.
# Item text: not shipped -- the codebook paraphrases some items and leaves the rest "[ADD ITEM TEXT]".
# Screens: 22 repeated answer rows and 21 straight-lined rows over all item columns; pinned below.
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
URL = "https://zenodo.org/api/records/23269868/files/GAIRT-SI-2026_data_anonymised.csv/content"
N_ROWS = 436
EXPECTED_DUP_ROWS = 22
EXPECTED_STRAIGHTLINERS = 21
BLOCKS = {
    "flogie_2026_leadership_encouragement": [
        "Q10a", "Q10b", "Q10c", "Q10d"],
    "flogie_2026_responsibility": [
        "Q11a", "Q11b", "Q11c"],
    "flogie_2026_influence": [
        "Q24_2a", "Q24_2b", "Q24_2c"],
    "flogie_2026_ai_governance": [
        "Q12a", "Q12b", "Q12c", "Q12d", "Q12e", "Q13a", "Q13b"],
    "flogie_2026_ai_capability": [
        "Q20a", "Q20b", "Q20c", "Q20d"],
    "flogie_2026_ai_ethics_discomfort": [
        "Q24a", "Q24b", "Q24c", "Q24d", "Q24e", "Q24f"],
}
PERMITTED = {
    "flogie_2026_leadership_encouragement": list(range(1, 8)),
    "flogie_2026_responsibility": list(range(1, 6)),
    "flogie_2026_influence": list(range(1, 6)),
    "flogie_2026_ai_governance": list(range(1, 6)),
    "flogie_2026_ai_capability": list(range(1, 8)),
    "flogie_2026_ai_ethics_discomfort": list(range(1, 8)),
}
# source column -> (covariate, value map or None to keep the source value)
COVS = {
    'Q1': ('cov_gender', {1: 'female', 2: 'male'}),
    'Q2_band': ('cov_years_of_service', {1: '0-5', 2: '6-10', 3: '11-20', 4: '21-30', 5: '31+'}),
    'Q3': ('cov_school_level', {1: 'primary years 4-6', 2: 'primary years 7-9', 3: 'upper secondary', 4: 'other'}),
}
NOT_CARRIED = {
    'id': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q4': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q5': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q6': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q7': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q8': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q9': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q13c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q14a': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q14b': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q14c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q14d': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q14e': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q16': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q17': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q19a': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q19b': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q19c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q19d': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q21a': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q21b': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q21c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q21d': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q22a': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q22b': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q22c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q22d': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q23a': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q23b': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q23c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q23d': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q23e': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q23f': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q25a': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q25b': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q25c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q25d': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q25e': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q25f': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q25g': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q26a': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q26b': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q26c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q26d': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q26e': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q26f': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q26g': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q27a': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q27b': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q27c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q28a': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q28b': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q28c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q28d': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q28e': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q29a': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q29b': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'Q29c': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'dokoncano': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'spol': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'stopnja': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14_vsota': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14_veljaven': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14_ucitelj': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14_sola': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14_sistem': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14_ponudnik': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14_ucenci_starsi': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14s_ucitelj': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14s_sola': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14s_sistem': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14s_ponudnik': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q14s_ucenci_starsi': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q16_ucitelj': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q16': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
    'q27_uporaba': 'background, single question, vignette, derived variable, or block with no construct in the codebook',
}


def load():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_csv(io.BytesIO(r.content))
    d.columns = [str(c).strip() for c in d.columns]
    return d


def main():
    d = load()
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    unbalanced = set(d.columns) - set(items_all) - set(COVS) - set(NOT_CARRIED)
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    num = d[items_all].apply(pd.to_numeric, errors="raise")
    d[items_all] = num
    full = num.dropna(how="all")
    assert int(full.duplicated().sum()) == EXPECTED_DUP_ROWS, int(full.duplicated().sum())
    straight = int((full.nunique(axis=1) == 1).sum())
    assert straight == EXPECTED_STRAIGHTLINERS, straight
    d["id"] = range(1, len(d) + 1)
    covs = []
    for src, (cov, mapping) in COVS.items():
        d[cov] = d[src] if mapping is None else d[src].map(mapping)
        assert d[cov].notna().sum() == d[src].notna().sum(), ("unmapped covariate value", cov)
        covs.append(cov)
    for c, why in NOT_CARRIED.items():
        print(f"not carried: {c!r} -- {why}")
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and len(items) >= 3, name
        perm = PERMITTED[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        assert t["resp"].isin(perm).all(), (name, sorted(t.resp.unique()))
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        assert t.id.nunique() >= 100, name
        fails = [c for c in run_qc(t, permitted_values=perm) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        print(name, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
