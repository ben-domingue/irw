#!/usr/bin/env python3
# Source: OSF, "The dataset of 'Effects of Shikohin Consumption Contexts on
#   Resilience and Psychological Well-being in Japanese People'",
#   https://osf.io/sydzb/ (file "dataset (shikohin survey) 1.xlsx", deposited 2020).
# Preprint: Ueno M, Watanabe Kodama M (2022). PsyArXiv. doi:10.31234/osf.io/dwyvs
#   (preregistration doi:10.17605/OSF.IO/HW2SE).
# License: CC BY 4.0 on the OSF node (OSF API, checked 2026-12-16).
#
# N = 2,820 Japanese adults, a quota sample: 705 habitual consumers of each of
# four shikohin (alcohol, coffee, tea, tobacco), balanced on sex and five age
# bands. The deposit's `group` (1-40) encodes that cell; the Legend sheet
# decodes it into cov_shikohin, cov_sex and cov_age_band.
#
# Scales, from the Legend sheet (one table each):
#   q1 SPEQ (32 items, 1-7): self-empowerment 1-10, positive mood 11-20,
#      concentration 21-26, social relationship 27-32
#   q2 SRBQ (10 items, 1-7): emotion/cognition regulation 1-7, intake with others 8-10
#   q3-q6 resilience (1-5): understanding / utilization of personal and of
#      environmental resources (20, 29, 20, 30 items)
#   q7 brief PWBS (16 items, 1-6): autonomy 1-4, self-acceptance 5-8,
#      environmental mastery 9-12, positive relations 13-16
# Reverse-keyed items (Legend: q6_25, q6_29, q7_1-q7_4) are shipped RAW and
# flagged itemcov_reverse = 1 (their correlations with the rest of their scale
# are near zero/negative, so they are not recoded in the deposit).
# The deposit has no timestamps, free text or location; nothing is dropped
# except `no` (renamed id) and `group` (decoded).

import io
import sys
import urllib.request
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
URL = "https://osf.io/download/xzk6e/"
SHIKOHIN = ["alcohol", "coffee", "tobacco", "tea"]  # group blocks of 10, Legend order
AGE = ["20-29", "30-39", "40-49", "50-59", "60-69"]

SCALES = {
    1: ("ueno_2020_speq", {range(1, 11): "self_empowerment", range(11, 21): "positive_mood",
                           range(21, 27): "concentration", range(27, 33): "social_relationship"}),
    2: ("ueno_2020_srbq", {range(1, 8): "emotion_cognition_regulation", range(8, 11): "intake_with_others"}),
    3: ("ueno_2020_res_personal_understand", None),
    4: ("ueno_2020_res_personal_utilize", None),
    5: ("ueno_2020_res_environment_understand", None),
    6: ("ueno_2020_res_environment_utilize", None),
    7: ("ueno_2020_pwbs", {range(1, 5): "autonomy", range(5, 9): "self_acceptance",
                           range(9, 13): "environmental_mastery", range(13, 17): "positive_relations"}),
}
REVERSE = {"q6_25", "q6_29", "q7_1", "q7_2", "q7_3", "q7_4"}


def load(local):
    if local:
        return pd.read_excel(local, sheet_name=0)
    req = urllib.request.Request(URL, headers={"User-Agent": "IRW-Finder/1.0"})
    with urllib.request.urlopen(req) as r:
        return pd.read_excel(io.BytesIO(r.read()), sheet_name=0)


def convert(local=None):
    df = load(local)
    assert list(df.columns[:2]) == ["no", "group"]
    df = df.rename(columns={"no": "id"}).copy()
    assert df["id"].is_unique and df["group"].between(1, 40).all()
    g = df["group"].astype(int) - 1
    df = pd.concat([df, pd.DataFrame({
        "cov_shikohin": g.map(lambda x: SHIKOHIN[x // 10]),
        "cov_sex": g.map(lambda x: "male" if x % 10 < 5 else "female"),
        "cov_age_band": g.map(lambda x: AGE[x % 5])})], axis=1)
    assert (df["cov_shikohin"].value_counts() == 705).all()
    covs = ["cov_shikohin", "cov_sex", "cov_age_band"]

    for q, (name, subs) in SCALES.items():
        items = [c for c in df.columns if str(c).startswith(f"q{q}_")]
        long = df.melt(id_vars=["id"] + covs, value_vars=items, var_name="item", value_name="resp")
        long = long.dropna(subset=["resp"])
        long["resp"] = long["resp"].astype(int)
        if subs:
            num = long["item"].str.split("_").str[1].astype(int)
            long["itemcov_subscale"] = num.map(lambda n: next(v for k, v in subs.items() if n in k))
        long["itemcov_reverse"] = long["item"].isin(REVERSE).astype(int)
        long = long[["id", "item", "resp"] + covs + [c for c in long.columns if c.startswith("itemcov_")]]
        long = long.sort_values(["id", "item"]).reset_index(drop=True)
        assert not long.duplicated(["id", "item"]).any()
        fails = [(c.name, c.detail) for c in run_qc(long) if c.status == "fail"]
        assert not fails, (name, fails)
        rep = irw_validate.validate_frame(long, label=name, profile="upload")
        assert rep.conforms and not rep.errors, (name, [(f.check, f.message) for f in rep.errors])
        for f in rep.findings:
            print(f"    [{f.severity}] {name} {f.check}: {f.message[:150]}")
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        long.to_csv(OUT_DIR / f"{name}.csv", index=False)
        print(f"{name}: rows={len(long)} ids={long['id'].nunique()} "
              f"items={long['item'].nunique()} resp={long['resp'].min()}-{long['resp'].max()}")


if __name__ == "__main__":
    convert(sys.argv[1] if len(sys.argv) > 1 else None)
