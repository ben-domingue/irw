#!/usr/bin/env python3
"""bian_2026_commonsense_nom: the option people chose on 1,850 multiple-choice questions
drawn from 37 datasets used to test common sense in AI models.

Source: Bian, N., Han, X., Lin, H., Wu, B., Sun, L., & Wang, J. (2026). Common sense
judgments in AI benchmark datasets: human ratings, model answers and analysis code
[Data set]. Zenodo, doi:10.5281/zenodo.24920820. The study's data are CC BY 4.0; the
questions belong to the 37 datasets and are neither in the deposit nor here.

Mapping
- id = participant (M... main study, 1,244 people; F... follow-up, 333 people; the
  deposit does not say whether anyone took part in both)
- item = the study's question identifier; item_family = the source dataset
- text = the label of the option chosen, as shown (A, B, ...)
- resp = 1 if it is the dataset's designated answer, else 0
- rt = choice_time_sec, seconds from the start of the trial to the last choice of an
  option, not trimmed; on a person's first trial it can take in the instructions.
  Main study only.
- trial_order; cov_study; cov_age_band, cov_education, cov_gender, self-reported;
  itemcov_options = number of options

Each person answered 2 to 5 questions, and most questions have 3 answers, so item
statistics are thin. Dropped: one response with no option chosen. Not carried: the
ratings of whether a question needs common sense, and the AI models' answers.
"""
import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

TABLE = "bian_2026_commonsense_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "bian_2026"
SOURCES = {
    "commonsense.zip": (
        "https://zenodo.org/api/records/24920820/files/commonsense_data_and_analysis.zip/content",
        "b950be25944e97648555a3021009d325d4c27e9ea0f4f69170ea3e80f2616e79"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
ROOT = "commonsense_data_and_analysis/data/"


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
    with zipfile.ZipFile(fetch("commonsense.zip")) as z:
        main, follow, people, index = (pd.read_csv(io.BytesIO(z.read(ROOT + f + ".csv"))) for f in (
            "human_responses", "followup_responses", "followup_participants", "question_index"))
    assert (len(main), len(follow), len(index)) == (5898, 1665, 1850)
    main = main.rename(columns={"edu": "education", "choice_time_sec": "rt", "trial_number": "trial_order"})
    main["cov_study"] = "main"
    follow = follow.merge(people, on="participant", validate="m:1").rename(columns={
        "question_id": "qid", "answer_correct": "correct", "position": "trial_order"})
    follow["cov_study"] = "follow-up"
    df = pd.concat([main, follow], ignore_index=True)
    assert len(df) == 7563
    df = df[df["answer_idx"].notna()].merge(index, on="qid", validate="m:1")
    df["text"] = [labels.split("|")[int(i)] for labels, i in zip(df["option_labels"], df["answer_idx"])]
    df["resp"] = df["correct"].astype(int)
    assert ((df["answer_idx"] == df["gold_idx"]) == (df["resp"] == 1)).all()
    df["cov_age_band"], df["cov_education"], df["cov_gender"] = df["age"], df["education"], df["gender"]
    df["itemcov_options"] = df["n_options"]
    df = df.rename(columns={"participant": "id", "qid": "item", "src_y": "item_family"})
    df = df.sort_values(["id", "trial_order"])
    return df[["id", "item", "resp", "text", "rt", "trial_order", "cov_study", "cov_age_band",
               "cov_education", "cov_gender", "itemcov_options", "item_family"]].reset_index(drop=True)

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
