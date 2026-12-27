#!/usr/bin/env python3
# Source: Obidzinski, Bazela & Hohol (2025). More gist, better math: Fuzzy-trace
#   theory-based investigation of the relationship between long-term memory and
#   mathematical skills. Cognition, 263, 106212.
# DOI: 10.1016/j.cognition.2025.106212
# Data: https://doi.org/10.5281/zenodo.22040872: "Raw data from OpenSesame.zip" (one log
#   per person) and "math_ftt_dataset_osf.csv" (scores and background).
# License: CC BY 4.0 (Zenodo record; checked 2026-12-26)
#
# 114 Polish adults, one lab session. Six tables, all from the logs:
#   obidzinski_2025_math4speed: problems solved correctly in each of four subtests
#     (Math4Speed). exposure_sec = 120 and exposure_n = 50, both in the experiment
#     program ("Experiment procedure in OpenSesame.zip": 120 seconds for each block of
#     50 problems). The clock was checked between problems, so an answer begun in time
#     counts even if it was finished late, as in the authors' scores.
#   obidzinski_2025_arithmetic: the same problems one by one, 0/1. Problems came in a
#     fixed order, so a missing row was not reached. rt = time to the start of the next
#     problem, so it is blank for the last problem a person did in each subtest.
#   obidzinski_2025_number_memory: recognition memory for sentences with numbers. Each of
#     45 sentences was old, related (same gist, other numbers) or new, and came with one
#     of three questions: is it the same, is it similar, is it either? The item is the
#     sentence with its question; each person met each sentence once. 1 = right answer.
#     One old sentence (old_14) was keyed "no" for the "either" question in some versions
#     of the program. It is keyed "yes" here, as in the authors' scores.
#   obidzinski_2025_dot_comparison: 96 trials, which side has more dots. 1 = right; no
#     answer in time = 0 (as the authors score it), with rt blank.
#   obidzinski_2025_math_reasoning: 20 multiple-choice problems, 1 = right. No time limit.
#   obidzinski_2025_math_selfconcept: 4 statements rated 1-8 (disagree to agree), as given.
#     Statements 2 and 4 are negative and are not reversed.
# Checks: subtest, memory, dot, reasoning and self-concept scores rebuilt from the logs
#   equal the authors' file except for 4 division, 1 dot and 3 reasoning scores, where
#   the logs are followed.
# id is a row index. Not carried over: the free-text field of study.
# Item text: shipped for number_memory and arithmetic (make_itemtext_obidzinski_2025.py).
#   Not shipped: self-concept (SDQ III, held in the rights register); math_reasoning (20
#   Polish school-type problems whose origin the deposit does not state, some with figures;
#   wording in the logs, columns "quest" and "a" to "e"). The other two have no text.

import io
import os
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "obidzinski_2025"
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://zenodo.org/api/records/22040872/files/{}/content"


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
    assert t["id"].nunique() >= 100 and t["item"].nunique() >= 3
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


OPS = {"+": "addition", "-": "subtraction", "\u00d7": "multiplication", "\u00f7": "division"}
SCORES = {"addition": "M4S_Addition", "subtraction": "M4S_Subtraction",
          "multiplication": "M4S_Multiplication", "division": "M4S_Division"}
QUESTIONS = {"Czy bodziec jest taki sam?": "same", "Czy bodziec jest podobny?": "similar",
             "Czy bodziec jest taki sam lub podobny?": "either"}
YES = {("old", "same"), ("old", "either"), ("related_new", "similar"), ("related_new", "either")}
COVS = ["cov_age", "cov_gender", "cov_education", "cov_field_of_study"]


def load_logs() -> pd.DataFrame:
    z = zipfile.ZipFile(fetch(URL.format("Raw%20data%20from%20OpenSesame.zip"), "logs.zip"))
    logs = []
    for name in z.namelist():
        m = re.search(r"subject-(\d+)_\d+(?:_part(\d))?\.csv$", name)
        if m:
            d = pd.read_csv(io.BytesIO(z.read(name)), dtype=str)
            logs.append(d.assign(file=name, pid=int(m[1]), row=range(len(d))))
    return pd.concat(logs, ignore_index=True)


def trials(a: pd.DataFrame, counter: str) -> pd.DataFrame:
    """Rows where the task's own counter moved: one row per trial."""
    x = pd.to_numeric(a[counter], errors="coerce")
    return a[x.notna() & (x != x.groupby(a["file"]).shift())].copy()


def numbered(x: pd.Series, order: pd.Series) -> pd.Series:
    """Number the distinct values of x by a stable order."""
    return x.map({v: i + 1 for i, v in enumerate(order)})


