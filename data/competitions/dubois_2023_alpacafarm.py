"""AlpacaFarm: crowd workers' choices between instruction-following models and one reference model.

Source: https://huggingface.co/datasets/tatsu-lab/alpaca_eval, file `alpaca_farm_human_annotations.json`.
Licence: CC BY-NC 4.0 (the card). Paper: Dubois et al. (2023), "AlpacaFarm: A Simulation
Framework for Methods that Learn from Human Feedback", NeurIPS 2023, arXiv 2305.14387.

For 805 instructions, the answers of 21 models were each compared with the answer of the same
reference model, Davinci003, by one crowd worker.

Columns beyond the standard: rater, instruction, instruction_set.

Choices:
- Every contest has Davinci003 as agent_a, because the source lists the reference first.
  The slot is a listing order and not a side, so there is no homefield column.
- The source's 805 rows of Davinci003 against its own output are dropped.
- draw means that the two answers were word for word the same (261 rows). The source scores
  those 0 and counts them as half a win; the workers had no tie option. main() checks both.
- The source also has 2,596 repeat judgements that do not name the models; they are not used.
- `rater` is the source's own annotator number. The texts are not taken. No dates are given.

Usage: python3 dubois_2023_alpacafarm.py <dir holding the json> <output dir>
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

TABLE = "dubois_2023_alpacafarm"
REF = "Davinci003"
OUTCOME = {1: ("agent_a", 1, 0), 2: ("agent_b", 0, 1), 0: ("draw", 0.5, 0.5)}


def main(raw, out):
    d = json.loads((Path(raw) / "alpaca_farm_human_annotations.json").read_text(encoding="utf-8"))
    assert all((r["output_1"] == r["output_2"]) == (r["preference"] == 0) for r in d)
    ids, reference, rows = {}, {}, []
    for r in d:
        i = ids.setdefault(r["instruction"], len(ids) + 1)
        assert reference.setdefault(i, r["output_1"]) == r["output_1"]
        if r["generator"] == REF:
            assert r["preference"] == 0
            continue
        rows.append([REF, r["generator"], *OUTCOME[r["preference"]], r["annotator_index"], i, r["dataset"]])
    models, raters = {r[1] for r in rows}, {r[5] for r in rows}
    n = Counter(r[2] for r in rows)
    print(f"{TABLE}: {len(rows)} rows, {len(models) + 1} models, {len(raters)} raters, {len(ids)} instructions, {dict(n)}")
    assert (len(rows), len(models), len(ids), n["draw"]) == (16896, 21, 805, 261)
    assert len({(r[1], r[6]) for r in rows}) == len(rows)
    with open(Path(out) / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["agent_a", "agent_b", "winner", "score_a", "score_b", "rater", "instruction", "instruction_set"])
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
