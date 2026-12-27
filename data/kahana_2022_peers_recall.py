#!/usr/bin/env python3
# Source: Penn Electrophysiology of Encoding and Retrieval Study (PEERS),
#   OpenNeuro ds004395 v2.0.0, https://doi.org/10.18112/openneuro.ds004395.v2.0.0
# Paper: Kahana, M. J., et al. (2022). The Penn Electrophysiology of Encoding and
#   Retrieval Study. PsyArXiv. https://doi.org/10.31234/osf.io/bu5x8
# Licence: CC0 (dataset_description.json, checked 2026-12-26).
# Data: one behavioural event file per person and session,
#   sub-*/ses-*/beh/*_task-ltpFR_beh.tsv (3,633 files). The EEG is not read.
#
# Count tables for the `count` collection (irw#4135), one per experiment:
#
#   kahana_2022_peers1_recall  Experiment 1, sessions 0-6: immediate free recall,
#       16 lists of 16 words a session.
#   kahana_2022_peers2_recall  Experiment 2, sessions 7-13 or 7-15: free recall
#       with arithmetic between the words and/or before recall; 12 lists of 16
#       words a session (14 in the first).
#   kahana_2022_peers3_recall  Experiment 3, sessions 14-19 or 16-19: as Experiment
#       1, with externalized recall instructions for some people.
#
# One row = one person x session x list.
#   resp         = distinct words recalled that were on the list just studied.
#                  Repeats, intrusions and vocalizations are not counted.
#   exposure_n   = words on the list (16), counted from the WORD events.
#   exposure_sec = 75, the recall period in the paper's Figure 1.
#   item         = the CONDITION the list was studied under (Ben, 2026-12-26). The
#                  words differ by person and session, and a list's position is a
#                  trial index, not a probe (datastandard.md, `trial_*`).
#     Experiments 1 and 3: the judgement made on the words as they were studied,
#       study_none, study_size, study_animacy, or study_shift (size and animacy
#       alternating within the list).
#     Experiment 2: distractor_<between>_<end>, the seconds of arithmetic between
#       words and before recall: 0_0, 0_8, 0_16, 8_8, 16_16. Also as
#       itemcov_between_distractor_sec and itemcov_end_distractor_sec. The logged
#       START/STOP times fall within 2.5 s of 0, 8 or 16 and give the paper's
#       conditions in the paper's numbers. trial_study_task is the judgement.
#   trial_number = the list's position in the session. It separates the several
#                  lists a person has under one condition in one session.
#   wave         = the source's session number, so waves run on across the three
#                  experiments. An LTP code is the same person in every table.
#
# The experiments share the source task name `ltpFR`. They are told apart by session
#   number and number of lists: 12 or 14 lists from session 7 on is Experiment 2; 16
#   lists is Experiment 1 up to session 6 and Experiment 3 from session 14.
# cov_recall_instruction (Experiment 3): not a source field. The paper gives
#   externalized recall 6 sessions and standard recall 4, so people whose Experiment
#   3 starts by session 15 are `externalized`, the rest `standard`. This gives the
#   paper's 60 standard people, and 2.1 against 0.2 intrusions a list.
#
# A list with a recall phase and no correct word is a real 0. Recall events more than
#   80 s after the recall period began are ignored.
# Dropped: LTP244 session 11 (Experiment 2, 12 lists). It has no arithmetic log, so
#   the condition of its lists is unknown.
# Kept as given: incomplete sessions; LTP067 session 13 and LTP073 session 12, which
#   used the same word lists but have different recalls and times.
# Not shipped: Experiment 4 (task `ltpFR2`): its only list condition, arithmetic
#   before the list or not, has two levels, under the three-item floor. Experiment 5
#   (`VFFR`): no recall of single lists. Also final free recall, recognition, study
#   judgements, arithmetic answers.
# Covariates: cov_age, cov_sex, cov_hand from participants.tsv, one value per person.
# Item text: none. The items are list conditions.

import collections
import csv
import os
import re
import sys
import time
import urllib.parse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "peers"
UA = {"User-Agent": "irw-pipeline/1.0"}
BUCKET = "https://s3.amazonaws.com/openneuro.org"
NAME = re.compile(r"sub-(\w+)_ses-(\d+)_task-(ltpFR)_beh\.tsv$")
RECALL_SEC = 75
LATE_MS = 80_000
COVS = {"age": "cov_age", "sex": "cov_sex", "hand": "cov_hand"}


