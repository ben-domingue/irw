"""Which of two walking cows is more lame: 305 crowd workers, 2021.

Source: Sheng, K. et al. (2023), Borealis doi:10.5683/SP3/3EEQEQ, CC0 1.0 (Dataverse API, checked
2026-12-24): the two worker_response_tracker files, the two answer_key files and video_pairs.tab.
Paper: Sheng, Foris, von Keyserlingk, Gardenier, Clark & Weary (2023), Journal of Dairy Science
106, 5715-5722, doi:10.3168/jds.2022-22737.

Amazon Mechanical Turk workers watched two videos side by side and said which cow was more lame and
by how much. Eleven tasks of ten pairs, 50 workers a task. The contestants are the videos ("v" + the
source's video number). "Winning" means being judged MORE lame.

agent_a = the video on the left, agent_b = the one on the right, winner = "draw" for the middle
option. The source stores the seven options as 1, 1.16, 1.32, 1.5, 1.68, 1.84, 2; its own script
turns them into -3 to 3, left to right, and score_a / score_b hold that degree on the lamer side.

Columns beyond the standard: rater (the worker, re-keyed), task (0-10), pair (the source's number).

Choices:
- Two of the ten pairs in each task are attention checks with no video numbers; they are dropped.
- "video not playing" is no answer and is dropped. Workers who failed a check are kept.
- The five experts' answers are not used. The 2025 study's cows are from another farm.
- No homefield column: main() prints the z of the left side's share, below |3|. Each pair was only
  ever shown one way round, so a side effect cannot be fully told from the cows.
- date = when the worker submitted the task, Unix seconds.

Usage: python3 sheng_2023_cow_lameness.py <dir holding w19.csv, w22.csv, key19.tab, key22.tab, video_pairs.tab> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd


CODE = {1.0: -3, 1.16: -2, 1.32: -1, 1.5: 0, 1.68: 1, 1.84: 2, 2.0: 3}


def main(raw, out):
    raw = Path(raw)
    x = pd.concat([pd.read_csv(raw / f) for f in ("w19.csv", "w22.csv")])
    key = pd.concat([pd.read_csv(raw / f, sep="\t") for f in ("key19.tab", "key22.tab")]).set_index("Task_number")
    vid = pd.read_csv(raw / "video_pairs.tab", sep="\t").set_index("pair_id")
    assert len(x) == 550 and len(key) == 11 and vid.index.is_unique
    rater = dict(zip(x.Worker_id.unique(), (f"r{i + 1}" for i in range(x.Worker_id.nunique()))))
    when = pd.to_datetime(x.Submit_time, utc=True).map(lambda t: int(t.timestamp()))
    rows, checks, dead = [], 0, 0
    for t, w, d, r in zip(x.Task_number, x.Worker_id, when, x.to_dict("records")):
        for q in range(1, 11):
            pair = key.loc[t, f"q{q}_pair_id"]
            if pair < 0:
                checks += 1
            elif r[f"q{q}"] == "video not playing":
                dead += 1
            else:
                v = CODE[float(r[f"q{q}"])]
                rows.append([f"v{vid.video1_id[pair]}", f"v{vid.video2_id[pair]}",
                             "agent_a" if v < 0 else "agent_b" if v > 0 else "draw",
                             d, max(-v, 0), max(v, 0), rater[w], t, pair])
    df = pd.DataFrame(rows, columns=["agent_a", "agent_b", "winner", "date", "score_a", "score_b", "rater", "task", "pair"])
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    assert df.notna().all().all() and (df.agent_a != df.agent_b).all() and not df.duplicated(["rater", "pair"]).any()
    a, b = (df.winner == "agent_a").sum(), (df.winner == "agent_b").sum()
    print(f"{len(df)} judgements, {checks} checks and {dead} dead videos dropped, {len(set(df.agent_a) | set(df.agent_b))} "
          f"videos, {df.pair.nunique()} pairs, {len(rater)} raters, a {a} b {b} draws {len(df) - a - b}, z {(a - b) / (a + b) ** .5:.2f}")
    with open(Path(out) / "sheng_2023_cow_lameness.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
