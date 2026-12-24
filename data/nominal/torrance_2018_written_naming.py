#!/usr/bin/env python3
"""torrance_2018_written_naming_nom: the name 1,274 people typed for each of 260
pictures of everyday objects, in 14 European languages.

Source: Torrance, M., Nottbusch, G., Alves, R. A., Arfé, B., Chanquoy, L.,
Chukharev-Hudilainen, E., et al. (2017). Timed written picture naming in 14
European languages. Behavior Research Methods, 50, 744-758,
doi:10.3758/s13428-017-0902-x. Data: figshare, doi:10.6084/m9.figshare.4898144.v4,
CC0 1.0 (the DOI's DataCite record; the figshare API returns no licence value).
The pictures (Rossion & Pourtois, 2004) are not redistributed.

Mapping
- id    = subno, which carries the language code (BG001)
- item  = language code + picture number (BG_001). A picture is a different item
          in each language, because its possible names are; item_family = the
          picture number links them.
- text  = the name typed, spelling as typed (surrounding spaces removed)
- resp  = is_mc_name, the authors' judgement that the answer is the picture's
          most common name in that language, whatever its spelling
- rt    = RT / 1000: seconds from picture onset to the first key press, not
          trimmed (282 are under 0.1 s)
- trial_most_common_spelling = is_mc_response; trial_fluent = is_fluent (typed
          with no editing); trial_mean_iki = mean inter-key interval in ms
- cov_language, and from the participants file cov_sex (1 male, 2 female),
  cov_age, cov_typing_ability (1 very good - 7 very poor), cov_typing_method

Dropped: 882 trials with nothing typed and four whose "name" is a decimal
number and whose RT is missing (a timing value in the wrong column), and
16 rows that repeat another in every column. Three numbers occur twice in the
participants file and some participants are missing from it; their covariates
are empty, as is one impossible age (114).
Languages hold 60 (Dutch, Swedish) to 121 (German) people.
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

TABLE = "torrance_2018_written_naming_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "torrance_2018"
FIGSHARE = "https://ndownloader.figshare.com/files/"
SOURCES = {
    "MWPND_by_trial.txt": (
        FIGSHARE + "8232623",
        "d4c105ece3b7d7b6a29d22e68612a9ae2c7f0afae3716b617d8d7ac3d2858d87"),
    "MWPND_participants.txt": (
        FIGSHARE + "8257913",
        "16a38d63b88dcbdcc538890ce1603b4cc633d509669b647ef3a90dcd98919f74"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
COVS = {"sex": "cov_sex", "age": "cov_age", "typing_ability": "cov_typing_ability",
        "typing_method": "cov_typing_method"}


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



def read(name):
    return pd.read_csv(fetch(name), sep="\t", dtype=str, keep_default_na=False,
                       encoding="utf-8" if "trial" in name else "latin-1")


def build():
    df = read("MWPND_by_trial.txt")
    assert len(df) == 331148 and df["image"].nunique() == 260
    df = df.drop_duplicates()
    assert len(df) == 331132
    assert (df["subno"].str[:2] == df["lang"]).all()
    df["text"] = df["response"].str.strip()
    empty = df["text"] == ""
    junk = df["text"].str.fullmatch(r"\d+\.\d+")
    assert (empty.sum(), junk.sum()) == (882, 4) and (df.loc[junk, "is_mc_name"] == "0").all()
    df = df[~empty & ~junk]
    people = read("MWPND_participants.txt").rename(columns={"subno": "id", **COVS})
    people = people[~people["id"].duplicated(keep=False)].copy()
    people.loc[people["cov_age"] == "114", "cov_age"] = ""
    df = df.rename(columns={"subno": "id", "lang": "cov_language", "image": "item_family",
                            "is_mc_response": "trial_most_common_spelling",
                            "is_fluent": "trial_fluent", "MIKI": "trial_mean_iki"})
    df["item"] = df["cov_language"] + "_" + df["item_family"]
    df["resp"] = df["is_mc_name"].astype(int)
    df["rt"] = (pd.to_numeric(df["RT"], errors="coerce") / 1000).round(4)
    df["trial_mean_iki"] = pd.to_numeric(df["trial_mean_iki"], errors="coerce")
    n = len(df)
    df = df.merge(people[["id"] + list(COVS.values())], on="id", how="left", validate="m:1")
    assert len(df) == n
    df = df.sort_values(["id", "item"])
    return df[["id", "item", "resp", "text", "rt", "trial_most_common_spelling", "trial_fluent",
               "trial_mean_iki", "cov_language"] + list(COVS.values())
              + ["item_family"]].reset_index(drop=True)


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