def get(url: str) -> bytes:
    for attempt in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def fetch() -> list:
    """Download participants.tsv and the behavioural files (cached)."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    keys, token = [], None
    while True:
        url = f"{BUCKET}?list-type=2&prefix=ds004395/sub-&max-keys=1000"
        if token:
            url += "&continuation-token=" + urllib.parse.quote(token, safe="")
        page = get(url).decode()
        keys += [(k, int(s)) for k, s in
                 re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>", page)
                 if "/beh/" in k and NAME.search(k)]
        m = re.search(r"<NextContinuationToken>([^<]+)<", page)
        if not m:
            break
        token = m.group(1)

    def one(key_size):
        key, size = key_size
        path = RAW_DIR / key.rsplit("/", 1)[1]
        if not path.exists() or path.stat().st_size != size:
            body = get(f"{BUCKET}/{key}")
            assert len(body) == size, key
            path.write_bytes(body)
        return path

    with ThreadPoolExecutor(16) as pool:
        paths = sorted(pool.map(one, keys))
    people = RAW_DIR / "participants.tsv"
    if not people.exists():
        people.write_bytes(get(f"{BUCKET}/ds004395/participants.tsv"))
    assert len(paths) == 3633, len(paths)
    return paths


def read_session(path: Path) -> list:
    """One dict per studied list in a session file."""
    sub, ses, _ = NAME.search(path.name).groups()
    lists = collections.OrderedDict()
    math, math_on, n_math = 0.0, None, 0
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            kind, trial, ms = r["trial_type"], r["trial"], float(r["mstime"])
            if kind == "START":
                math_on = ms
                n_math += 1
            elif kind == "STOP" and math_on is not None:
                math += (ms - math_on) / 1000
                math_on = None
            elif kind == "WORD":
                l = lists.get(trial)
                if l is None:
                    l = lists[trial] = dict(words=[], tasks=set(), between=[], end=None,
                                            start=None, recalled=set())
                else:
                    l["between"].append(math)
                l["words"].append(r["item_name"])
                l["tasks"].add(r.get("task"))
                math = 0.0
            elif kind == "REC_START" and trial in lists:
                # the recognition phase logs REC_START again under the same numbers
                if lists[trial]["start"] is None:
                    lists[trial]["start"], lists[trial]["end"] = ms, math
                math = 0.0
            elif kind == "REC_WORD" and trial in lists:
                l = lists[trial]
                if l["start"] is None or not 0 <= ms - l["start"] <= LATE_MS:
                    continue
                l["recalled"].add(r["item_name"])
    out = []
    for trial, l in lists.items():
        words = set(l["words"])
        assert len(words) == len(l["words"]) and int(trial) > 0, (path.name, trial)
        between = sorted(l["between"])
        out.append(dict(
            id=sub, wave=int(ses), trial_number=int(trial), n_lists=len(lists),
            exposure_n=len(words), resp=len(l["recalled"] & words),
            has_recall=l["start"] is not None,
            extra=len(l["recalled"] - words), study="".join(sorted(map(str, l["tasks"]))),
            math_log=n_math > 0, end=l["end"],
            between=between[len(between) // 2] if between else None))
    return out


def nominal(seconds: pd.Series) -> pd.Series:
    """Logged arithmetic time to the nominal 0, 8 or 16 s."""
    near = (seconds / 8).round() * 8
    assert near.isin([0, 8, 16]).all() and (seconds - near).abs().max() <= 2.5, \
        (seconds - near).abs().max()
    return near.astype(int)


def emit(name: str, d: pd.DataFrame, extra: list) -> None:
    d = d.assign(exposure_sec=RECALL_SEC)
    covs = [c for c in extra if c.startswith("cov_")]
    rest = [c for c in extra if not c.startswith("cov_")]
    t = d.sort_values(["id", "wave", "trial_number"])[
        ["id", "item", "resp", "wave", "exposure_sec", "exposure_n",
         *COVS.values(), *covs, *rest, "trial_number"]].reset_index(drop=True)
    assert len(name) <= 40 and not t.duplicated(["id", "wave", "trial_number"]).any()
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:200]}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} items={t['item'].nunique()} "
          f"sessions={len(t.drop_duplicates(['id', 'wave']))} waves={t['wave'].min()}-"
          f"{t['wave'].max()} resp={t['resp'].min()}-{t['resp'].max()} "
          f"mean={t['resp'].mean():.2f} zeros={(t['resp'] == 0).sum()}")
    print(t.groupby("item")["resp"].agg(["size", "mean"]).round(2).to_string())


def main() -> None:
    paths = fetch()
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        d = pd.DataFrame([r for rows in pool.map(read_session, paths, chunksize=20)
                          for r in rows])

    assert d["has_recall"].all() and (d["exposure_n"] == 16).all()

    p = pd.read_csv(RAW_DIR / "participants.tsv", sep="\t", encoding="utf-8-sig",
                    na_values="n/a").rename(columns=COVS)
    p["id"] = p["participant_id"].str.replace("sub-", "", regex=False)
    p["cov_age"] = p["cov_age"].astype("Int64")
    assert p["id"].is_unique and d["id"].isin(p["id"]).all()
    d = d.merge(p[["id", *COVS.values()]], on="id", validate="m:1")

    study = {"-1": "none", "0": "size", "1": "animacy", "01": "shift"}
    d["trial_study_task"] = d["study"].map(study)
    assert d["trial_study_task"].notna().all()
    d["item"] = "study_" + d["trial_study_task"]

    second = (d["wave"] >= 7) & d["n_lists"].isin([12, 14])
    e1, e2, e3 = d[d["wave"] <= 6], d[second].copy(), \
        d[(d["wave"] >= 14) & ~second].copy()
    assert len(e1) + len(e2) + len(e3) == len(d)

    no_log = e2.loc[~e2["math_log"], ["id", "wave"]].drop_duplicates()
    assert no_log.values.tolist() == [["LTP244", 11]]
    e2 = e2[e2["math_log"]].copy()
    between, end = "itemcov_between_distractor_sec", "itemcov_end_distractor_sec"
    e2[between], e2[end] = nominal(e2["between"]), nominal(e2["end"])
    e2["item"] = "distractor_" + e2[between].astype(str) + "_" + e2[end].astype(str)
    assert set(e2["item"]) == {f"distractor_{c}" for c in
                               ("0_0", "0_8", "0_16", "8_8", "16_16")}

    first = e3.groupby("id")["wave"].transform("min")
    e3["cov_recall_instruction"] = (first <= 15).map({True: "externalized",
                                                      False: "standard"})
    print(e3.groupby("cov_recall_instruction")
          .agg(ids=("id", "nunique"), intrusions=("extra", "mean")).to_string())
    assert e3.groupby("cov_recall_instruction")["id"].nunique()["standard"] == 60

    emit("kahana_2022_peers1_recall", e1, [])
    emit("kahana_2022_peers2_recall", e2, [between, end, "trial_study_task"])
    emit("kahana_2022_peers3_recall", e3, ["cov_recall_instruction"])


if __name__ == "__main__":
    main()
