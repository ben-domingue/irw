#!/usr/bin/env python3
"""kreft_2026_colour_matching_nom: which field of a 64-field colour grid people chose
for each colour name they had produced.

Source: Kreft, S., & Kreft, M. (2026). Yellow in Color Naming and Matching:
Lexical Concentration and Local Convergence in Delayed Matching. Color Research &
Application, 51, e70135, doi:10.1002/col.70135. Data: Zenodo,
doi:10.5281/zenodo.23421401, CC BY 4.0. File Fig3_source.xlsx, sheet "Cleaned":
396 people (Slovenian 271, Latvian 54, German 40, English 31), each with ten colour
names in the order produced and a grid field for each.

Mapping
- id = row number (the file has no identifier)
- item = language code + the colour name in that language (sl_rumena)
- text = the field chosen, column letter and row number (e1)
- resp = 1 if it is the field most often chosen for that name in this table,
  else 0. There is no right answer; tied fields all score 1.
- trial_order = 1-10, the position in which the person produced the name
- cov_language, cov_age, cov_gender (F, M, Other)

Dropped: names with no field or with one off the grid ('ni', '2g'); a name a
person gave a second time (the first is kept); and names chosen a field for by
fewer than 20 people in the language, where "most often chosen" means little.
Age 99 is read as missing.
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

TABLE = "kreft_2026_colour_matching_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "kreft_2026"
SOURCES = {
    "Fig3_source.xlsx": (
        "https://zenodo.org/api/records/23421401/files/Fig3_source.xlsx/content",
        "42e11710ec9ec1b574829f7713d4d27c185cbd758877f4e4a00bc23bb7713ff9"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
CODES = {"Slovenian": "sl", "Latvian": "lv", "German": "de", "English": "en"}
MIN_PEOPLE = 20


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
    raw = pd.read_excel(fetch("Fig3_source.xlsx"), sheet_name="Cleaned", dtype=str,
                        keep_default_na=False)
    assert raw.shape == (396, 23)
    parts = []
    for i in range(1, 11):
        part = raw[["Language", "Age", "Gender"]].copy()
        part["id"] = range(1, len(raw) + 1)
        part["trial_order"] = i
        part["name"] = raw[f"Colour_{i}"].str.strip()
        part["text"] = raw[f"Field_{i}"].str.strip()
        parts.append(part)
    df = pd.concat(parts, ignore_index=True)
    df = df[df["text"].str.fullmatch("[a-h][1-8]")]
    df = df.sort_values(["id", "trial_order"]).drop_duplicates(["id", "name"])
    df["item"] = df["Language"].map(CODES) + "_" + df["name"].str.replace(" ", "_")
    df = df[df.groupby("item")["id"].transform("nunique") >= MIN_PEOPLE]
    n = df.groupby(["item", "text"])["id"].transform("size")
    df["resp"] = (n == n.groupby(df["item"]).transform("max")).astype(int)
    df["cov_language"] = df["Language"]
    df["cov_age"] = pd.to_numeric(df["Age"].replace({"-": "", "99": ""}))
    df["cov_gender"] = df["Gender"].replace("-", "")
    return df[["id", "item", "resp", "text", "trial_order", "cov_language", "cov_age",
               "cov_gender"]].reset_index(drop=True)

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
