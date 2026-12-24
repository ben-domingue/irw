"""Learning to summarize from human feedback: which of two summaries of a Reddit post is better.

Source: https://github.com/openai/summarize-from-feedback, the comparison files
<base>/<batch>.json with base
https://openaipublic.blob.core.windows.net/summarize-from-feedback/dataset/comparisons
(one JSON object per line; the 23 files are listed in FILES). Licence: the repository's
"Modified MIT License", which says it "applies to the code in this repository and the
feedback dataset". Paper: Stiennon et al. (2020), NeurIPS 33, arXiv 2009.01325.

A labeller saw a Reddit post and two summaries and chose the better one, with a confidence.
The contestants are the summary policies: language models, or ways of sampling from them,
and "ref", the summary the post's own author wrote. Judges are human labellers.

Columns beyond the standard: rater, post, summary_a, summary_b, batch, split,
rater_confidence.

Choices:
- agent_a / agent_b are the source's first and second summary, named by `policy` as spelled
  there. `choice` 0 is the first and 1 the second; there are no ties.
- Rows where both summaries come from one policy are dropped (56,761 of 176,660): nothing
  can win against itself.
- Posts from CNN and the Daily Mail are not in the table: 2,284 rows over three files, of
  which 874 are between different policies, all by two labellers, and 437 of those are the
  same comparisons in two files.
- rater_confidence is the source's 1-9: 1 = the first summary is surely better, 9 = the
  second. 5 does not occur. Blank in batches 3 to 5, which do not record it.
- `rater` numbers the source's worker hashes and `post` its post ids. Five rows have no
  post id. The posts, the summaries and the labellers' notes are not taken.
- summary_a / summary_b number the texts within the table, since one policy often gives
  several summaries of one post. A few rows repeat a comparison by the same labeller of the
  same two texts; kept.
- homefield is "agent_b" in every row: the second summary wins more often than the first,
  |z| >= 3 (printed by main()). There are no dates.

Usage: python3 stiennon_2020_tldr_summaries.py <dir holding the .json files> <output dir>
"""
import csv
import json
import sys
from pathlib import Path

TABLE = "stiennon_2020_tldr_summaries"
FILES = [f"batch{i}" for i in [*range(3, 21), 22]] + ["batch0_cnndm", "cnndm0", "cnndm2", "edit_b2_eval_test"]
COLUMNS = ["agent_a", "agent_b", "winner", "homefield", "score_a", "score_b",
           "rater", "post", "summary_a", "summary_b", "batch", "split", "rater_confidence"]


def main(raw, out):
    rows, raters, posts, texts, seen, same = [], {}, {}, {}, 0, 0
    for name in FILES:
        with open(Path(raw) / f"{name}.json", encoding="utf-8") as fh:
            for line in fh:
                j = json.loads(line)
                if "subreddit" not in j["info"]:
                    assert j["info"]["site"] in ("cnn", "dailymail")
                    continue
                seen += 1
                a, b = (s["policy"] for s in j["summaries"])
                if a == b:
                    same += 1
                    continue
                conf = (j.get("extra") or {}).get("confidence")
                assert j["choice"] in (0, 1) and (conf is None or (conf > 5) == (j["choice"] == 1))
                first, pid = j["choice"] == 0, j["info"].get("id")
                rows.append([a, b, "agent_a" if first else "agent_b", "agent_b", int(first), int(not first),
                             raters.setdefault(j["worker"], len(raters) + 1),
                             "" if pid is None else posts.setdefault(pid, len(posts) + 1),
                             *(texts.setdefault((pid, s["text"]), len(texts) + 1) for s in j["summaries"]),
                             j["batch"], j["split"], "" if conf is None else conf])
    wins = sum(r[4] for r in rows)
    z = (2 * wins - len(rows)) / len(rows) ** .5
    print(f"{TABLE}: {len(rows)} rows of {seen} ({same} same-policy), {len({p for r in rows for p in r[:2]})} policies, "
          f"{len(raters)} raters, {len(posts)} posts, {len(texts)} summaries, agent_a wins {wins}, z {z:.2f}")
    assert (seen, same) == (176660, 56761) and z <= -3
    with open(Path(out) / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
