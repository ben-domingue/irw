"""SciArena: researchers' votes between language models answering scientific questions.

Source: https://huggingface.co/datasets/yale-nlp/SciArena, file `train.json` (445 MB).
Licence: MIT (the card). Paper: Zhao et al. (2025), "SciArena: An Open Evaluation Platform
for Foundation Models in Scientific Literature Tasks", arXiv 2507.01001.

A person asked a question about the scientific literature, saw two anonymous answers that
cite papers, and voted for A, B, a tie or "bad" (both bad). 13,204 votes, 23 models.

Columns beyond the standard: outcome, question, question_type, subject.

Choices:
- winner is draw for both "tie" and "bad"; `outcome` keeps them apart (a, b, tie, both_bad),
  as in lmarena_text_2025. score_a/score_b are 1/0, 0/1, 0.5/0.5.
- `question` numbers the distinct question texts, since many questions were voted on more
  than once. The texts, answers and citations are not taken.
- No `rater` and no date: the source gives neither.
- No homefield column: main() prints the z of agent_a's share, below |3|.
- "Gemini-2.5-Pro" and "Gemini-2.5-Pro-Preview" and similar pairs are separate contestants, as in the source.

Usage: python3 sciarena_2025.py <dir holding train.json> <output dir>
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

TABLE = "sciarena_2025"
OUTCOME = {"A": ("agent_a", 1, 0, "a"), "B": ("agent_b", 0, 1, "b"),
           "tie": ("draw", 0.5, 0.5, "tie"), "bad": ("draw", 0.5, 0.5, "both_bad")}


def main(raw, out):
    d = json.loads((Path(raw) / "train.json").read_text(encoding="utf-8"))
    questions, rows = {}, []
    for r in d:
        assert r["modelA"] != r["modelB"]
        rows.append([r["modelA"], r["modelB"], *OUTCOME[r["vote"]],
                     questions.setdefault(r["question"], len(questions) + 1), r["question_type"], r["subject"]])
    n = Counter(r[5] for r in rows)
    z = (n["a"] - n["b"]) / (n["a"] + n["b"]) ** .5
    models = {m for r in rows for m in r[:2]}
    print(f"{TABLE}: {len(rows)} rows, {len(models)} models, {len(questions)} questions, {dict(n)}, z {z:.2f}")
    assert (len(rows), len(models)) == (13204, 23) and len({r["id"] for r in d}) == 13204 and abs(z) < 3
    with open(Path(out) / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["agent_a", "agent_b", "winner", "score_a", "score_b", "outcome", "question", "question_type",
                    "subject"])
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
