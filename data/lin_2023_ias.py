"""Lin et al. (2023) Chinese Interoceptive Accuracy Scale converter (OSF bx7je).

Source: OSF project "Translation and psychometric testing of the Chinese
  version of the Interoceptive Accuracy Scale (IAS)", https://osf.io/wzq4x/,
  data component https://osf.io/bx7je/ (".sav data for SPSS": Study 1 & 3.sav,
  Study 2.sav). Issue: ben-domingue/irw#294.
License: CC BY-NC-SA 4.0, the license.txt in the project's files (osf.io/wzq4x,
  added 2025-07-12; both nodes' licence field reads "Other"). Checked 2026-12-16.

Conversion by @aanyatash (branch aanya/lin_2023_ias, PR #2288); this version
downloads from OSF, drops the pain measures, and validates before writing.

Processing notes:
  * lin_2023_phq9 has 8 items. PHQ-9 item 9 (suicidal ideation) was never
    deposited so Study 2.sav contains only PHQ9_1 to PHQ9_8.
  * lin_2023_tas has 12 items. Only the DIF and DDF subscales of the TAS-20
    are present.
  * Ids. Study 1 & 3.sav ids are sample x 10,000 + ID. Study 2.sav uses hc001 /
    cp001 ids for the same 500 people who are samples 2 and 3 of Study 1 & 3.sav.
    The deposit does not link them, so the mapping is inferred here by an exact
    match on all 20 IAS item responses plus age and sex. The script asserts the
    key is unique on both sides and that the merge is one-to-one,
    so phq9, phq15 and tas carry the same ids as lin_2023_ias.
  * lin_2023_ias and lin_2023_iats are two different scales answered by the same
    people at one administration on one id axis.
  * cov_sample is the deposit's sample label (value labels: Study 1, Study 2 hc,
    Study 2 cp, community pretest). The four pain measures of Study 2
    (pain-free days, average intensity, pain now, pain disability) and the
    random split-half flag (randSub) are not carried.
"""
from __future__ import annotations

import sys
import tempfile
import urllib.request
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
URLS = {"Study 1 & 3.sav": "https://osf.io/download/zycw7/",
        "Study 2.sav": "https://osf.io/download/zb5qa/"}

IAS_ITEMS = ["Heart", "HUNGR", "BREAT", "Thirs", "URINA", "Defec", "TASTE",
             "VOMIT", "Sneez", "COUGH", "TEMPE", "SEXAR", "WIND", "Burp",
             "MUSCL", "Bruis", "PAIN", "BloSu", "Touch", "ITCH"]
SAMPLE_LABEL = {1: "study1", 2: "study2_healthy_control",
                3: "study2_chronic_pain", 4: "community_pretest"}


def _read(name: str, local: str | None) -> pd.DataFrame:
    if local:
        path = str(Path(local) / name)
    else:
        req = urllib.request.Request(URLS[name], headers={"User-Agent": "IRW-Finder/1.0"})
        with urllib.request.urlopen(req) as r:
            tmp = tempfile.NamedTemporaryFile(suffix=".sav", delete=False)
            tmp.write(r.read())
            tmp.close()
        path = tmp.name
    df, _ = pyreadstat.read_sav(path, apply_value_formats=False)
    return df


def _melt(df: pd.DataFrame, items: list[str], cov_cols: list[str]) -> pd.DataFrame:
    long = df.melt(id_vars=["id"] + cov_cols, value_vars=items,
                   var_name="item", value_name="resp").dropna(subset=["resp"])
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    long["resp"] = long["resp"].astype(int)
    long = long[["id", "item", "resp"] + [c for c in long.columns if c not in ("id", "item", "resp")]]
    return long.sort_values(["id", "item"], kind="stable").reset_index(drop=True)


def _write(df: pd.DataFrame, name: str) -> None:
    assert not df.duplicated(["id", "item"]).any(), name
    fails = [(c.name, c.detail) for c in run_qc(df) if c.status == "fail"]
    assert not fails, (name, fails)
    rep = irw_validate.validate_frame(df, label=name, profile="upload")
    assert rep.conforms and not rep.errors, (name, [(f.check, f.message) for f in rep.errors])
    for f in rep.findings:
        print(f"    [{f.severity}] {name} {f.check}: {f.message[:160]}")
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(df):,}, ids={df['id'].nunique()}, "
          f"items={df['item'].nunique()}, resp=[{df['resp'].min()},{df['resp'].max()}]")


def build(local: str | None = None) -> None:
    df1 = _read("Study 1 & 3.sav", local)
    df1["id"] = df1["sample"].astype(int) * 10_000 + df1["ID"].astype(int)
    df1["cov_sample"] = df1["sample"].astype(int).map(SAMPLE_LABEL)
    df1["cov_gender"] = df1["sex_dummy"].map({0: "female", 1: "male"})
    df1["cov_age"] = df1["age"]
    assert df1["id"].is_unique and df1["cov_sample"].notna().all()

    df2 = _read("Study 2.sav", local)
    df2["cov_gender"] = df2["Sex"].map({"女": "female", "男": "male"})
    df2["cov_age"] = df2["Age"]

    key = IAS_ITEMS + ["cov_age", "cov_gender"]
    ref = df1.loc[df1["sample"].isin([2, 3]), key + ["id", "cov_sample"]]
    assert not ref.duplicated(key).any() and not df2.duplicated(key).any()
    df2 = df2.merge(ref, on=key, how="left", validate="one_to_one")
    assert df2["id"].notna().all() and df2["id"].nunique() == len(df2) == len(ref)
    df2["id"] = df2["id"].astype(int)
    # group (0/1) must agree with the matched sample (healthy control / chronic pain)
    assert (df2["group"].map({0: "study2_healthy_control", 1: "study2_chronic_pain"})
            == df2["cov_sample"]).all()

    covs = ["cov_sample", "cov_gender", "cov_age"]
    _write(_melt(df1, IAS_ITEMS, covs), "lin_2023_ias")

    at_cols = ["id"] + covs + [f"at_{c.lower()}" for c in IAS_ITEMS]
    iats = df1.loc[df1["sample"].isin([1, 4]), at_cols].rename(
        columns={f"at_{c.lower()}": c for c in IAS_ITEMS})
    _write(_melt(iats, IAS_ITEMS, covs), "lin_2023_iats")

    s1 = df1[df1["sample"] == 1]
    _write(_melt(s1, [f"EDI{i}" for i in range(1, 11)], ["cov_gender", "cov_age"]), "lin_2023_edi_ia")
    _write(_melt(s1, [f"BPQ{i}" for i in range(1, 13)], ["cov_gender", "cov_age"]), "lin_2023_bpqa")

    _write(_melt(df2, [f"PHQ9_{i}" for i in range(1, 9)], covs), "lin_2023_phq9")
    _write(_melt(df2, [f"PHQ15_{i}" for i in range(1, 14)], covs), "lin_2023_phq15")

    tas_items = [f"TAS_DIF{i}" for i in range(1, 8)] + [f"TAS_DDF{i}" for i in range(1, 6)]
    tas = _melt(df2, tas_items, covs)
    tas["itemcov_subscale"] = tas["item"].map(lambda x: "DIF" if "DIF" in x else "DDF")
    _write(tas, "lin_2023_tas")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else None)
