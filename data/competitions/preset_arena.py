"""Preset Arena: votes between text-generation sampling presets, 2023.

Source: https://huggingface.co/datasets/oobabooga/preset-arena at commit
f73178c38851b0496a962ec18e007d536580b0c1, files votes.json and dataset.json. Licence: CC BY 4.0
(`license: cc-by-4.0`).

A visitor saw two completions of one prompt, generated under two sets of
sampling parameters (temperature, top_p and so on), and picked the better. The contestants are the
parameter presets, named as in the source, whose presets.zip defines them.

Columns beyond the standard: rater (the voter's random id, re-keyed), mode (chat or instruct
prompts), question (the zero-based index of the completion pair within its mode).

Choices:
- agent_a is reply1, on the left; agent_b is reply2. The source takes no ties.
- votes.json has 969 entries under 956 voter ids; entries that share an id are one rater.
- A voter may meet a pair twice; nothing is de-duplicated.
- No homefield column: main() prints the z of agent_a's share, below |3|.
- No date in the source. Prompts and completions are not taken.

Usage: python3 preset_arena.py <dir holding votes.json and dataset.json> <output dir>
"""
import csv
import json
import sys
from pathlib import Path


def main(raw, out):
    pairs = json.loads((Path(raw) / "dataset.json").read_text(encoding="utf-8"))
    votes = json.loads((Path(raw) / "votes.json").read_text(encoding="utf-8"))
    rater, rows = {}, []
    for v in votes:
        r = rater.setdefault(v["uuid"], f"r{len(rater) + 1}")
        for mode, i, side in v["votes"]:
            assert side in ("left", "right")
            a, b = pairs[mode][i]["reply1"][0], pairs[mode][i]["reply2"][0]
            left = side == "left"
            rows.append([a, b, "agent_a" if left else "agent_b", int(left), int(not left), r, mode, i])
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    assert len(rows) == 7543 and all(r[0] and r[1] and r[0] != r[1] for r in rows)
    a = sum(r[3] for r in rows); b = len(rows) - a
    print(f"{len(rows)} votes, {len({x for r in rows for x in r[:2]})} presets, {len(rater)} raters, a {a} b {b}, "
          f"z {(a - b) / len(rows) ** .5:.2f}")
    with open(Path(out) / "preset_arena_2023.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["agent_a", "agent_b", "winner", "score_a", "score_b", "rater", "mode", "question"])
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
