#!/usr/bin/env python3
"""jiao_2024_vaccine_knowledge_nom: Correct / Incorrect / Don't know answers to nine
statements about vaccines, 683 Chinese adults in Macao and elsewhere.

Source: Jiao, W., Schulz, P. J., & Chang, A. (2024). Addressing the role of eHealth
literacy in shaping popular attitudes towards post-COVID-19 vaccination among
Chinese adults. Humanities and Social Sciences Communications, 11,
doi:10.1057/s41599-024-03656-4. Data: figshare,
doi:10.6084/m9.figshare.26788267, CC BY 4.0.

The block left out of data/jiao_2024_ehealth_literacy.py because its three options
are unordered. id is the same 0-based row number, so the tables join.

Mapping
- item = Q6_1 to Q6_9, as in the file and in the questionnaire
- text = the option chosen
- resp = 1 if the option is the right one, else 0, so "Don't know" is 0. The right
  options are the ones the authors' own recodes (Q6_*_RE) score 2, checked here
  against the seven recodes in this file; the recodes of Q6_2 and Q6_9 are only in
  the deposit's "Curated" file and agree too.
- covariates as in the core tables: survey language, gender (1 male, 2 female),
  age band, education, self-rated health, home language, residency, sample
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

TABLE = "jiao_2024_vaccine_knowledge_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "jiao_2024"
SOURCES = {
    "vaccine_raw.sav": (
        "https://ndownloader.figshare.com/files/48665002",
        "ec6a76334dc47b26b0139746ea76e98cd53aa802e9f6d7e4a52ce67a1caf5d9a"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
ANSWERS = ["Incorrect", "Correct", "Correct", "Incorrect", "Incorrect", "Correct", "Incorrect",
           "Correct", "Incorrect"]
COVS = {"UserLanguage": "cov_language", "Q9": "cov_gender", "Q10": "cov_age_band",
        "Q11": "cov_education", "Q12": "cov_self_rated_health", "Q13": "cov_home_language",
        "Q14": "cov_residency", "source01": "cov_sample"}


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


def build():
    df, meta = pyreadstat.read_sav(str(fetch("vaccine_raw.sav")), apply_value_formats=False)
    assert len(df) == 683
    df["id"] = range(len(df))
    parts = []
    for i, right in enumerate(ANSWERS, 1):
        col = f"Q6_{i}"
        assert meta.variable_value_labels[col] == {1.0: "Correct", 2.0: "Incorrect",
                                                   3.0: "Don\u2019t know"}
        part = df[["id", *COVS]].rename(columns=COVS)
        part["item"] = col
        part["text"] = df[col].map({1: "Correct", 2: "Incorrect", 3: "Don't know"})
        part["resp"] = (part["text"] == right).astype(int)
        if f"{col}_RE" in df:  # the authors' recode: 2 = right, 1 = wrong, 0 = don't know
            assert ((df[f"{col}_RE"] == 2) == (part["resp"] == 1)).all(), col
        parts.append(part)
    out = pd.concat(parts)
    for c in COVS.values():
        if c != "cov_language":
            out[c] = out[c].astype("Int64")
    out = out.sort_values(["id", "item"])
    return out[["id", "item", "resp", "text", *COVS.values()]].reset_index(drop=True)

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
