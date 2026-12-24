"""Computer Agent Arena: votes between computer-use agents, 2024-2025.

Source: https://huggingface.co/datasets/xlangai/computer-agent-arena at commit
897b9f45287c516a44f9e79879b14bc3c1bc5b0a, file `sessions.csv` (7 MB). Licence: CC BY 4.0
(`license: cc-by-4.0`, repeated in the card).

A user gives a desktop task, two agents attempt it in identical virtual machines, and the
user says which did better and whether each one succeeded.

The contestant is a model WITH the method that drives it: the same model appears under
several methods (claude-3-5-sonnet with `vision_based`, `base_agent` and
`claude_computer_use`), so agent_a/agent_b are "<model> (<method>)", the labels the source
uses for its own trajectories. model_a, method_a, model_b, method_b hold the parts.

Columns beyond the standard: rater (re-keyed user), outcome (agent0, agent1, tie,
both_bad), platform (Ubuntu or Windows), correct_a and correct_b (the user's verdict on
whether the task was done: 0, 0.5 or 1, as recorded).

Choices:
- The source stores win as (1, 0), (0, 1), (0.5, 0.5) or (-0.5, 1.5). The last pair is
  "both bad": the card does not say so, but the project's own voting page does
  (github.com/xlang-ai/computer-agent-arena, frontend/src/components/Arena/eval.tsx line 64,
  `{ label: "Tie(both bad)", value: -0.5 }`, at commit 4536036e). Both agents are marked as
  failed (correctness 0, 0) in 660 of its 744 rows. It is a draw in `winner`, and `outcome`
  keeps it apart.
- One session has no vote (win is null) and is dropped: 3,634 of 3,635 remain.
- The model name comes from agent0_model/agent1_model, which the source normalised; the
  settings field carries variants of the same name in 255 rows.
- `date` is the start of the session.
- `homefield` is "agent_a" in every row: agent0 wins 1,373 of 2,554 decided votes, z = 3.80.
  Slots were NOT balanced (three agents have |z| > 3 for sitting in one slot, the largest
  5.5), so part of that is which agents sat there; a Bradley-Terry fit with a slot term
  still gives z = 3.1. Carry a slot term.
- The comparison graph has two components, so not every pair of agents is comparable.
- Task texts, comments and per-step feedback are the users' own words and are not taken.

Usage: python3 computer_agent_arena.py <dir holding sessions.csv> <output dir>
"""
import ast
import csv
import sys
from pathlib import Path

import pandas as pd

OUTCOME = {(1, 0): ("agent_a", 1, 0, "agent0"), (0, 1): ("agent_b", 0, 1, "agent1"),
           (0.5, 0.5): ("draw", 0.5, 0.5, "tie"), (-0.5, 1.5): ("draw", 0.5, 0.5, "both_bad")}


def main(raw, out):
    x = pd.read_csv(Path(raw) / "sessions.csv")
    assert len(x) == 3635 and x.session_id.is_unique and (x.agent_num == 2).all()
    ev = x.evaluation.map(ast.literal_eval)
    x["win"] = ev.map(lambda e: (e["agent0"]["win"], e["agent1"]["win"]))
    x["c0"], x["c1"] = ev.map(lambda e: e["agent0"]["correctness"]), ev.map(lambda e: e["agent1"]["correctness"])
    for i in "01":
        x["m" + i] = x[f"agent{i}_settings"].map(lambda s: ast.literal_eval(s)["agent_method"])
        x["a" + i] = x[f"agent{i}_model"] + " (" + x["m" + i] + ")"
    x["t"] = pd.to_datetime(x.start_timestamp, utc=True, format="ISO8601")
    x = x[x.win.isin(OUTCOME)].sort_values(["t", "session_id"])
    same = x.a0 == x.a1
    x = x[~same]
    o = x.win.map(OUTCOME)
    a, b = (x.win == (1, 0)).sum(), (x.win == (0, 1)).sum()
    z = (a - b) / (a + b) ** .5
    df = pd.DataFrame({
        "agent_a": x.a0, "agent_b": x.a1, "winner": o.str[0],
        "date": (x.t - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(seconds=1),
        "score_a": o.str[1], "score_b": o.str[2], "outcome": o.str[3],
        "rater": "r" + pd.Series(pd.factorize(x.user_id)[0] + 1, index=x.index).astype(str),
        "platform": x.platform, "correct_a": x.c0, "correct_b": x.c1,
        "model_a": x.agent0_model, "method_a": x.m0, "model_b": x.agent1_model, "method_b": x.m1})
    if abs(z) >= 3:
        df.insert(4, "homefield", "agent_a" if z > 0 else "agent_b")
    print(f"{len(df)} votes ({same.sum()} same-agent rows dropped), {len(set(df.agent_a) | set(df.agent_b))} "
          f"agents, {df.rater.nunique()} raters, {df.outcome.value_counts().to_dict()}, z {z:.2f}, "
          f"homefield {'homefield' in df}")
    ## the family has no validator (irw_validate checks item/resp tables), so the
    ## structure is asserted here and the file is written with csv, as in madrid_jdm.py
    assert df["winner"].isin(["agent_a", "agent_b", "draw"]).all()
    assert (df["agent_a"] != df["agent_b"]).all() and df[["agent_a", "agent_b", "date"]].notna().all().all()
    sign = (df["score_a"] > df["score_b"]).astype(int) - (df["score_a"] < df["score_b"]).astype(int)
    assert (sign == df["winner"].map({"agent_a": 1, "agent_b": -1, "draw": 0})).all()
    assert (df["score_a"] + df["score_b"] == 1).all() and not df.duplicated().any()
    with open(Path(out) / "computer_agent_arena_2024_2025.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
