#!/usr/bin/env python3
"""Jang et al. (2024), S.Y.M. project -- evening emotion diary of psychiatric
outpatients, built from the authors' original Zenodo deposit.

Source: https://zenodo.org/records/14190139 (original deposit, CC BY 4.0)
DOI: 10.5281/zenodo.14190139
Listed by openESM as 0017_jang: 10.5281/zenodo.22691967 (CC BY 4.0)
Paper: Jang S, Sun TH, Shin S, Lee H-J, Shin Y-B, Yeom JW, Park YR, Cho C-H
    (2024). A digital phenotyping dataset for impending panic symptoms: a
    prospective longitudinal study. Scientific Data 11, 1264.
    doi:10.1038/s41597-024-04147-6
Data: emotion_diary.feather
License: CC BY 4.0 (original deposit and openESM copy)
Item text: not shipped. The deposit's codebook (Emotion Diary.xlsx section)
    describes each rating but gives neither the app's wording nor anchors.

53 outpatients with mood, anxiety, trauma- or OCD-related disorders (Korea
University Anam and Chungnam National University Sejong hospitals), one diary
a day in the evening in the inPHRsym app. Six ratings: positive mood, negative
mood, positive energy, negative energy, anxiety, irritation. positive,
positive_E, anxiety and annoying run 0..3; negative and negative_E run -3..0,
lower = more negative mood or energy (the paper's Fig. 7 text gives negative_E
as 0 to -4; no -4 occurs in the data).

Coding notes
------------
* Built from the original file, not openESM's 0017_jang_ts.tsv. openESM's copy
  is the paper's modelling file (merged_df.feather: 43 people, 3,969 days, one
  row per day with usable wearable data). 678 of its days have no diary entry
  at all and carry 0 on all six ratings: a zero-filled gap, not a response,
  and indistinguishable from a real "0" in that file. emotion_diary.feather
  holds the diary as answered: 7,283 entries from 53 people, with no missing
  values. On the 3,291 days the two share, every rating agrees.
* `wave` is each person's diary days in date order (1, 2, ...). Days with no
  entry are skipped, not counted, so wave is the entry number, not the study
  day.
* `date` is the diary date, not a timestamp: the source records only the
  calendar day. It is coded as that day's midnight in Korea (Asia/Seoul,
  UTC+9) in Unix seconds, so it sorts and converts to the right calendar day
  in Korea.
* Date window. The paper says data were collected "between May 2021 and Oct
  2023". 267 entries from 13 people fall outside it (2021-03-30 .. 2021-04-30
  and 2023-11-01 .. 2023-12-17), and openESM's copy of the authors' own
  modelling file also runs to 2023-12-16, so the paper's months are
  approximate. Nothing is dropped; the assert below takes the paper's window
  widened to the whole months the diary covers, March 2021 .. December 2023,
  as a guard against a misparsed date.
* No (id, date) duplicates in the source, so (id, item, wave) is a key.
* `Emotion Diary.xlsx` in the same deposit is an earlier export (49 people,
  6,261 rows, to 2022-05-23, five duplicated person-days); the feather is the
  file the paper's pipeline reads, and extends to December 2023.

Not shipped
-----------
Daily-log checkboxes  alcohol, coffee, smoking, menstruation, exercise, panic:
              single yes/no reports of behaviour, not ratings on a scale.
Wearable data heart rate, steps, sleep, cosinor and band-power features:
              sensor measurements and derived summaries, not responses.
Questionnaires the ~30 clinical scales (PHQ-9, GAD-7, STAI, ...) in the
              per-scale .xlsx files: given at irregular times, and openESM and
              merged_df carry only their sum scores. A separate job if wanted.
Covariates    age, gender etc. (Basic research participation information.xlsx)
              are left for a later pass; this table is the six evening
              ratings only.
"""

import os
import sys

import pandas as pd
import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "automated_finding"))
from irw_triage_updated import run_qc          # noqa: E402

REC = "14190139"
FILENAME = "emotion_diary.feather"
TABLE = "jang_2024_emotion_diary"
OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                      "automated_finding", "irw_output")
HEADERS = {"User-Agent": "IRW-Finder/1.0 (ben.domingue@gmail.com)"}

# item -> (lo, hi)
ITEMS = {
    "positive": (0, 3),
    "negative": (-3, 0),
    "positive_E": (0, 3),
    "negative_E": (-3, 0),
    "anxiety": (0, 3),
    "annoying": (0, 3),
}
TZ = "Asia/Seoul"
# paper: "between May 2021 and Oct 2023", widened to the months the diary
# covers (see Coding notes)
FIRST, LAST = "2021-03-01", "2023-12-31"
ESM_MIN_IDS, ESM_MIN_MEDIAN = 30, 20            # irw#3421 ESM floor


def load():
    path = os.path.join("/tmp", f"zenodo_{REC}_{FILENAME}")
    if not os.path.exists(path):
        api = requests.get(f"https://zenodo.org/api/records/{REC}",
                           headers=HEADERS, timeout=60).json()
        url = next(f["links"]["self"] for f in api["files"]
                   if f["key"] == FILENAME)
        r = requests.get(url, headers=HEADERS, timeout=600)
        r.raise_for_status()
        with open(path, "wb") as fh:
            fh.write(r.content)
    return pd.read_feather(path)


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    df = load()
    assert list(df.columns) == ["ID", "date"] + list(ITEMS), df.columns
    assert len(df) == 7283 and df["ID"].nunique() == 53, df.shape
    assert df.notna().all().all()
    assert not df.duplicated(["ID", "date"]).any()

    day = pd.to_datetime(df["date"], format="%Y-%m-%d")
    assert day.between(FIRST, LAST).all(), (day.min(), day.max())
    df["date"] = (day.dt.tz_localize(TZ).dt.tz_convert("UTC")
                  - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)
    df = df.rename(columns={"ID": "id"}).sort_values(["id", "date"],
                                                      kind="stable")
    df["wave"] = df.groupby("id").cumcount() + 1

    long = df.melt(id_vars=["id", "wave", "date"], value_vars=list(ITEMS),
                   var_name="item", value_name="resp")
    long = long[["id", "item", "resp", "wave", "date"]]
    long = long.sort_values(["id", "wave", "item"]).reset_index(drop=True)

    for item, (lo, hi) in ITEMS.items():
        r = long.loc[long["item"] == item, "resp"]
        assert r.between(lo, hi).all(), item
    assert not long.duplicated(["id", "item", "wave"]).any()
    assert (long.groupby(["id", "item"])["date"].diff().dropna() > 0).all()

    counts = long.groupby(["id", "item"]).size().unstack(fill_value=0)
    median = float(counts.stack().median())
    assert len(counts) >= ESM_MIN_IDS and median >= ESM_MIN_MEDIAN, \
        (len(counts), median)
    bad = [c for c in run_qc(long) if c.status == "fail"]
    assert not bad, [(c.name, c.detail) for c in bad]

    path = os.path.join(OUTDIR, f"{TABLE}.csv")
    long.to_csv(path, index=False)
    first = pd.to_datetime(long["date"].min(), unit="s", utc=True).tz_convert(TZ)
    last = pd.to_datetime(long["date"].max(), unit="s", utc=True).tz_convert(TZ)
    print(f"{path}: {long['id'].nunique()} people x {long['item'].nunique()} "
          f"items = {len(long):,} responses, max wave {long['wave'].max()}")
    print(f"dates {first:%Y-%m-%d} .. {last:%Y-%m-%d} ({TZ}); pooled median "
          f"{median:g} responses per person per item")


if __name__ == "__main__":
    main()
