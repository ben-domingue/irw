"""AI-Arenaen: preference votes between chat models by Danish users, 2025-2026.

Source: https://huggingface.co/datasets/danish-foundation-models/ai-arenaen at commit
5ba64e5c5703e7e589c02dab11d01e5aa2c77cc1, file `ai-arenaen.parquet` (86 MB). Licence:
CC BY 4.0 (`license: cc-by-4.0`; the card adds Etalab 2.0 as a second licence). The set
grows, so the commit is pinned.

The Danish edition of the French compar:IA arena, run by Danish Foundation Models and the
Danish Agency for Digital Government. A visitor chats with two unnamed models side by side
and may react to each turn. One row here is one turn with a verdict.

Columns beyond the standard: outcome (a_better, b_better, both_good, both_bad; `winner`
folds the last two into draw), comparison (the conversation, re-keyed; its turns share
it), turn (the source's zero-based turn), mode (how the pair was drawn: random, custom =
the visitor picked the models, big-vs-small, small-models), category and language (the
source's machine-assigned labels, several joined by "|").

Choices:
- 2,257 of the 5,664 turns have no reaction and 284 are "idk"; neither is a judgement of
  the pair and both are dropped.
- `date` is when the conversation took place, the same for all of its turns.
- No `rater` column: the source's `respondent` field is "{}" in every row.
- The texts, the summaries and the energy figures are not taken.
- No `homefield` column: agent_a's share of decided votes has |z| < 3 (printed below).
- Rows with mode "custom" are not a random draw of pairs; filter on `mode` for that.

Usage: python3 ai_arenaen.py <dir holding ai-arenaen.parquet> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd

OUTCOME = {"a_better": ("agent_a", 1, 0), "b_better": ("agent_b", 0, 1),
           "both_good": ("draw", 0.5, 0.5), "both_bad": ("draw", 0.5, 0.5)}


def main(raw, out):
    x = pd.read_parquet(Path(raw) / "ai-arenaen.parquet",
                        columns=["choice", "comparison_id", "turn", "timestamp", "model_a", "model_b",
                                 "metadata", "respondent"])
    assert len(x) == 5664 and x.respondent.eq("{}").all() and (x.model_a != x.model_b).all()
    assert set(x.choice.dropna()) == set(OUTCOME) | {"idk"}
    x = x[x.choice.isin(OUTCOME)].sort_values(["timestamp", "comparison_id", "turn"])
    o = x.choice.map(OUTCOME)
    join = lambda v: "|".join(v) if v is not None else ""
    df = pd.DataFrame({
        "agent_a": x.model_a, "agent_b": x.model_b, "winner": o.str[0],
        "date": (x.timestamp - pd.Timestamp(0)) // pd.Timedelta(seconds=1),
        "score_a": o.str[1], "score_b": o.str[2], "outcome": x.choice,
        "comparison": pd.factorize(x.comparison_id)[0] + 1, "turn": x.turn,
        "mode": x.metadata.map(lambda m: m["mode"]),
        "category": x.metadata.map(lambda m: join(m["categories"])),
        "language": x.metadata.map(lambda m: join(m["languages"]))})
    a, b = (df.winner == "agent_a").sum(), (df.winner == "agent_b").sum()
    print(f"{len(df)} votes, {len(set(df.agent_a) | set(df.agent_b))} models, {df.comparison.nunique()} "
          f"conversations, {df.outcome.value_counts().to_dict()}, z {(a - b) / (a + b) ** .5:.2f}")
    ## the family has no validator (irw_validate checks item/resp tables), so the
    ## structure is asserted here and the file is written with csv, as in madrid_jdm.py
    assert df["winner"].isin(["agent_a", "agent_b", "draw"]).all()
    assert (df["agent_a"] != df["agent_b"]).all() and df[["agent_a", "agent_b", "date"]].notna().all().all()
    sign = (df["score_a"] > df["score_b"]).astype(int) - (df["score_a"] < df["score_b"]).astype(int)
    assert (sign == df["winner"].map({"agent_a": 1, "agent_b": -1, "draw": 0})).all()
    assert (df["score_a"] + df["score_b"] == 1).all() and not df.duplicated().any()
    with open(Path(out) / "ai_arenaen_2025_2026.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
