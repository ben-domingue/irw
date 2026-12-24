#!/usr/bin/env python3
"""weil_2023_science_process_nom: which option 461 US adults chose on 15
multiple-choice questions about scientific process, from the Test of Scientific
Literacy Skills (TOSLS; Gormally, Brickman & Lutz, 2012, doi:10.1187/cbe.12-03-0026).

Source: Weil, A., McHugh, R., & Castellani, B. (2023). Different forms of Scientific
Literacy Predict Vaccine Hesitancy and COVID-19 Risk Perception [Data set]. Zenodo,
doi:10.5281/zenodo.7806601, CC BY 4.0.

The block left out of data/weil_2023_science_literacy.py for want of an answer key.
id is the same participant number, so the tables join.

Mapping
- item = p01 to p15, the questions in file order, without the attention check that
  sits among them
- text = "option 1" to "option 4". The deposit has the option numbers, not their
  wording.
- resp = 1 correct, 0 incorrect. The deposit has no key, but it has each person's
  total. The total turns out to be the 15 questions plus one point for passing the
  attention check: with one option per question marked right, that reproduces it for
  all 461 people, and changing the option for any one question breaks it. It also
  agrees on all 15 with the key the test's authors publish in their article's
  supplement (Appendix C).
- trial_attention_passed = 1 if the person passed the attention check (457 did)
- cov_age (2022, a year, is set missing), cov_education_code (1-8 as in the
  file's header), cov_ideology

Dropped: 37 unanswered questions. Not carried: gender and ethnicity, which are free
text.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

import pandas as pd
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

TABLE = "weil_2023_science_process_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "weil_2023"
SOURCES = {
    "science_literacy.xlsx": (
        "https://zenodo.org/api/records/7806601/files/Scientific%20Literacy%20Covid%20Risk%20Data.xlsx/content",
        "6c46ff084b35b093937f2e0a0a8ed661ee75ac7c73570c8d67fcb82a8aeca1a2"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
ATTENTION, TOTAL = 20, 22
PROCESS = [c for c in range(6, 22) if c != ATTENTION]
IDEOLOGY = {1: "liberal", 2: "moderate", 3: "conservative"}


def fetch(name):
    """The deposited file, from the cache or the source, pinned by sha256."""
    url, sha = SOURCES[name]
    path = CACHE / name.replace(" ", "_")
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "dataset-build/1.0"})
        path.write_bytes(urllib.request.urlopen(req, timeout=300).read())
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha, name
    return path


def recover_key(answers, total):
    """The one option per question whose sum reproduces the deposit's score exactly."""
    dummies = pd.concat({c: pd.get_dummies(answers[c]).astype(float) for c in answers}, axis=1)
    design = np.c_[dummies.values, np.ones(len(dummies))]
    weights = pd.Series(np.linalg.lstsq(design, total.astype(float), rcond=None)[0][:-1],
                        index=dummies.columns)
    key = {c: weights[c].idxmax() for c in answers}
    # changing any one question's option must break the match, so the key is unique
    # at least locally
    score = sum((answers[c] == key[c]).astype(int) for c in answers)
    assert (score == total).all()
    for c in answers:
        for other in set(answers[c].dropna()) - {key[c]}:
            alt = score - (answers[c] == key[c]) + (answers[c] == other)
            assert (alt != total).any()
    return key


def build():
    raw = pd.read_excel(fetch("science_literacy.xlsx"), header=None)
    df = raw.iloc[2:].reset_index(drop=True)
    assert len(df) == 461 and raw.iloc[1, ATTENTION].startswith("It is important that you pay")
    assert raw.iloc[1, TOTAL] == "Accuracy"
    answers = df[PROCESS].apply(pd.to_numeric)
    attention = pd.to_numeric(df[ATTENTION]) == 2
    key = recover_key(answers, pd.to_numeric(df[TOTAL]) - attention.astype(int))
    parts = []
    for n, c in enumerate(PROCESS, 1):
        part = pd.DataFrame({"id": df[0].astype(int), "item": f"p{n:02d}"})
        part["resp"] = (answers[c] == key[c]).astype(int)
        part["text"] = "option " + answers[c].astype("Int64").astype("string")
        part["trial_attention_passed"] = attention.astype(int)
        age = pd.to_numeric(df[3], errors="coerce")
        part["cov_age"] = age.where(age < 120)
        part["cov_education_code"] = pd.to_numeric(df[4], errors="coerce")
        part["cov_ideology"] = pd.to_numeric(df[5], errors="coerce").map(IDEOLOGY)
        parts.append(part[answers[c].notna()])
    out = pd.concat(parts).sort_values(["id", "item"])
    return out[["id", "item", "resp", "text", "cov_age", "cov_education_code", "cov_ideology",
                "trial_attention_passed"]].reset_index(drop=True)

def write(df, out_dir, permitted):
    """Validate the nominal table, then write it."""
    assert df["text"].notna().all() and (df["text"].str.strip() != "").all()
    assert not df.duplicated(KEY).any()
    pv = {i: permitted for i in df["item"].unique()}
    fails = [(c.name, c.detail) for c in run_qc(df.drop(columns="text"), permitted_values=pv)
             if c.status == "fail" and c.name not in EXPECTED]
    assert not fails, fails
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{TABLE}.csv"
    df.to_csv(out, index=False)
    rep = irw_validate.validate_file(str(out), profile="upload",
                                     context={"permitted_values": pv})
    for f in rep.findings:
        print(f"  [{f.severity}] {f.check}: {f.message[:220]}")
    assert rep.conforms and not rep.errors
    print(TABLE, "rows", len(df), "ids", df["id"].nunique(), "items", df["item"].nunique(),
          "categories", df["text"].nunique(), "mean resp", round(df["resp"].mean(), 4))


if __name__ == "__main__":
    write(build(), Path(sys.argv[1]) if len(sys.argv) > 1 else Path("."), PERMITTED)
