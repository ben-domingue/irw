"""Rapidata text-to-video votes: five models, three questions, 2025.

Source: https://huggingface.co/datasets/Rapidata/text-2-video-human-preferences at commit
e9a70ba9b6a61afbc3d9da717bf1caada98088b2, data/train parquet. Licence: Apache-2.0
(`license: apache-2.0`).

Paid-for crowd votes on 2,573 pairs of videos made from 79 prompts by Sora, Hunyuan, Pika 2.0
(pika), Runway Alpha (alpha) and Luma Ray 2 (ray2). One table per question, as for humaine_2025_*:
  rapidata_t2v_alignment   "Which video fits the description better?"
  rapidata_t2v_coherence   "Which video is logically more coherent?" (prompt not shown)
  rapidata_t2v_preference  "Which video do you prefer aesthetically?"
One row is one vote: 114,029 in all, the number on the dataset card.

Columns beyond the standard: pair (the source's row, shared by the three tables), prompt_id (the
prompt, numbered in order of appearance), video_a and video_b (the source's file names), rater_score
(Rapidata's reliability score for the voter), rater_country, rater_language, rater_age and rater_gender.

Choices:
- There is no voter identifier, so no rater column: votes by one person cannot be linked.
- Each pair of models is always stored in the same order (alpha always first, for example), so the
  order carries no slot information: a slot effect cannot be separated from the models, the usual z test
  means nothing here, and there is no homefield column.
- Pairs not judged on a question have no rows in its table.
- 50 pairs of files appear twice in the source; both are kept, with their own votes.
- The voter's occupation is in the source and is left out. No date in the source.

Usage: python3 rapidata_t2v.py <dir holding train.parquet> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd

VOTES = {"Alignment": 37616, "Coherence": 37564, "Preference": 38849}


def main(raw, out):
    x = pd.read_parquet(Path(raw) / "train.parquet")
    assert len(x) == 2573 and (x.model1 != x.model2).all()
    prompt = pd.factorize(x.prompt)[0] + 1
    clean = lambda v: "" if v is None else v
    for q, n in VOTES.items():
        rows = []
        for i, r in enumerate(x.itertuples(index=False)):
            votes = getattr(r, f"detailedResults_{q}")
            for v in votes if votes is not None else ():
                if v is None:
                    continue
                assert (v["votedFor"] == r.file_name1) != (v["votedFor"] == r.file_name2)
                first, u = v["votedFor"] == r.file_name1, v["userDetails"]
                rows.append([r.model1, r.model2, "agent_a" if first else "agent_b", int(first), int(not first), i + 1,
                             prompt[i], r.file_name1, r.file_name2, u["userScore"], clean(u["country"]),
                             clean(u["language"]), clean(u["age"]), clean(u["gender"])])
        ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
        assert len(rows) == n and all(r[0] and r[1] for r in rows)
        with open(Path(out) / f"rapidata_t2v_{q.lower()}.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["agent_a", "agent_b", "winner", "score_a", "score_b", "pair", "prompt_id", "video_a", "video_b",
                        "rater_score", "rater_country", "rater_language", "rater_age", "rater_gender"])
            w.writerows(rows)
        print(f"rapidata_t2v_{q.lower()}: {n} votes, a {sum(r[3] for r in rows)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
