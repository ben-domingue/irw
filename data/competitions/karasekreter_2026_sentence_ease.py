"""Which of two Turkish sentences is easier to read: pairwise judgements, 2026.

Source: Karasekreter, N. et al. (2026), Zenodo doi:10.5281/zenodo.22775520 (version 5), CC BY 4.0
(record and README), files 3_karsilastirma_tercihleri-5.csv (2,960 judgements) and
saha_calismasi_veri_seti_800.xlsx (sheet selected_sentences, for the sentence numbers).

1,480 participants each judged two pairs, picking the sentence they found easier. Agents are
the sentence pool's own numbers ("s" + sid); sentence_a and sentence_b give the text, from published corpora.
agent_a is the source's first sentence (Cumle_1), agent_b its second. There are no ties.

Columns beyond the standard: rater (the participant, re-keyed), rater_education (Onlisans =
associate, Lisans = bachelor's, Lisansustu = postgraduate, in the source's spelling), pair (the
source's pair number), time_taken (decision time, seconds).

Choices:
- All 2,960 judgements are kept. The authors' own analysis filters participants first.
- No homefield column: agent_a wins 1,514 of 2,960, z = 1.25.
- The comparisons do not all connect: 15 separate groups of sentences, so a Bradley-Terry
  scale covers one group at a time.
- No date: the depositors removed the timestamps (fielded 29 March to 15 May 2026).
- The comprehension answers in the same deposit are item responses, not contests, and are not here.

Usage: python3 karasekreter_2026_sentence_ease.py <dir holding pairs.csv and pool.xlsx> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd


def main(raw, out):
    x = pd.read_csv(Path(raw) / "pairs.csv")
    pool = pd.read_excel(Path(raw) / "pool.xlsx", sheet_name="selected_sentences")
    assert len(x) == 2960 and pool.sentence.is_unique and pool.sid.is_unique
    sid = dict(zip(pool.sentence, "s" + pool.sid.astype(str)))
    first = x.Secilen_Kolay_Cumle == x.Cumle_1
    assert (first ^ (x.Secilen_Kolay_Cumle == x.Cumle_2)).all()
    df = pd.DataFrame({
        "agent_a": x.Cumle_1.map(sid), "agent_b": x.Cumle_2.map(sid),
        "winner": first.map({True: "agent_a", False: "agent_b"}),
        "score_a": first.astype(int), "score_b": (~first).astype(int),
        "rater": "r" + pd.Series(pd.factorize(x.Katilimci_ID)[0] + 1).astype(str),
        "rater_education": x.Egitim_Durumu, "pair": x.Pair_ID, "time_taken": x.Karar_Suresi_sn,
        "sentence_a": x.Cumle_1, "sentence_b": x.Cumle_2})
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    assert df.notna().all().all() and (df.agent_a != df.agent_b).all() and not df.duplicated().any()
    a = first.sum(); b = len(df) - a
    print(f"{len(df)} judgements, {len(set(df.agent_a) | set(df.agent_b))} sentences, {df.rater.nunique()} "
          f"raters, a {a} b {b}, z {(a - b) / len(df) ** .5:.2f}")
    with open(Path(out) / "karasekreter_2026_sentence_ease.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
