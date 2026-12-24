"""Arena web-development votes (ArenaWebdevPreferences), July 2026.

Source: https://huggingface.co/datasets/lmarena-ai/arena-webdev-preferences at commit
f7f123807f6713ff86912758bff9cea597c0503e, file `data/preference.parquet` (655 MB, nearly all
of it generated code; only eight columns are read, and they can be fetched by HTTP range
without the rest). Licence: CC BY 4.0 (`license: cc-by-4.0`; the card says prompts are
CC BY 4.0 and model outputs fall under the providers' terms. No output is taken.)
Paper: Chi et al. (2026), Interaction-as-a-Judge, arXiv:2610.17895.

A visitor asks for a website, two unnamed models build it, and the visitor votes for one.

Columns beyond the standard: session (the Arena session, re-keyed), category (type of
website), language (of the prompt).

Choices:
- The release holds decided votes only: every row is model_a or model_b. There is no tie
  in it, unlike the text arena tables, so its draw rate of 0 is a property of the release.
- Session is not a person: the source has no voter id, hence no `rater` column.
- The 88 contestants include unreleased ones under aliases ("private-9"); the aliases
  are kept, and a model may appear under both its alias and its name.
- `date` is the start of the session.
- 13 rows pit a model against itself and are dropped: 6,377 of 6,390 remain.
- `homefield` is "agent_a" in every row. agent_a wins 3,347 of 6,377, z = 3.97, above the
  |z| >= 3 rule, so the first slot is recorded as advantaged, as in lmarena_text_2025.

Usage: python3 arena_webdev.py <dir holding votes.parquet (the eight columns)> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd

COLS = ["id", "session_id", "timestamp", "category", "language", "model_a", "model_b", "winner"]


def main(raw, out):
    x = pd.read_parquet(Path(raw) / "votes.parquet", columns=COLS)
    assert len(x) == 6390 and x.id.is_unique and set(x.winner) == {"model_a", "model_b"}
    same = x.model_a == x.model_b
    x = x[~same].copy()
    x["t"] = pd.to_datetime(x.timestamp, utc=True, format="ISO8601")
    x = x.sort_values(["t", "id"])
    first = x.winner == "model_a"
    df = pd.DataFrame({
        "agent_a": x.model_a, "agent_b": x.model_b, "winner": first.map({True: "agent_a", False: "agent_b"}),
        "date": (x.t - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(seconds=1), "homefield": "agent_a",
        "score_a": first.astype(int), "score_b": (~first).astype(int),
        "session": pd.factorize(x.session_id)[0] + 1, "category": x.category, "language": x.language})
    a, b = first.sum(), (~first).sum()
    print(f"{len(df)} votes ({same.sum()} same-model rows dropped), {len(set(df.agent_a) | set(df.agent_b))} "
          f"models, {df.session.nunique()} sessions, a {a} b {b}, z {(a - b) / (a + b) ** .5:.2f}, "
          f"{x.t.min()} to {x.t.max()}")
    ## the family has no validator (irw_validate checks item/resp tables), so the
    ## structure is asserted here and the file is written with csv, as in madrid_jdm.py
    assert df["winner"].isin(["agent_a", "agent_b", "draw"]).all()
    assert (df["agent_a"] != df["agent_b"]).all() and df[["agent_a", "agent_b", "date"]].notna().all().all()
    sign = (df["score_a"] > df["score_b"]).astype(int) - (df["score_a"] < df["score_b"]).astype(int)
    assert (sign == df["winner"].map({"agent_a": 1, "agent_b": -1, "draw": 0})).all()
    assert (df["score_a"] + df["score_b"] == 1).all()
    with open(Path(out) / "arena_webdev_2026.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
