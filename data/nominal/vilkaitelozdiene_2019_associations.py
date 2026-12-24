#!/usr/bin/env python3
"""vilkaitelozdiene_2019_associations_nom: first word that came to mind for 277
Lithuanian cue words, 296 people.

Source: Vilkaitė-Lozdienė, L. (2019). Lithuanian association norms (V1.0.0) [Data
set]. Zenodo, doi:10.5281/zenodo.3451880. CC BY 4.0 (Zenodo record). Paper:
Vilkaitė-Lozdienė, L. (2019). First steps towards the Lithuanian word association
database. Taikomoji kalbotyra, 12, 226-258, doi:10.15388/tk.2019.17238.

The deposit is a MySQL dump. It is parsed here as text and never executed.

Mapping
- id    = Participant_code
- item  = Cue ("_" marks the blank in cues shown as part of a phrase). One cue
          is typed "problemą_" and "problemą _"; spaces before "_" are removed.
- text  = Response, the associate as recorded (surrounding spaces removed)
- resp  = 1 if the associate is the one most often given to that cue in this
          table (all of them, if tied), else 0. Free association has no right
          answer; this is response commonality, and is derived here. Use text for
          anything else.
- cov_* = sex, age, first language(s), education and mode (PP = paper and
          pencil, Online)
- itemcov_pos, itemcov_morphology = the cue's part of speech and form

Each person saw one list, so the table is sparse by design (18-232 people a cue).
Left out: date, course of study, experimenter, respondents without a response
(8) and one empty response.
"""
import hashlib
import re
import sys
import urllib.request
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

TABLE = "vilkaitelozdiene_2019_associations_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "vilkaitelozdiene_2019"
SOURCES = {
    "database V1.0.0.sql": (
        "https://zenodo.org/api/records/3451880/files/database%20V1.0.0.sql/content",
        "678375cc1e38a6a39f3c3ab9c27122846cc7226b246b344c7151b6c647329aa4"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
FIELD = re.compile(r"\s*(?:'((?:[^'\\]|\\.|'')*)'|([^,']+?))\s*(?:,|$)")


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



def sql_table(dump, name):
    """The rows of one INSERT block, one line per row, as a text data frame."""
    rows, cols = [], None
    pattern = r"INSERT INTO `%s` \(([^)]*)\) VALUES\s*(.*?);[ \t]*\n" % name
    for block in re.finditer(pattern, dump, re.S):
        cols = [c.strip(" `") for c in block.group(1).split(",")]
        for line in block.group(2).split("\n"):
            line = line.strip().rstrip(",")
            if line:
                assert line[0] == "(" and line[-1] == ")", line
                rows.append([m.group(2) if m.group(1) is None else m.group(1)
                             for m in FIELD.finditer(line[1:-1])])
    assert all(len(r) == len(cols) for r in rows)
    df = pd.DataFrame(rows, columns=cols)
    assert not df.astype(str).apply(lambda s: s.str.contains(r"\\|''")).any().any()
    return df


def cue_code(cue):
    return cue.str.strip().str.replace(r"\s+_", "_", regex=True)


def build():
    dump = fetch("database V1.0.0.sql").read_text(encoding="utf-8-sig")
    cues, people, resp = (sql_table(dump, t) for t in ("cues", "respondents", "responses"))
    assert (len(cues), len(people), len(resp)) == (277, 304, 15612)
    cues["item"] = cue_code(cues["Cue"])
    resp["item"] = cue_code(resp["Cue"])
    resp["text"] = resp["Response"].str.strip()
    resp = resp[resp["text"] != ""]
    assert len(resp) == 15611 and set(resp["item"]) == set(cues["item"])
    n = resp.groupby(["item", "text"])["ID"].transform("size")
    resp["resp"] = (n == n.groupby(resp["item"]).transform("max")).astype(int)

    people = people.rename(columns={"Participant_code": "id", "Gender": "cov_sex",
                                    "Age": "cov_age", "L1": "cov_first_language",
                                    "Education": "cov_education", "Mode": "cov_mode"})
    covs = [c for c in people if c.startswith("cov_")]
    people["cov_first_language"] = (people["cov_first_language"].str.strip()
                                    .str.replace(r";\s*", "; ", regex=True))
    cues = cues.rename(columns={"POS": "itemcov_pos", "Morphology": "itemcov_morphology"})
    df = (resp.rename(columns={"Participant_code": "id"})
          .merge(people[["id"] + covs], on="id", validate="m:1")
          .merge(cues[["item", "itemcov_pos", "itemcov_morphology"]], on="item", validate="m:1"))
    assert len(df) == 15611
    df = df.sort_values(["id", "item"], kind="stable")
    return df[["id", "item", "resp", "text"] + covs
              + ["itemcov_pos", "itemcov_morphology"]].reset_index(drop=True)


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
