#!/usr/bin/env python3
# Source: Penn Electrophysiology of Encoding and Retrieval Study (PEERS),
#   OpenNeuro ds004395 v2.0.0, https://doi.org/10.18112/openneuro.ds004395.v2.0.0
# Paper: Kahana, M. J., et al. (2022). The Penn Electrophysiology of Encoding and
#   Retrieval Study. PsyArXiv. https://doi.org/10.31234/osf.io/bu5x8
# Licence: CC0 (dataset_description.json, checked 2026-12-26).
# Data: one behavioural event file per person and session,
#   sub-*/ses-*/beh/*_beh.tsv (6,102 files read, about 0.9 GB). The EEG is not read.
#
# Count tables for the `count` collection (irw#4135), one per PEERS experiment:
#
#   kahana_2022_peers1_recall  Experiment 1, sessions 0-6: immediate free recall,
#       16 lists of 16 words a session.
#   kahana_2022_peers2_recall  Experiment 2, sessions 7-13 or 7-15: free recall
#       with arithmetic between the words and/or before recall; 12 lists of 16
#       words a session (14 in the first).
#   kahana_2022_peers3_recall  Experiment 3, sessions 14-19 or 16-19: as Experiment
#       1, with externalized recall instructions for some people.
#   kahana_2022_peers4_recall  Experiment 4: free recall after 24 s of arithmetic,
#       24 lists of 24 words a session, up to 24 sessions.
#
# One row = one person x session x list.
#   resp       = distinct words recalled that were on the list just studied.
#                Repeats, intrusions and vocalizations are not counted.
#   exposure_n = words on the list (16 or 24), counted from the WORD events.
#   exposure_sec = 75, the recall period in the paper's Figure 1 (all four).
#   item       = the list's POSITION in the session (list_1, list_2, ...), not its
#                content: the words differ by person and session.
#   wave       = the source's session number, so waves run on across Experiments
#                1-3. The same LTP code is the same person in every table.
#
# Experiments 1-3 share the source task name `ltpFR`. They are told apart by session
#   number and number of lists: 12 or 14 lists from session 7 on is Experiment 2; 16
#   lists is Experiment 1 up to session 6 and Experiment 3 from session 14.
# trial_study_task (Experiments 1-3): judgement made on the words as they were
#   studied: none, size, animacy, or shift (both within the list).
# trial_item_distractor_sec, trial_end_distractor_sec (Experiment 2): nominal seconds
#   of arithmetic between words and before recall. The logged START/STOP times fall
#   within 2 s of 0, 8 or 16 and give the paper's conditions in the paper's numbers.
#   Blank for one session with no arithmetic log (LTP244, session 11).
# trial_pre_distractor (Experiment 4): 1 if arithmetic also came before the list.
# cov_recall_instruction (Experiment 3): not a source field. The paper gives
#   externalized recall 6 sessions and standard recall 4, so people whose Experiment
#   3 starts by session 15 are `externalized`, the rest `standard`. This gives the
#   paper's 60 standard people, and 2.1 against 0.2 intrusions a list.
#
# Zeros and missing lists:
#   - A list with a recall phase and no correct word is a real 0.
#   - A list with no recall phase is missing (LTP293 session 3 list 8; LTP298
#     session 9 list 10).
#   - Three Experiment 4 sessions end in four or more lists with no event of any
#     kind, neither a word nor a vocalization. Nothing shows they were scored; the
#     23 lists are dropped.
#   - Recall events more than 80 s after the recall period began are ignored.
# Kept as given: incomplete sessions; LTP067 session 13 and LTP073 session 12, which
#   used the same word lists but have different recalls and times.
# Not shipped: Experiment 5 (no recall of single lists), final free recall,
#   recognition, study judgements, arithmetic answers.
# Covariates: cov_age, cov_sex, cov_hand from participants.tsv, one value per person.
# Item text: none. The items are list positions.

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
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "peers"
UA = {"User-Agent": "irw-pipeline/1.0"}
BUCKET = "https://s3.amazonaws.com/openneuro.org"
NAME = re.compile(r"sub-(\w+)_ses-(\d+)_task-(ltpFR2?)_beh\.tsv$")
RECALL_SEC = 75
LATE_MS = 80_000
SILENT_TAIL = 4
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
    assert len(paths) == 6102, len(paths)
    return paths


