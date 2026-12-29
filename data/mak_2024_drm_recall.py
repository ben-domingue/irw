#!/usr/bin/env python3
# Source: Mak (2024). Data from "A Registered Report Testing the Effect of Sleep on
#   DRM False Memory: Greater Lure and Veridical Recall but Fewer Intrusions After
#   Sleep". Journal of Open Psychology Data, 12(1), 6.
# DOI: 10.5334/jopd.98
# Data: https://osf.io/p5jrh/, "2. Recall data/studied_final.csv",
#   "1. Study phase data/DRMwordlists_used.csv", "3. Survey data/demographic_survey.csv"
# License: CC0. The data paper states it for this dataset (section 3.6, "License
#   CC0"; checked 2026-12-26). The OSF page itself names no licence, which is why the
#   deposit was logged as blocked on 2026-11-12.
#
# Count table for the `count` collection (irw#4135). Participants studied 20 lists of
#   8 associated words, then typed all the words they could remember in one free
#   recall. resp = words of the list recalled. exposure_n = 8 (data paper: "the first
#   8 associates of each list").
#   item = the list, named by its critical lure, the associate that was not shown
#   (list_window: door, glass, pane, ...). Every participant had the same 20 lists.
#   No exposure_sec: the 10 minutes allowed were for all lists together.
# The file is word by word (160 words per person, 0/1); the counts are summed here.
# Four groups: recall immediately (cov_delay = control) or about 12 hours later
#   (delay), tested in the morning or evening (cov_test_time). In the delay groups
#   AM slept in between and PM stayed awake.
# Sample: the 488 participants in the authors' final file. They exclude 46 others by
#   preregistered criteria (failed attention checks, alcohol, poor sleep, naps, blank).
# id is a row index; the platform's participant number is not carried over.
# Not shipped: recall of the critical lures; intrusions; the sleep questionnaire.
# Item text: the 160 words are in DRMwordlists_used.csv and Table 2 of the data
#   paper; not shipped, because an item here is a list and not a question.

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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "mak_2024_drm_recall"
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


def osf(node: str, path: str, name: str) -> Path:
    return fetch(f"https://files.osf.io/v1/resources/{node}/providers/osfstorage/{path}", name)

NODE = "p5jrh"


def main() -> None:
    r = pd.read_csv(osf(NODE, "662a6bcfd8960721351b1438", "studied_final.csv"))
    lists = pd.read_csv(osf(NODE, "662a8235c5851a1c13f670ba", "lists.csv"))
    s = pd.read_csv(osf(NODE, "662a3d94f49cdf1f8ad252b5", "demographic.csv"))
    pid = "Participant.Private.ID"
    assert len(r) == 488 * 160 and not r.duplicated([pid, "studied_word"]).any()
    assert set(r["studied_recalled"]) == {0, 1}
    assert lists["answer"].is_unique and (lists.groupby("lure").size() == 8).all()

    r["item"] = "list_" + r["studied_word"].map(lists.set_index("answer")["lure"])
    assert r["item"].nunique() == 20 and r["item"].notna().all()
    s = s[s["Question.Key"].isin(["age", "Gender"])]
    s = s.pivot(index=pid, columns="Question.Key", values="Response")
    r["cov_age"] = r[pid].map(pd.to_numeric(s["age"])).astype(int)
    r["cov_gender"] = r[pid].map(s["Gender"])
    r["id"] = pd.factorize(r[pid])[0] + 1
    r = r.rename(columns={"Delay": "cov_delay", "Test.Time": "cov_test_time"})
    covs = ["cov_age", "cov_gender", "cov_delay", "cov_test_time"]
    t = r.groupby(["id", "item", *covs], as_index=False).agg(
        resp=("studied_recalled", "sum"), n=("studied_recalled", "size"))
    assert (t["n"] == 8).all() and len(t) == 488 * 20
    t["exposure_n"] = 8
    emit("mak_2024_drm_recall", t[["id", "item", "resp", "exposure_n", *covs]], ["id", "item"])


if __name__ == "__main__":
    main()
