#!/usr/bin/env python3
# Source: Mak (2024). Data from "A Registered Report Testing the Effect of Sleep on
#   DRM False Memory: Greater Lure and Veridical Recall but Fewer Intrusions After
#   Sleep". Journal of Open Psychology Data, 12(1), 6.
# DOI: 10.5334/jopd.98
# Data: https://osf.io/p5jrh/, "2. Recall data/studied_final.csv",
#   "1. Study phase data/DRMwordlists_used.csv", "3. Survey data/demographic_survey.csv"
# License: CC0 (data paper, section 3.6; checked 2026-12-26)
#
# Free recall of 160 studied words (20 lists of 8 associates), word by word:
#   resp = 1 if the participant typed the word, else 0 (the file's studied_recalled).
#   item = the word, as in the file. item_family = its list, named by the critical lure.
#   The same recall, counted per list, is mak_2024_drm_recall; ids are the same.
# Four groups: recall immediately (cov_delay = control) or about 12 hours later
#   (delay), tested in the morning or evening (cov_test_time).
# Sample: the 488 participants in the authors' final file, after preregistered exclusions.
# id is a row index; the platform's participant number is not carried over.
# Not shipped: recall of the critical lures; intrusions; the sleep questionnaire.
# Item text: none needed. The item is the studied word itself.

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
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "mak_2024_drm_recall"  # same files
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
    assert t["id"].nunique() >= 100 and t["item"].nunique() >= 2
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

    r["item"] = r["studied_word"]
    r["item_family"] = r["studied_word"].map(lists.set_index("answer")["lure"])
    assert r["item"].nunique() == 160 and r["item_family"].nunique() == 20
    s = s[s["Question.Key"].isin(["age", "Gender"])]
    s = s.pivot(index=pid, columns="Question.Key", values="Response")
    r["cov_age"] = r[pid].map(pd.to_numeric(s["age"])).astype(int)
    r["cov_gender"] = r[pid].map(s["Gender"])
    r["id"] = pd.factorize(r[pid])[0] + 1
    r = r.rename(columns={"Delay": "cov_delay", "Test.Time": "cov_test_time"})
    covs = ["cov_age", "cov_gender", "cov_delay", "cov_test_time"]
    t = r.rename(columns={"studied_recalled": "resp"})
    emit("mak_2024_drm_words", t[["id", "item", "resp", *covs, "item_family"]], ["id", "item"])


if __name__ == "__main__":
    main()