def main() -> None:
    a = load_logs()
    s = pd.read_csv(fetch(URL.format("math_ftt_dataset_osf.csv"), "scores.csv"),
                    encoding="utf-8-sig").set_index("Participant_ID")
    assert len(s) == 114 and set(a["pid"]) == set(s.index)
    person = pd.DataFrame({"id": range(1, 115), "cov_age": s["age"], "cov_gender": s["gender"],
                           "cov_education": s["educational_level"],
                           "cov_field_of_study": s["type_of_studies"]}, index=s.index)

    def finish(t: pd.DataFrame, cols: list) -> pd.DataFrame:
        return t.join(person, on="pid")[["id", "item", "resp", *cols, *COVS]]

    # Arithmetic
    q = trials(a, "count_quest")
    q["op"] = q["rownanie"].str.extract(r"([-+\u00d7\u00f7])")[0].map(OPS)
    assert q["op"].notna().all() and (q["max_dur"] == "120000").all()
    q["resp"] = (pd.to_numeric(q["response"].str.replace(",", "."), errors="coerce")
                 == pd.to_numeric(q["prawidlowa"])).astype(int)
    q["item"] = q["op"].str[:3] + "_" + q["rownanie"].str.replace(r"[^0-9]+", " ", regex=True
                                                                ).str.strip().str.replace(" ", "_")
    start = pd.to_numeric(q["block_dur"])                    # ms at the start of the problem
    q["rt"] = ((start.groupby([q["pid"], q["op"]]).shift(-1) - start) / 1000).round(3)
    assert (q["rt"].dropna() > 0).all() and not q.duplicated(["pid", "item"]).any()
    assert q.groupby("rownanie")["item"].nunique().max() == 1
    assert q["item"].nunique() == q["rownanie"].nunique() == 157
    m4s = q.groupby(["pid", "op"])["resp"].sum().unstack()
    assert m4s.notna().all().all()
    diff = {op: int((m4s[op] != s[c]).sum()) for op, c in SCORES.items()}
    assert diff == {"addition": 0, "subtraction": 0, "multiplication": 0, "division": 4}, diff
    n = m4s.stack().rename("resp").reset_index().rename(columns={"op": "item"})
    n["exposure_sec"], n["exposure_n"] = 120, 50
    emit("obidzinski_2025_math4speed", finish(n, ["exposure_sec", "exposure_n"]), ["id", "item"])
    emit("obidzinski_2025_arithmetic", finish(q, ["rt"]), ["id", "item"])

    # Memory for numbers
    m = trials(a, "count_test_keyboard_response")
    assert (m.groupby("pid").size() == 45).all()
    m["question"] = m["probe"].map(QUESTIONS)
    m["key"] = ["t" if k in YES else "n" for k in zip(m["stimuli_type"], m["question"])]
    odd = m[m["key"] != m["correct_response"]]
    assert odd["stimuli"].nunique() == 1 and set(odd["question"]) == {"either"}
    m["resp"] = (m["response_test_keyboard_response"] == m["key"]).astype(int)
    assert ((m.groupby("pid")["resp"].mean() - s["LTM"]).abs() < 0.001).all()
    for kind, g in m.groupby("stimuli_type"):
        nr = numbered(g["stimuli"], pd.Series(sorted(g["stimuli"].unique())))
        m.loc[g.index, "sentence"] = kind.replace("related_new", "related") + "_" + \
            nr.astype(str).str.zfill(2)
    print("mis-keyed sentence:", set(m.loc[odd.index, "sentence"]))
    m["item"] = m["sentence"] + "_" + m["question"]
    m["rt"] = (pd.to_numeric(m["response_time_test_keyboard_response"]) / 1000).round(3)
    t = finish(m, ["rt"])
    t["item_family"] = m["sentence"]
    emit("obidzinski_2025_number_memory", t, ["id", "item"])

    # Dot comparison
    d = trials(a, "count_ans_response")
    assert (d.groupby("pid").size() == 96).all()
    d["resp"] = (d["response_ans_response"] == d["correct_response"]).astype(int)
    assert ((d.groupby("pid")["resp"].mean() - s["ANS"]).abs() > 0.006).sum() == 1
    d["item"] = "image_" + d["stimuli"].str.zfill(2)
    d["rt"] = (pd.to_numeric(d["response_time_ans_response"]) / 1000).round(3)
    d.loc[d["response_ans_response"].isna(), "rt"] = None
    emit("obidzinski_2025_dot_comparison", finish(d, ["rt"]), ["id", "item"])

    # Mathematical reasoning: fixed order
    r = trials(a, "count_zad_keyboard_response")
    assert (r.groupby("pid").size() == 20).all() and r["quest"].nunique() == 20
    r["n"] = r.groupby("pid").cumcount() + 1
    assert r.groupby("quest")["n"].nunique().max() == 1      # same place for everyone
    r["resp"] = (r["response_zad_keyboard_response"] == r["correct_response"]).astype(int)
    assert (r.groupby("pid")["resp"].sum() != s["Math_reasoning"]).sum() == 3
    r["item"] = "problem_" + r["n"].astype(str).str.zfill(2)
    r["rt"] = (pd.to_numeric(r["response_time_zad_keyboard_response"]) / 1000).round(3)
    emit("obidzinski_2025_math_reasoning", finish(r, ["rt"]), ["id", "item"])

    # Mathematics self-concept
    c = trials(a, "count_sdq_keyboard_response")
    c["item"] = "sdq_" + c["itemy"].str.extract(r"^(\d)\.")[0]
    c["resp"] = c["response_sdq_keyboard_response"].astype(int)
    c["rt"] = (pd.to_numeric(c["response_time_sdq_keyboard_response"]) / 1000).round(3)
    w = c.pivot(index="pid", columns="item", values="resp")
    total = w["sdq_1"] + w["sdq_3"] + 18 - w["sdq_2"] - w["sdq_4"]
    assert (total == s["Math_self-concept"]).all() and c["resp"].between(1, 8).all()
    emit("obidzinski_2025_math_selfconcept", finish(c, ["rt"]), ["id", "item"])


if __name__ == "__main__":
    main()
