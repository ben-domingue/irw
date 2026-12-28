#!/usr/bin/env python3
# Source: https://osf.io/qcmex/ (data for Dumas, Organisciak & Doherty 2021,
#   "Measuring divergent thinking originality with human raters and text-mining
#   models: A psychometric comparison of methods", Psychology of Aesthetics,
#   Creativity, and the Arts 15(4), 645, doi:10.1037/aca0000319).
# Licence: CC BY 4.0 (OSF node licence, checked 2026-12-23).
# Data: data/dumas_organisciak_doherty_2020.csv, one row per idea (5,490 ideas
#   from 92 people, ten Alternate Uses objects). The same file feeds
#   dumas_Organisciak_2022 (data/dumas_Organisciak_2022.R), which holds the four
#   raters' judgements; `id` and `item` here are the same participant number and
#   prompt, so the tables link.
# Sample: 92 people, under the general floor of 100 and within the 50-person
#   floor for count tables (datastandard.md; Ben, 2026-12-23).
#
# Count table for the `count` collection (irw#4079):
#
#   dumas_organisciak_2022_aut_fluency  Alternate Uses Task, ten objects (book,
#       bottle, brick, fork, pants, rope, shoe, shovel, table, tire). resp = the
#       number of ideas the person gave for the object: the number of idea rows.
#       The file carries no fluency score, so this is a row count of the
#       responses the authors released; a person-object pair with no rows has no
#       row here (the file cannot say whether that is zero ideas or a task not
#       taken).
#   exposure_sec = 120: two minutes per object. The deposit does not state it;
#       confirmed by the first author (D. Dumas, personal communication,
#       2026-12-28; irw#4135).
#
# Covariates: none in the file.
# Item text: none. The items are task prompts named by their object.

import os
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "osf_qcmex"
UA = {"User-Agent": "IRW-Finder/1.0"}
API = "https://api.osf.io/v2/nodes/qcmex/files/osfstorage/"
FILE = "dumas_organisciak_doherty_2020.csv"
EXPOSURE_SEC = 120


def fetch() -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / FILE
    if path.exists():
        return path

    def walk(url):
        while url and not path.exists():
            j = requests.get(url, headers=UA, timeout=120).json()
            for f in j["data"]:
                a = f["attributes"]
                if a["kind"] == "folder":
                    walk(f["relationships"]["files"]["links"]["related"]["href"])
                elif a["name"] == FILE:
                    r = requests.get(f["links"]["download"], headers=UA, timeout=300)
                    r.raise_for_status()
                    path.write_bytes(r.content)
            url = j["links"].get("next")

    walk(API)
    assert path.exists()
    return path


def emit(tables: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        assert len(name) <= 40 and not t.duplicated(["id", "item"]).any()
        assert t["id"].nunique() >= 50  # count-table floor, datastandard.md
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


def main() -> None:
    q = pd.read_csv(fetch())
    assert len(q) == 5490 and q["participant"].nunique() == 92
    assert q["prompt"].nunique() == 10 and q["prompt"].notna().all()
    t = q.groupby(["participant", "prompt"]).size().rename("resp").reset_index()
    t = t.rename(columns={"participant": "id"})
    t["item"] = "aut_" + t["prompt"]
    t["exposure_sec"] = EXPOSURE_SEC
    t = t[["id", "item", "resp", "exposure_sec"]]
    assert t["resp"].between(1, 21).all()
    emit({"dumas_organisciak_2022_aut_fluency":
          t.sort_values(["id", "item"]).reset_index(drop=True)})


if __name__ == "__main__":
    main()
