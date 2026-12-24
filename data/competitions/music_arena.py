"""Music Arena: listeners' votes between text-to-music systems, 2025-2026.

Source: https://huggingface.co/datasets/music-arena/music-arena-dataset, twelve monthly
configs (`2025_07-08` to `2026_07`), read from the Hub's parquet copy
(refs/convert/parquet, <config>/train/0000.parquet), at source commit
4dbe538410a1c14eb65270839c6fcd150c65c9fe. No audio is fetched. Licence: CC BY 4.0
(`license: cc-by-4.0`). Paper: Kim et al. (2025), arXiv:2507.20900; the card gives CMU IRB
protocol STUDY2024_00000489.

A listener writes a prompt (or takes a prepared one), hears a clip from each of two
unnamed systems, and votes A, B, tie or both bad.

Columns beyond the standard: rater, outcome (A, B, TIE, BOTH_BAD; `winner` folds the last
two into draw), instrumental, prebaked (1 = prepared prompt and clips), listen_a and
listen_b (seconds the listener played each clip), duration_a and duration_b (clip length,
seconds).

Choices:
- `rater` is the source's pseudonym, re-keyed to r1.. in order of first vote. The source
  derives it from the visitor's connection, so it is a household or device at best.
- `date` is the vote's timestamp in whole seconds.
- Prompts, lyrics and free-text feedback are visitors' own words and are not taken.
- `homefield` is "agent_b" in every row: B wins 2,927 of the 5,531 decided votes, z = -4.34,
  above the |z| >= 3 rule, and slot assignment is balanced (no system beyond |z| 2.1).

Usage: python3 music_arena.py <dir holding the twelve <config>.parquet files> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd

OUTCOME = {"A": ("agent_a", 1, 0), "B": ("agent_b", 0, 1), "TIE": ("draw", 0.5, 0.5),
           "BOTH_BAD": ("draw", 0.5, 0.5)}
##battles per monthly config, from the card
MONTHS = {"2025_07-08": 1051, "2025_09": 352, "2025_10": 468, "2025_11": 256, "2025_12": 679, "2026_01": 470,
          "2026_02": 300, "2026_03": 986, "2026_04": 674, "2026_05": 468, "2026_06": 1049, "2026_07": 1364}
COLS = ["battle_uuid", "timestamp", "user_pseudonym", "system_a", "system_b", "preference", "is_instrumental",
        "is_prebaked", "total_listening_time_a", "total_listening_time_b", "duration_a", "duration_b"]


def main(raw, out):
    parts = []
    for m, n in MONTHS.items():
        d = pd.read_parquet(Path(raw) / f"{m}.parquet", columns=COLS)
        assert len(d) == n, (m, len(d))
        parts.append(d)
    x = pd.concat(parts)
    assert x.battle_uuid.is_unique and set(x.preference) == set(OUTCOME) and x.user_pseudonym.notna().all()
    same = x.system_a == x.system_b
    x = x[~same].sort_values(["timestamp", "battle_uuid"])
    o = x.preference.map(OUTCOME)
    a, b = (x.preference == "A").sum(), (x.preference == "B").sum()
    z = (a - b) / (a + b) ** .5
    df = pd.DataFrame({
        "agent_a": x.system_a, "agent_b": x.system_b, "winner": o.str[0], "date": x.timestamp.astype("int64"),
        "score_a": o.str[1], "score_b": o.str[2], "outcome": x.preference,
        "rater": "r" + pd.Series(pd.factorize(x.user_pseudonym)[0] + 1, index=x.index).astype(str),
        "instrumental": x.is_instrumental.astype(int), "prebaked": x.is_prebaked.astype(int),
        "listen_a": x.total_listening_time_a.round(3), "listen_b": x.total_listening_time_b.round(3),
        "duration_a": x.duration_a.round(3), "duration_b": x.duration_b.round(3)})
    if abs(z) >= 3:
        df.insert(4, "homefield", "agent_a" if z > 0 else "agent_b")
    print(f"{len(df)} votes ({same.sum()} same-system rows dropped), "
          f"{len(set(df.agent_a) | set(df.agent_b))} systems, {df.rater.nunique()} raters, "
          f"{df.outcome.value_counts().to_dict()}, z {z:.2f}, homefield {'homefield' in df}")
    ## the family has no validator (irw_validate checks item/resp tables), so the
    ## structure is asserted here and the file is written with csv, as in madrid_jdm.py
    assert df["winner"].isin(["agent_a", "agent_b", "draw"]).all()
    assert (df["agent_a"] != df["agent_b"]).all() and df[["agent_a", "agent_b", "date"]].notna().all().all()
    sign = (df["score_a"] > df["score_b"]).astype(int) - (df["score_a"] < df["score_b"]).astype(int)
    assert (sign == df["winner"].map({"agent_a": 1, "agent_b": -1, "draw": 0})).all()
    assert (df["score_a"] + df["score_b"] == 1).all() and not df.duplicated().any()
    with open(Path(out) / "music_arena_2025_2026.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