def read_session(path: Path) -> list:
    """One dict per studied list in a session file."""
    sub, ses, task = NAME.search(path.name).groups()
    lists = collections.OrderedDict()
    math, math_on, n_math = 0.0, None, 0
    pre = set()
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            kind, trial, ms = r["trial_type"], r["trial"], float(r["mstime"])
            if kind == "START":
                math_on = ms
                n_math += 1
            elif kind == "STOP" and math_on is not None:
                math += (ms - math_on) / 1000
                math_on = None
            elif kind == "DISTRACTOR" and trial not in lists:
                pre.add(trial)
            elif kind == "WORD":
                l = lists.get(trial)
                if l is None:
                    l = lists[trial] = dict(words=[], tasks=set(), between=[], end=None,
                                            start=None, recalled=set(), events=0)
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
            elif kind in ("REC_WORD", "REC_WORD_VV") and trial in lists:
                l = lists[trial]
                if l["start"] is None or not 0 <= ms - l["start"] <= LATE_MS:
                    continue
                l["events"] += 1
                if kind == "REC_WORD":
                    l["recalled"].add(r["item_name"])
    out = []
    for trial, l in lists.items():
        words = set(l["words"])
        assert len(words) == len(l["words"]) and int(trial) > 0, (path.name, trial)
        between = sorted(l["between"])
        out.append(dict(
            id=sub, wave=int(ses), task=task, list=int(trial), n_lists=len(lists),
            exposure_n=len(words), resp=len(l["recalled"] & words),
            has_recall=l["start"] is not None, events=l["events"],
            extra=len(l["recalled"] - words), study="".join(sorted(map(str, l["tasks"]))),
            math_log=n_math > 0, pre=int(trial in pre), end=l["end"],
            between=between[len(between) // 2] if between else None))
    return out


def nominal(seconds: pd.Series) -> pd.Series:
    """Logged arithmetic time to the nominal 0, 8 or 16 s."""
    near = (seconds / 8).round() * 8
    assert near.isin([0, 8, 16]).all() and (seconds - near).abs().max() <= 2.5, \
        (seconds - near).abs().max()
    return near.astype(int)


def emit(name: str, d: pd.DataFrame, extra: list) -> None:
    d = d.assign(item="list_" + d["list"].astype(str), exposure_sec=RECALL_SEC)
    covs = [c for c in extra if c.startswith("cov_")]
    trials = [c for c in extra if c.startswith("trial_")]
    t = d.sort_values(["id", "wave", "list"])[
        ["id", "item", "resp", "wave", "exposure_sec", "exposure_n",
         *COVS.values(), *covs, *trials]].reset_index(drop=True)
    assert len(name) <= 40 and not t.duplicated(["id", "item", "wave"]).any()
    fails = [(c.name, c.detail) for c in run_qc(t) if c.status == "fail"]
    assert not fails, (name, fails)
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


def main() -> None:
    paths = fetch()
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        d = pd.DataFrame([r for rows in pool.map(read_session, paths, chunksize=20)
                          for r in rows])

    none = d[~d["has_recall"]]
    assert sorted(zip(none["id"], none["wave"], none["list"])) == \
        [("LTP293", 3, 8), ("LTP298", 9, 10)]
    d = d[d["has_recall"]].sort_values(["task", "id", "wave", "list"])

    # sessions that end in a run of lists with no scored event at all
    later = d.iloc[::-1].groupby(["task", "id", "wave"])["events"].cumsum().iloc[::-1]
    tail = later == 0
    run = tail.groupby([d["task"], d["id"], d["wave"]]).transform("sum")
    drop = tail & (run >= SILENT_TAIL)
    print(d[drop].groupby(["task", "id", "wave"]).size().to_string())
    assert drop.sum() == 23
    d = d[~drop].copy()

    p = pd.read_csv(RAW_DIR / "participants.tsv", sep="\t", encoding="utf-8-sig",
                    na_values="n/a").rename(columns=COVS)
    p["id"] = p["participant_id"].str.replace("sub-", "", regex=False)
    p["cov_age"] = p["cov_age"].astype("Int64")
    assert p["id"].is_unique and d["id"].isin(p["id"]).all()
    d = d.merge(p[["id", *COVS.values()]], on="id", validate="m:1")

    fr, e4 = d[d["task"] == "ltpFR"].copy(), d[d["task"] == "ltpFR2"].copy()
    assert (fr["exposure_n"] == 16).all() and (e4["exposure_n"] == 24).all()
    study = {"-1": "none", "0": "size", "1": "animacy", "01": "shift"}
    fr["trial_study_task"] = fr["study"].map(study)
    assert fr["trial_study_task"].notna().all()

    second = (fr["wave"] >= 7) & fr["n_lists"].isin([12, 14])
    e1, e2, e3 = fr[fr["wave"] <= 6], fr[second].copy(), \
        fr[(fr["wave"] >= 14) & ~second].copy()
    assert len(e1) + len(e2) + len(e3) == len(fr)

    ok = e2["math_log"]
    assert set(zip(e2.loc[~ok, "id"], e2.loc[~ok, "wave"])) == {("LTP244", 11)}
    for col, src in (("trial_item_distractor_sec", "between"),
                     ("trial_end_distractor_sec", "end")):
        e2[col] = nominal(e2.loc[ok, src]).reindex(e2.index).astype("Int64")
    print(e2.groupby(["trial_item_distractor_sec", "trial_end_distractor_sec"])["resp"]
          .agg(["size", "mean"]).to_string())

    first = e3.groupby("id")["wave"].transform("min")
    e3["cov_recall_instruction"] = (first <= 15).map({True: "externalized",
                                                      False: "standard"})
    print(e3.groupby("cov_recall_instruction")
          .agg(ids=("id", "nunique"), intrusions=("extra", "mean")).to_string())
    assert e3.groupby("cov_recall_instruction")["id"].nunique()["standard"] == 60

    e4["trial_pre_distractor"] = e4["pre"]
    print("pre-list distractor lists per session:",
          e4.groupby(["id", "wave"])["pre"].sum().value_counts().to_dict())

    emit("kahana_2022_peers1_recall", e1, ["trial_study_task"])
    emit("kahana_2022_peers2_recall", e2, ["trial_study_task", "trial_item_distractor_sec",
                                           "trial_end_distractor_sec"])
    emit("kahana_2022_peers3_recall", e3, ["cov_recall_instruction", "trial_study_task"])
    emit("kahana_2022_peers4_recall", e4, ["trial_pre_distractor"])


if __name__ == "__main__":
    main()
