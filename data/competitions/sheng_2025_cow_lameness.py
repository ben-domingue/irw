"""Which of two walking cows is more lame: experts and crowd workers, 2023.

Source: Sheng, K. et al., Borealis doi:10.5683/SP3/QF1VTK, CC BY 4.0 (Dataverse API, checked
2026-12-24), file lameness_hierarchy.zip, members cowLR_response_DW_NV_SB_KI.csv (four experienced
assessors) and cowLR_response_clickWorker_55HITS.csv (22 Amazon Mechanical Turk workers). Paper:
Sheng, Foris,
von Keyserlingk, Timbers, Cabrera & Weary (2025), Computers and Electronics in Agriculture 234, 110206,
doi:10.1016/j.compag.2025.110206.

Raters watched two videos side by side and said which cow was more lame and by how much, -3 (left
much more) to 3 (right much more), 0 for no difference. The contestants are 30 cows, one video
each; all 435 pairs were judged. "Winning" means being judged MORE lame.

agent_a = the cow on the left, agent_b = the cow on the right, winner = "draw" for a response of 0.
score_a and score_b = the degree (1-3) on the side of the lamer cow, 0 on the other. rater = the
person, re-keyed; rater_group = expert or crowd. Both groups answered the same question, so they
are one table. That a positive response means the right cow is the deposit's own winner/loser file.

Choices:
- Every response is kept, those of workers who failed an attention check included.
- No homefield column: main() prints the z of the left side's share, below |3|. Each pair was only
  ever shown one way round, so a side effect cannot be fully told from the cows. No date is given.

Usage: python3 sheng_2025_cow_lameness.py <dir holding the two CSVs, prefixed 05__ and 07__> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd


def main(raw, out):
    parts = []
    for f, group, col, n, k in (("05__cowLR_response_DW_NV_SB_KI.csv", "expert", "expert", 1740, 4),
                                ("07__cowLR_response_clickWorker_55HITS.csv", "crowd", "Worker_id", 7806, 22)):
        x = pd.read_csv(Path(raw) / f)
        assert len(x) == n and x[col].nunique() == k and not x.duplicated(["cow_L", "cow_R", col]).any()
        r = x.response
        assert r.isin(range(-3, 4)).all()
        parts.append(pd.DataFrame({
            "agent_a": x.cow_L, "agent_b": x.cow_R,
            "winner": r.map(lambda v: "agent_a" if v < 0 else "agent_b" if v > 0 else "draw"),
            "score_a": (-r).clip(lower=0), "score_b": r.clip(lower=0),
            "rater": [f"{group}{i + 1}" for i in pd.factorize(x[col])[0]], "rater_group": group}))
    df = pd.concat(parts)
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    assert df.notna().all().all() and (df.agent_a != df.agent_b).all() and len(set(df.agent_a) | set(df.agent_b)) == 30
    a, b = (df.winner == "agent_a").sum(), (df.winner == "agent_b").sum()
    print(f"{len(df)} judgements, a {a} b {b} draws {len(df) - a - b}, z {(a - b) / (a + b) ** .5:.2f}")
    with open(Path(out) / "sheng_2025_cow_lameness.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
