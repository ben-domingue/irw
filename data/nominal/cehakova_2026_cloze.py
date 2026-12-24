#!/usr/bin/env python3
"""cehakova_2026_cloze_nom: how 115 Czech speakers finished 66 sentence beginnings that
can be read in two ways.

Source: Ceháková, M., & Chromý, J. (2026). Cloze, Frequency, Surprisal, or
Plausibility? A Comparative Analysis of Predictors for Local Ambiguity Resolution.
Cognitive Science, 50(4), e70208, doi:10.1111/cogs.70208. Data: Zenodo,
doi:10.5281/zenodo.20113495, CC BY 4.0. File: the cloze task's annotated responses.

Mapping
- id = Participant; item = ItemNo, one sentence beginning
- text = the continuation typed ('%2C' in the export is a comma)
- resp = the authors' code "cor": 1 if the continuation fits the analysis that the
  full sentence turns out to need, else 0. This is a reading of an ambiguous phrase,
  not an error: neither reading is wrong at the point where people wrote.
- trial_misanalysis = the authors' code "mis": 1 if it fits the other, usually
  preferred, analysis. A continuation can fit both or neither.
- trial_order; cov_age; cov_gender; item_family = the type of ambiguity (11 types)

Dropped: answers with no letter or digit in them, and a bare 'x'.
"""
import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

TABLE = "cehakova_2026_cloze_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "cehakova_2026"
SOURCES = {
    "cloze_study.zip": (
        "https://zenodo.org/api/records/20113495/files/cloze_frequency_surprisal_plausibility.zip/content",
        "d3cffdb86dea1e3930eab94f4c463eed146006ed1be96af0e259940d8085a097"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
MEMBER = "predictors/cloze task/data/gp_cloze_responses_annotated.xlsx"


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
    with zipfile.ZipFile(fetch("cloze_study.zip")) as z:
        raw = z.read(MEMBER)
    df = pd.read_excel(io.BytesIO(raw))
    assert len(df) == 7590 and df["Participant"].nunique() == 115 and df["ItemNo"].nunique() == 66
    df["text"] = df["Continutation"].astype("string").str.replace("%2C", ",").str.strip()
    df = df[df["text"].notna() & df["text"].str.contains(r"\w", na=False)]
    df = df[df["text"].str.lower() != "x"]
    df["resp"] = df["cor"].astype(int)
    df["cov_gender"] = df["Gender"]
    df = df.rename(columns={"Participant": "id", "ItemNo": "item", "mis": "trial_misanalysis",
                            "Order": "trial_order", "Age": "cov_age", "Type": "item_family"})
    df = df.sort_values(["id", "trial_order"])
    return df[["id", "item", "resp", "text", "trial_misanalysis", "trial_order", "cov_age",
               "cov_gender", "item_family"]].reset_index(drop=True)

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
