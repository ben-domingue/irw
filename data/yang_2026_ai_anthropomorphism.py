#!/usr/bin/env python3
# Source: https://zenodo.org/records/21882563
# DOI: 10.5281/zenodo.21882563 (data)
#   Yang, Y. (2026). The Effect of AI Anthropomorphism on Perceived AI Threat: A Parasocial Interaction Perspective
#   [Data set]. Zenodo. https://doi.org/10.5281/zenodo.21882563
# License: CC BY 4.0
# Data: 761 Chinese-speaking adults in three studies of AI chat tools (Yang 2026, Zenodo).
#   yang_2026_ai_anthropomorphism_s1 -- Perceived human-likeness of AI, study 1 scale, 6 items.
#   yang_2026_ai_anthropomorphism -- Perceived human-likeness of AI: intentions, free will, emotions, consciousness
#     and thoughts, 5 items; studies 2 and 3.
#   yang_2026_ai_parasocial -- Parasocial interaction with an AI tool, 11 items; all three studies.
#   yang_2026_ai_uncanny -- Uncanny feelings about an AI tool, 3 items; all three studies.
#   yang_2026_ai_competence -- Perceived competence of an AI tool, 5 items; all three studies.
#   yang_2026_ai_warmth -- Perceived warmth of an AI tool, 4 items; studies 1 and 2.
#   yang_2026_ai_self_efficacy -- Self-efficacy with the help of AI, 6 items; all three studies.
#   yang_2026_ai_threat -- Perceived threat of AI: realistic THR1-THR5, to human identity THR6-THR10, 10 items;
#     studies 1 and 2.
#   yang_2026_ai_threat_s3 -- Perceived threat of AI: to human uniqueness THRC1-THRC5, realistic THRC6-THRC10, 10
#     items; study 3.
#   yang_2026_ai_deprivation -- Relative deprivation compared with AI, 5 items; study 1.
#   yang_2026_ai_self_dehumanization -- Self-dehumanization, 8 items; study 1.
# Item codes are assigned here. Study 3's ten threat columns are named only by dimension and number, so they are not
#   matched to the wording of studies 1 and 2 and stand in a table of their own. Shipped as stored: THR2 (AI will not
#   replace workers) correlates positively with the other threat items, so the source seems to have reversed it; DEH5
#   correlates negatively with the rest. The totals in the files are the plain sums of these columns. cov_condition is
#   the group of studies 2 (1-3) and 3 (1-2), which the files do not label; mean human-likeness rises with it.
# Covariates: study, age, experimental group; sex and education are coded without a key. PII: none carried.
# Item text: not shipped; the files' column names carry the Chinese wording.
import io
import sys
from pathlib import Path

import pandas as pd
import tempfile
import pyreadstat
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://zenodo.org/records/21882563/files/{}?download=1"
N_ROWS = 761
# rows whose answers repeat an earlier row on every item of the battery, with at least MIN_DISTINCT different answers
REPEATS_DROPPED = 0
MIN_DISTINCT = 3


def rng(prefix, lo, hi, suffix=""):
    return [f"{prefix}{i}{suffix}" for i in range(lo, hi + 1)]


