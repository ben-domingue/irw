#!/usr/bin/env python3
"""ahmed_2025_colour_naming_nom: the name people gave to each of 600 colour tiles,
in American English, British English, French, Greek and Himba.

Source: Ahmed, R., & Mylonas, D. (2025). Colour in Translation: Data, Models, and
Benchmarking for Cross-Linguistic Colour Naming. OSF, doi:10.17605/OSF.IO/3BQMP,
CC BY 4.0 (the OSF project's licence). File SCF/data/processed_combined_data.csv.

Mapping
- id = language code + user_id. The same number is used for different people in
  the Greek and Himba samples, so the code is needed.
- item = language code + color_id; a tile is a separate item in each language,
  because its possible names are. item_family = the tile, and links them.
- text = color_name as deposited: lower case, '_' for a space, Greek in Latin
  letters
- resp = 1 if the name is the one most often given to that tile in that language
  in this table, else 0. Colour naming has no right answer. Tied names all score 1.
- rt = response_time / 1000 (seconds), not trimmed; none for Himba, who were
  tested in the field
- trial_presentation = 1, 2, ... in file order when a person saw a tile again
- cov_language_skill, self-reported, the Greek and variant labels put in one
  English spelling; itemcov_red, itemcov_green, itemcov_blue = the tile's RGB

People per language: American English 526, British English 544, French 92,
Greek 426, Himba 55. The first, second and fourth named about 20 tiles each,
the Himba nearly all 600.

Dropped: one row that repeats another in every column. Not carried: country of
residence (some countries have one person) and colour_vision_test (coded
differently by language, not explained).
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

TABLE = "ahmed_2025_colour_naming_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "ahmed_2025"
SOURCES = {
    "SCF.zip": (
        "https://osf.io/download/hspzx/",
        "96d523f5385b1dbd8cfc6d8a2c5bd12fbb4d6e2872625dc2d272fd531246380a"),
}
KEY = ["id", "item", "trial_presentation"]
EXPECTED = set()
PERMITTED = {0, 1}
CODES = {"American English": "enUS", "British English": "enGB", "French": "fr", "Greek": "el",
         "Himba": "himba"}
SKILL = {"Native Speaker": "native", "native_speaker": "native", "Μητρική": "native",
         "Advanced": "advanced", "advanced": "advanced", "Άπταιστη": "fluent",
         "Intermediate": "intermediate", "intermediate": "intermediate",
         "Ενδιάμεση": "intermediate", "Beginner": "beginner", "beginner": "beginner",
         "Αρχάρια": "beginner", "Bilingual": "bilingual", "bilingual": "bilingual",
         "Δίγλωσσος": "bilingual"}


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
    with zipfile.ZipFile(fetch("SCF.zip")) as z:
        raw = z.read("SCF/data/processed_combined_data.csv")
    df = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False)
    assert len(df) == 70052
    df = df.drop_duplicates()
    assert len(df) == 70051 and set(df["language"]) == set(CODES)
    code = df["language"].map(CODES)
    df["id"] = code + "_" + df["user_id"]
    df["item"] = code + "_" + df["color_id"]
    df["item_family"] = "tile_" + df["color_id"]
    df["text"] = df["color_name"].str.strip()
    df["trial_presentation"] = df.groupby(["id", "item"]).cumcount() + 1
    n = df.groupby(["item", "text"])["id"].transform("size")
    df["resp"] = (n == n.groupby(df["item"]).transform("max")).astype(int)
    df["rt"] = (pd.to_numeric(df["response_time"].replace("Nan", "")) / 1000).round(4)
    df["cov_language"] = df["language"]
    df["cov_language_skill"] = df["language_skills"].map(SKILL)
    assert df["cov_language_skill"].notna().all()
    for c in ("red", "green", "blue"):
        df["itemcov_" + c] = df[c].astype(int)
    df = df.sort_values(["id", "item", "trial_presentation"])
    return df[["id", "item", "resp", "text", "rt", "trial_presentation", "cov_language",
               "cov_language_skill", "itemcov_red", "itemcov_green", "itemcov_blue",
               "item_family"]].reset_index(drop=True)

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
