#!/usr/bin/env python3
"""verma_2026_forensic_knowledge_nom: the answer 182 police personnel in Uttar
Pradesh (India) chose on a 20-item forensic and crime-scene knowledge test.

Source: Verma, A., Thakar, M. K., Maurya, P., Singh, P., & Tripathi, H. (2026).
Forensic knowledge of frontline police personnel in Uttar Pradesh, India:
anonymised item-level data, questionnaire and analysis code. Zenodo,
doi:10.5281/zenodo.23659665. CC BY 4.0 (Zenodo record).

Mapping
- id    = ID, the deposit's serial number
- item  = Q1..Q20
- text  = R1..R20, the wording of the option chosen; "(blank)" is the deposit's
          code for no answer (kept: the authors score it)
- resp  = the deposit's score, 1 correct, 0 incorrect or blank. Every item has
          exactly one option scored 1.
- cov_* = the deposit's profile bands. "Not answered" and the one rank the
          authors withheld are empty. The band "None" (no crime scene attended in
          the past year) is written "none attended", because a bare "None" reads
          as missing in R and pandas.

Left out: the total score, and minutes to submission (one value per person for
the whole form).
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

TABLE = "verma_2026_forensic_knowledge_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "verma_2026"
SOURCES = {
    "police_forensic_knowledge_data.csv": (
        "https://zenodo.org/api/records/23659665/files/"
        "police_forensic_knowledge_data.csv/content",
        "4a8c9d22cba0182ad79fff656c52c9b1c6a9f064b3f30889026971b193e367c9"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
COVS = {"rank": "cov_rank", "service": "cov_service_years", "posting": "cov_posting",
        "education": "cov_education", "training": "cov_forensic_training",
        "scenes": "cov_crime_scenes_past_year"}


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
    raw = pd.read_csv(fetch("police_forensic_knowledge_data.csv"), keep_default_na=False)
    assert len(raw) == 182 and raw["ID"].is_unique
    raw = raw.rename(columns={"ID": "id", **COVS})
    covs = list(COVS.values())
    raw[covs] = raw[covs].replace({"Not answered": "", "Withheld": ""})
    raw["cov_crime_scenes_past_year"] = (
        raw["cov_crime_scenes_past_year"].replace({"None": "none attended"}))
    parts = [raw[["id"] + covs].assign(item=f"Q{k}", n=k, resp=raw[f"Q{k}"],
                                       text=raw[f"R{k}"].str.strip()) for k in range(1, 21)]
    df = pd.concat(parts).sort_values(["id", "n"], kind="stable")
    assert (df.loc[df["text"] == "(blank)", "resp"] == 0).all()
    keyed = df[df["resp"] == 1].groupby("item")["text"].nunique()
    assert (keyed == 1).all() and len(keyed) == 20
    assert df.groupby(["item", "text"])["resp"].nunique().max() == 1
    return df[["id", "item", "resp", "text"] + covs].reset_index(drop=True)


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