STUDIES = {1: "Study%201.sav", 2: "Study%202.sav", 3: "Study%203.sav"}
STEMS = {
    "ANTH1": "该AI有自己的意图", "ANTH2": "该AI拥有自由的意志", "ANTH3": "该AI能够体验情感", "ANTH4": "该AI是有意识的", "ANTH5": "该AI有自己的想法",
    "PSI1": "我认为该AI是一个正常且真实的人", "PSI2": "该AI似乎知道我脑海中想的是什么", "PSI3": "我相信该AI提供给我的消息",
    "PSI4": "我对该AI提供给我的信息十分感兴趣", "PSI5": "如果我在报纸", "PSI6": "如果该AI变成了真实的人", "PSI7": "如果AI在聊天时",
    "PSI8": "如果我很久不和AI聊天", "PSI9": "如果AI不能够正确理解", "PSI10": "当我结束了和AI的聊天时", "PSI11": "如果有人说AI的坏话",
    "UNC1": "我对该AI感到毛骨悚然", "UNC2": "我对该AI感到不安", "UNC3": "我对该AI感到心神不宁",
    "COMP1": "我认为该AI是有能力的", "COMP2": "我认为该AI是自信的", "COMP3": "我认为该AI是独当一面的", "COMP4": "我认为该AI是聪明的",
    "COMP5": "我认为该AI是积极进取的",
    "WARM1": "我认为该AI是有耐心的", "WARM2": "我认为该AI是温暖的", "WARM3": "我认为该AI是性情温和的", "WARM4": "我认为该AI是真诚的",
    "SE1": "如果有人反对我", "SE2": "在AI的帮助下", "SE3": "通过使用AI", "SE4": "借助AI的智慧", "SE5": "面对困难", "SE6": "无论发生什么情况",
}
BLOCKS = {
    "yang_2026_ai_anthropomorphism_s1": rng("ANTHA", 1, 6),
    "yang_2026_ai_anthropomorphism": rng("ANTH", 1, 5),
    "yang_2026_ai_parasocial": rng("PSI", 1, 11),
    "yang_2026_ai_uncanny": rng("UNC", 1, 3),
    "yang_2026_ai_competence": rng("COMP", 1, 5),
    "yang_2026_ai_warmth": rng("WARM", 1, 4),
    "yang_2026_ai_self_efficacy": rng("SE", 1, 6),
    "yang_2026_ai_threat": rng("THR", 1, 10),
    "yang_2026_ai_threat_s3": rng("THRC", 1, 10),
    "yang_2026_ai_deprivation": rng("DEP", 1, 5),
    "yang_2026_ai_self_dehumanization": rng("DEH", 1, 8),
}
PERMITTED = {
    "yang_2026_ai_anthropomorphism_s1": range(1, 6),
    "yang_2026_ai_anthropomorphism": range(1, 8),
    "yang_2026_ai_parasocial": range(1, 6),
    "yang_2026_ai_uncanny": range(1, 6),
    "yang_2026_ai_competence": range(1, 6),
    "yang_2026_ai_warmth": range(1, 6),
    "yang_2026_ai_self_efficacy": range(1, 5),
    "yang_2026_ai_threat": range(1, 8),
    "yang_2026_ai_threat_s3": range(1, 8),
    "yang_2026_ai_deprivation": range(1, 7),
    "yang_2026_ai_self_dehumanization": range(1, 8),
}
# cells outside the documented scale, or fractional because a mean was filled in for a missing answer
CELLS_DROPPED = {}
ITEMCOVS = []
# source column -> output column (cov_* unless it is a design column of the standard)
COVS = {'study': 'cov_study', 'age': 'cov_age', 'condition': 'cov_condition'}
# source columns left out, and why; a trailing * matches a prefix
NOT_CARRIED = {}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def load():
    parts = []
    for k, name in STUDIES.items():
        with tempfile.NamedTemporaryFile(suffix=".sav") as f:
            f.write(fetch(URL.format(name)).getvalue())
            f.flush()
            s, _ = pyreadstat.read_sav(f.name)
        assert len(s) == {1: 376, 2: 226, 3: 159}[k]
        # the wording starts the column name, so scales asked in another order in study 3 still line up
        ren = {}
        for code, stem in STEMS.items():
            hit = [c for c in s.columns if c.startswith(stem)]
            assert len(hit) <= 1, (k, code, hit)
            if hit:
                ren[hit[0]] = code
        cols = list(s.columns)
        if k == 1:
            ren |= dict(zip(cols[8:14], rng("ANTHA", 1, 6))) | dict(zip(cols[49:59], rng("THR", 1, 10)))
            ren |= dict(zip(cols[60:65], rng("DEP", 1, 5))) | dict(zip(cols[66:74], rng("DEH", 1, 8)))
        if k == 2:
            ren |= dict(zip(cols[47:57], rng("THR", 1, 10)))
        if k == 3:
            ren |= dict(zip(cols[36:46], rng("THRC", 1, 10)))
        ren |= {"性别": "sex", "年龄": "age", "组别": "condition"}
        s = s.rename(columns=ren)
        s["id"] = [f"s{k}_{i}" for i in range(1, len(s) + 1)]
        s["study"] = k
        keep = ["id", "study", "age"] + (["condition"] if "condition" in s else [])
        parts.append(s[keep + [c for v in BLOCKS.values() for c in v if c in s]])
    d = pd.concat(parts, ignore_index=True)
    have = d.groupby("study").count()
    want = {"ANTH1": [0, 226, 159], "PSI11": [376, 226, 159], "UNC1": [376, 226, 159], "COMP5": [376, 226, 159],
            "WARM4": [376, 226, 0], "SE6": [376, 226, 159], "THR1": [376, 226, 0], "THRC1": [0, 0, 159]}
    assert all(have[c].tolist() == v for c, v in want.items()), have[list(want)]
    d["age"] = d["age"].astype("Int64")
    d["condition"] = d["condition"].astype("Int64")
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
