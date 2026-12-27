#!/usr/bin/env python3
# Source: Computerized Oral Reading Evaluation (CORE) project, University of Oregon and
#   Southern Methodist University (https://jnese.github.io/core-blog/); example data of
#   the R package bspam 1.2.6 (Kamata, Potgieter, Nese and colleagues),
#   https://CRAN.R-project.org/package=bspam (data/sentence.level.data.rda)
# License: GPL (>= 3), the licence of the package (DESCRIPTION, checked 2026-12-26)
#
# Count table for the `count` collection (irw#4135). 58 fourth graders read 4 passages
#   aloud, 23 sentences in all; resp = words read correctly in the sentence.
#   exposure_n = the number of words in the sentence (numwords.sent).
#   rt = seconds the child took to read it (sec).
#   item = passage id and sentence number; item_family = the passage.
#   No exposure_sec: the package documentation does not state a limit.
# None of these children or passage readings is in kamata_2022_orf_passages: that has
#   other ids from the package's passage2 data, and whole passages only.
# Item text: none. The passages are not in the package.

import os
import sys
import tarfile
from pathlib import Path

import pandas as pd
import pyreadr
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "kamata_2022_orf_sentences"
UA = {"User-Agent": "irw-pipeline/1.0"}


def fetch(url: str, name: str) -> Path:
    """Download a file once and return its path."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / name
    if not path.exists():
        r = requests.get(url, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def emit(name: str, t: pd.DataFrame, keys: list) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert len(name) <= 40 and not t.duplicated(keys).any()
    assert t["id"].nunique() >= 50 and t["item"].nunique() >= 3  # count-table floor
    assert t["resp"].notna().all() and (t["resp"] >= 0).all()
    t = t.sort_values(keys).reset_index(drop=True)
    fails = [(c.name, c.detail) for c in run_qc(t) if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:160]}")
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
          f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g}")


ORFR = ("https://raw.githubusercontent.com/kamataak/orfr/"
        "b07571b1a53b5ae041f34c7a1812d4015d0e3447/data/passage.rda")
CRAN = "https://cran.r-project.org/src/contrib/"
TAR = "bspam_1.2.6.tar.gz"
WAVE = {"fall": 1, "winter": 2, "spring": 3}


def load() -> pd.DataFrame:
    first = pyreadr.read_r(str(fetch(ORFR, "passage.rda")))["passage"]
    try:
        tar = fetch(CRAN + TAR, TAR)
    except requests.HTTPError:  # CRAN moves superseded versions
        tar = fetch(CRAN + "Archive/bspam/" + TAR, TAR)
    rda = RAW_DIR / "passage2.rda"
    with tarfile.open(tar) as z:
        rda.write_bytes(z.extractfile("bspam/data/passage2.rda").read())
    second = pyreadr.read_r(str(rda))["passage2"]
    assert (len(first), len(second)) == (5304, 847)
    assert set(second["id.passage"]) <= set(first["id.passage"])
    return pd.concat([first.assign(cov_study="passage"),
                      second.assign(cov_study="passage2")], ignore_index=True)


def main() -> None:
    url = "https://cran.r-project.org/src/contrib/bspam_1.2.6.tar.gz"
    tar = fetch(url, "bspam_1.2.6.tar.gz")
    rda = RAW_DIR / "sentence.level.data.rda"
    with tarfile.open(tar) as z:
        rda.write_bytes(z.extractfile("bspam/data/sentence.level.data.rda").read())
    d = next(iter(pyreadr.read_r(str(rda)).values()))
    num = ["id.student", "grade", "id.passage", "id.sentence", "numwords.sent", "wrc"]
    d[num] = d[num].astype(float).astype(int)
    assert len(d) == 58 * 23 and (d["grade"] == 4).all() and (d["wrc"] <= d["numwords.sent"]).all()
    d["item_family"] = "passage_" + d["id.passage"].astype(str)
    d["item"] = d["item_family"] + "_s" + d["id.sentence"].astype(str).str.zfill(2)
    d["id"] = d["id.student"]
    d = d.rename(columns={"wrc": "resp", "sec": "rt", "numwords.sent": "exposure_n",
                          "grade": "cov_grade"})
    emit("kamata_2022_orf_sentences",
         d[["id", "item", "resp", "rt", "exposure_n", "cov_grade", "item_family"]], ["id", "item"])


if __name__ == "__main__":
    main()
