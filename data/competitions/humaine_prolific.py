"""HUMAINE: paired human judgements of chat models by Prolific participants, five questions.

Source: https://huggingface.co/datasets/ProlificAI/humaine-evaluation-dataset at commit
f61111c9f00c75cbf0a467622299f3225aed1eb9, file `feedback_dataset.csv` (32 MB). Licence:
MIT (`license: mit` in the card, and "released under the MIT License" in its text).

A participant talks to two models and says which was better, on four criteria and overall.
One table per question, as for friedman2019_risk_* and placepulse2_*, so that a row is
one judgement and no contest is counted five times:

  humaine_2025_overall        overall_winner
  humaine_2025_trust          trust_ethics_and_safety
  humaine_2025_core           core_task_performance_and_reasoning
  humaine_2025_communication  communication_style_and_presentation
  humaine_2025_interaction    interaction_fluidity_and_adaptiveness

The five tables share `comparison`, so the answers to one conversation can be joined.

Columns beyond the standard: comparison (the source's conversation_id, which also keys
the source's conversation-level file, not taken), and the judge's rater_age,
rater_ethnicity, rater_politics, rater_education and rater_country as the source gives them.

Choices:
- `winner` is A -> agent_a, B -> agent_b, tie -> draw; score_a/score_b are 1/0, 0/1, 0.5/0.5.
- There is no judge identifier in the source, so no `rater` column: whether two
  comparisons share a judge cannot be told.
- "DATA_EXPIRED" (Prolific's marker for a lapsed profile answer) is written as blank.
- political_affiliation holds an education level in some rows ("Technical/community
  college", "Doctorate degree (PhD/other)"), a slip in the source; the value is
  consistent with the row's own education_level. Those are written as blank.
- No date: the source gives none.
- No `homefield` column: main() prints the z of agent_a's share for every table, and
  none reaches |3|.

Usage: python3 humaine_prolific.py <dir holding feedback_dataset.csv> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd

TABLES = {"overall": "overall_winner", "trust": "trust_ethics_and_safety",
          "core": "core_task_performance_and_reasoning",
          "communication": "communication_style_and_presentation",
          "interaction": "interaction_fluidity_and_adaptiveness"}
OUTCOME = {"A": ("agent_a", 1, 0), "B": ("agent_b", 0, 1), "tie": ("draw", 0.5, 0.5)}
##education levels that turn up in the politics column
EDUCATION = {"Doctorate degree (PhD/other)", "Graduate degree (MA/MSc/MPhil/other)",
             "High school diploma/A-levels", "No formal qualifications",
             "Secondary education (e.g. GED/GCSE)", "Technical/community college",
             "Undergraduate degree (BA/BSc/other)"}


def main(raw, out):
    x = pd.read_csv(Path(raw) / "feedback_dataset.csv", keep_default_na=False)
    assert len(x) == 257280 and set(x.choice) == set(OUTCOME) and set(x.metric) == set(TABLES.values())
    assert (x.model_a != x.model_b).all() and not x.duplicated(["conversation_id", "metric"]).any()
    x = x.replace({"DATA_EXPIRED": ""})
    x["political_affiliation"] = x.political_affiliation.where(~x.political_affiliation.isin(EDUCATION), "")
    for short, metric in TABLES.items():
        d = x[x.metric == metric].sort_values("conversation_id")
        o = d.choice.map(OUTCOME)
        df = pd.DataFrame({"agent_a": d.model_a, "agent_b": d.model_b, "winner": o.str[0],
                           "score_a": o.str[1], "score_b": o.str[2], "comparison": d.conversation_id,
                           "rater_age": d.age, "rater_ethnicity": d.ethnic_group,
                           "rater_politics": d.political_affiliation, "rater_education": d.education_level,
                           "rater_country": d.country_of_residence})
        a, b = (df.winner == "agent_a").sum(), (df.winner == "agent_b").sum()
        print(f"humaine_2025_{short}: {len(df)} rows, {len(set(df.agent_a) | set(df.agent_b))} models, "
              f"a {a} b {b} draw {len(df) - a - b}, z {(a - b) / (a + b) ** .5:.2f}")
        ## the family has no validator (irw_validate checks item/resp tables), so the
        ## structure is asserted here and the file is written with csv, as in madrid_jdm.py
        assert df["winner"].isin(["agent_a", "agent_b", "draw"]).all()
        assert (df["agent_a"] != df["agent_b"]).all() and df[["agent_a", "agent_b"]].notna().all().all()
        sign = (df["score_a"] > df["score_b"]).astype(int) - (df["score_a"] < df["score_b"]).astype(int)
        assert (sign == df["winner"].map({"agent_a": 1, "agent_b": -1, "draw": 0})).all()
        assert (df["score_a"] + df["score_b"] == 1).all() and not df.duplicated().any()
        with open(Path(out) / f"humaine_2025_{short}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(df.columns)
            w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
